#!/usr/bin/env python3
"""Nous-Backup, Sender (Olymp und Talos): sichert Ordner verschlüsselt auf Thoth.

Ablauf: SQLite-Datenbanken WAL-sicher kopieren und prüfen, alles als tar.gz direkt durch
age (öffentlicher Schlüssel) zu Thoth leiten, Prüfsumme vergleichen, erst dann freigeben.
Der private Schlüssel liegt nie auf einem Server. Konfiguration: /etc/nous-backup/config.json
"""
import fcntl
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from contextlib import closing
from fnmatch import fnmatch
from functools import partial
from pathlib import Path

CONF = Path(os.environ.get("NOUS_BACKUP_CONF", "/etc/nous-backup"))
NOTIFY = "/usr/local/bin/panoptes-notify.sh"
LOCK_WAIT = 10  # Sekunden
log = partial(print, flush=True)
SQLITE_MAGIC = b"SQLite format 3\x00"


class Padded:
    """Liest genau `size` Bytes. Schrumpft die Datei währenddessen, wird mit Nullen aufgefüllt."""

    def __init__(self, handle, size):
        self.handle, self.left, self.short = handle, size, False

    def read(self, count):
        count = min(count, self.left)
        data = self.handle.read(count)
        if len(data) < count:
            self.short = True
            data += b"\0" * (count - len(data))
        self.left -= count
        return data


class Upload:
    """Dateiähnliches Ziel: schreibt zu ssh und rechnet die Prüfsumme mit."""
    def __init__(self, pipe):
        self.pipe, self.sha, self.size = pipe, hashlib.sha256(), 0

    def write(self, data):
        self.pipe.write(data)
        self.sha.update(data)
        self.size += len(data)


def notify(title, text):
    if os.access(NOTIFY, os.X_OK):
        subprocess.run([NOTIFY, title, text, "high", ""], timeout=30, check=False)


def is_sqlite(path):
    try:
        with open(path, "rb") as handle:
            return handle.read(16) == SQLITE_MAGIC
    except OSError:
        return False


def find_files(sources, optional, excludes):
    """Alle Dateien der Quellen. Fehlt eine Pflicht-Quelle, bricht die Sicherung ab."""
    for source in map(Path, [*sources, *optional]):
        if not source.exists():
            if str(source) in optional:
                log(f"WARNUNG: übersprungen, nicht vorhanden: {source}")
                continue
            raise RuntimeError(f"Quelle fehlt: {source}")
        paths = [source] if source.is_file() else sorted(source.rglob("*"))
        for path in paths:
            if any(fnmatch(str(path), pattern) for pattern in excludes):
                continue
            if path.is_symlink() or path.is_file():
                yield path


def check(copy_path):
    """Öffnet die Kopie (übernimmt dabei eine mitkopierte -wal) und prüft sie."""
    copy = sqlite3.connect(copy_path)
    try:
        copy.execute("PRAGMA journal_mode=DELETE")
        return copy.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    except sqlite3.DatabaseError:
        return False
    finally:
        copy.close()


def online_copy(path, target):
    """WAL-sichere Kopie über SQLite. Python wartet bei einer Sperre endlos, darum die Frist."""
    deadline = time.monotonic() + LOCK_WAIT

    def progress(status, _left, _total):
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) and time.monotonic() > deadline:
            raise TimeoutError("gesperrt")

    source = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=5)
    try:
        with closing(sqlite3.connect(target)) as copy:
            source.backup(copy, progress=progress)
    finally:
        source.close()


def snapshot(path, tmp, number):
    """Geprüfte Kopie einer Datenbank. Manche Programme (Music Assistant) sperren ihre
    Datenbank dauerhaft; dann Datei samt -wal kopieren, bis die Prüfung stimmt."""
    target = tmp / f"{number}.db"
    try:
        online_copy(path, target)
        if check(target):
            return target
    except (TimeoutError, sqlite3.DatabaseError) as error:
        log(f"HINWEIS: {path}: {error}, kopiere die Dateien direkt")
    for _ in range(3):
        for end in ("", "-wal", "-journal"):
            Path(f"{target}{end}").unlink(missing_ok=True)
            if Path(f"{path}{end}").exists():
                shutil.copyfile(f"{path}{end}", f"{target}{end}")
        if check(target):
            return target
        time.sleep(2)
    raise RuntimeError(f"Datenbank beschädigt oder nicht lesbar: {path}")


