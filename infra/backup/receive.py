#!/usr/bin/env python3
"""Nous-Backup, Empfänger auf Thoth. Einziger Befehl, den die Backup-Schlüssel ausführen dürfen.

put                    nimmt eine Datei an und meldet Name und Prüfsumme
commit <name> <sha>    gibt sie frei und räumt alte Sicherungen auf
Lesen, Löschen oder Überschreiben ist von aussen nicht möglich. Den Namen bestimmt Thoth.
"""
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("NOUS_BACKUP_ROOT", "/srv/backups"))
MIN_FREE = 50 * 10**9
DAILY, WEEKLY, MONTHLY = 7, 4, 6
NAME = re.compile(r"^[a-z]+_\d{8}_\d{6}\.tar\.gz\.age$")


def stamp(path):
    return datetime.strptime(path.name.split("_", 1)[1][:15], "%Y%m%d_%H%M%S")


def put(folder, node):
    for old in folder.glob("*.part"):
        old.unlink()  # Reste abgebrochener Übertragungen
    name = f"{node}_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}.tar.gz.age"
    if (folder / name).exists():
        sys.exit("Datei existiert schon")
    sha = hashlib.sha256()
    with open(folder / f"{name}.part", "xb") as out:
        while chunk := sys.stdin.buffer.read(1 << 20):
            if shutil.disk_usage(folder).free < MIN_FREE:
                sys.exit("Zu wenig Platz auf Thoth")
            out.write(chunk)
            sha.update(chunk)
        out.flush()
        os.fsync(out.fileno())
    print(name, sha.hexdigest())


def commit(folder, name, digest):
    if not NAME.match(name):
        sys.exit("Ungültiger Name")
    part = folder / f"{name}.part"
    with open(part, "rb") as handle:
        if hashlib.file_digest(handle, "sha256").hexdigest() != digest:
            sys.exit("Prüfsumme falsch")
    os.chmod(part, 0o440)
    part.rename(folder / name)
    prune(folder)


def prune(folder):
    """Behält die neueste Sicherung pro Tag, Woche und Monat."""
    files = sorted((f for f in folder.iterdir() if NAME.match(f.name)), key=stamp, reverse=True)
    keep = set()
    for form, limit in (("%Y%m%d", DAILY), ("%G%V", WEEKLY), ("%Y%m", MONTHLY)):
        newest = {}
        for file in files:
            newest.setdefault(stamp(file).strftime(form), file)
        keep.update(list(newest.values())[:limit])
    for file in files:
        if file not in keep:
            file.unlink()


def main():
    os.umask(0o027)
    node = sys.argv[1]
    if not re.fullmatch(r"[a-z]+", node):
        sys.exit("Ungültiger Node")
    folder = ROOT / node
    words = os.environ.get("SSH_ORIGINAL_COMMAND", "").split()
    if words == ["put"]:
        put(folder, node)
    elif len(words) == 3 and words[0] == "commit" and words[1].startswith(f"{node}_"):
        commit(folder, words[1], words[2])
    else:
        sys.exit("Nicht erlaubt")


if __name__ == "__main__":
    main()
