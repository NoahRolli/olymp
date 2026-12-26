#!/usr/bin/env python3
"""Nous-Backup, Wächter auf Thoth: meldet, wenn von einem Node seit 36 Stunden nichts kam.

So fällt auch ein Backup auf, das nie eingeschaltet wurde oder still stehen blieb.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("NOUS_BACKUP_ROOT", "/srv/backups"))
MAX_HOURS = 36
NOTIFY = "/usr/local/bin/panoptes-notify.sh"


def main():
    late = []
    for node in sys.argv[1:]:
        times = [f.stat().st_mtime for f in (ROOT / node).glob("*.tar.gz.age")]
        hours = (time.time() - max(times)) / 3600 if times else None
        if hours is None:
            late.append(f"{node}: noch keine Sicherung")
        elif hours > MAX_HOURS:
            late.append(f"{node}: letzte Sicherung vor {hours:.0f} Stunden")
    print("; ".join(late) or "Alle Sicherungen aktuell")
    if late and os.access(NOTIFY, os.X_OK):
        subprocess.run([NOTIFY, "❗ Backup fehlt", "; ".join(late), "high", ""], timeout=30, check=False)


if __name__ == "__main__":
    main()