def add(tar, path, content):
    """Fügt `path` mit dem Inhalt von `content` ein (bei Datenbanken die Kopie)."""
    info = tar.gettarinfo(str(path))
    if not info.isreg() and not info.islnk():
        tar.addfile(info)  # symbolischer Link
        return
    info.type, info.linkname = tarfile.REGTYPE, ""
    with open(content, "rb") as handle:
        info.size = os.fstat(handle.fileno()).st_size
        reader = Padded(handle, info.size)
        tar.addfile(info, reader)
    if reader.short:
        log(f"WARNUNG: Datei änderte sich beim Lesen: {path}")


def write_archive(files, tmp, out):
    """Schreibt das tar.gz nach `out` und gibt (Dateien, Datenbanken) zurück."""
    files = list(files)
    databases = {path for path in files if not path.is_symlink() and is_sqlite(path)}
    side = {Path(f"{db}{end}") for db in databases for end in ("-wal", "-shm", "-journal")}
    count = 0
    with tarfile.open(fileobj=out, mode="w|gz", compresslevel=1) as tar:
        for number, path in enumerate(files):
            if path in side:
                continue  # steckt schon in der Kopie der Datenbank
            try:
                if path in databases:
                    copy = snapshot(path, tmp, number)
                    add(tar, path, copy)
                    copy.unlink()
                else:
                    add(tar, path, path)
            except FileNotFoundError:
                log(f"WARNUNG: Datei verschwand während der Sicherung: {path}")
                continue
            count += 1
    return count, len(databases)


def ssh_command(conf, *words):
    return ["ssh", "-F", "/dev/null", "-i", str(CONF / "ssh_key"), "-p", str(conf["port"]), "-o", "BatchMode=yes",
            "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=15",
            "-o", f"UserKnownHostsFile={CONF / 'known_hosts'}", conf["target"], *words]


def pump(source, upload):
    while chunk := source.read(1 << 20):
        upload.write(chunk)


def send(conf, tmp):
    """tar.gz -> age -> ssh. Gültig wird die Datei erst, wenn die Prüfsumme bestätigt ist."""
    age = subprocess.Popen(["age", "-R", str(CONF / "recipients.txt")],
                           stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    ssh = subprocess.Popen(ssh_command(conf, "put"), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    upload, errors = Upload(ssh.stdin), []

    def forward():
        try:
            pump(age.stdout, upload)
        except OSError as error:
            errors.append(error)
            age.kill()

    thread = threading.Thread(target=forward)
    thread.start()
    try:
        files = find_files(conf["sources"], conf.get("optional", []), conf.get("exclude", []))
        count, databases = write_archive(files, tmp, age.stdin)
        age.stdin.close()
    except BaseException:
        age.kill()
        ssh.kill()
        thread.join()
        raise
    thread.join()
    if age.wait() != 0 or errors:
        ssh.kill()
        raise RuntimeError(f"Verschlüsseln oder Übertragen fehlgeschlagen: {errors}")
    ssh.stdin.close()
    answer = ssh.stdout.read().decode().split()
    if ssh.wait() != 0 or len(answer) != 2:
        raise RuntimeError("Thoth hat die Datei nicht angenommen")
    name, digest = answer
    if digest != upload.sha.hexdigest():
        raise RuntimeError("Prüfsumme auf Thoth stimmt nicht")
    subprocess.run(ssh_command(conf, "commit", name, digest), check=True, timeout=300)
    log(f"Backup ok: {name}, {count} Dateien, davon {databases} Datenbanken, {upload.size / 1e6:.0f} MB")


def main():
    conf = json.loads((CONF / "config.json").read_text())
    os.umask(0o077)
    lock = open(CONF / "lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        mount = conf.get("require_mount")
        if mount and not os.path.ismount(mount):
            raise RuntimeError(f"{mount} ist nicht eingehängt")
        # Zwischenkopien liegen auf demselben (verschlüsselten) Laufwerk wie die Daten
        tmp = Path(tempfile.mkdtemp(prefix=".nous-backup-", dir=conf["tmp"]))
        try:
            send(conf, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    except Exception as error:
        log(f"FEHLER: {error}")
        notify("❗ Backup fehlgeschlagen", str(error)[:300])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
