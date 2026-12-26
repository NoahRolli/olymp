#!/usr/bin/env python3
"""Nous-Backup, Restore-Test auf dem Mac: entschlüsselt eine Sicherung und prüft sie.

Aufruf: python3 restore_test.py <datei.tar.gz.age> <schlüsseldatei>
Entpackt in einen Wegwerf-Ordner, prüft jede Datenbank und löscht danach alles wieder.
"""
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


def main():
    archive, key = sys.argv[1:3]
    failed = 0
    with tempfile.TemporaryDirectory(prefix="nous-restore-") as tmp:
        age = subprocess.Popen(["age", "-d", "-i", key, archive], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=age.stdout, mode="r|gz") as tar:
            for member in tar:
                if member.isfile():  # Verknüpfungen braucht der Test nicht
                    tar.extract(member, tmp, filter="data")
        age.stdout.read()
        if age.wait() != 0:
            sys.exit("FEHLER: Entschlüsseln fehlgeschlagen")
        files = [f for f in Path(tmp).rglob("*") if f.is_file()]
        for file in files:
            with open(file, "rb") as handle:
                if handle.read(16) != b"SQLite format 3\x00":
                    continue
            db = sqlite3.connect(file)
            state = db.execute("PRAGMA integrity_check").fetchone()[0]
            tables = [r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            rows = 0
            for table in tables:
                try:
                    rows += db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                except sqlite3.OperationalError:
                    pass  # virtuelle Tabelle, deren Modul hier fehlt
            db.close()
            failed += state != "ok"
            print(f"{state:4} {file.relative_to(tmp)}: {len(tables)} Tabellen, {rows} Zeilen")
        size = sum(f.stat().st_size for f in files)
        print(f"{len(files)} Dateien, {size / 1e6:.0f} MB")
    sys.exit("FEHLER: Datenbank beschädigt" if failed else print("Restore-Test OK"))


if __name__ == "__main__":
    main()
