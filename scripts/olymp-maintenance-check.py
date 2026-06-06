#!/usr/bin/env python3
"""Schreibt den Wartungsstatus (offene Updates, Reboot-Flag, letzte Wartung)
als JSON, das das Dashboard-Backend liest. Laeuft als root via cron."""
import json
import os
import subprocess
from datetime import datetime, timezone

OUTPUT = "/etc/olymp/maintenance.json"


def count_updates():
    try:
        result = subprocess.run(
            ["/usr/lib/update-notifier/apt-check"],
            capture_output=True, text=True, timeout=30,
        )
        out = (result.stderr or result.stdout or "").strip()
        total, security = out.split(";")
        return int(total), int(security)
    except Exception:
        return 0, 0


def last_upgrade():
    try:
        with open("/var/log/apt/history.log") as f:
            dates = [
                line.split(":", 1)[1].strip()
                for line in f
                if line.startswith("Start-Date:")
            ]
        return dates[-1] if dates else None
    except Exception:
        return None


def main():
    updates, security = count_updates()
    data = {
        "reboot_required": os.path.exists("/var/run/reboot-required"),
        "updates": updates,
        "security_updates": security,
        "last_upgrade": last_upgrade(),
        "checked_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }
    os.makedirs("/etc/olymp", exist_ok=True)
    tmp = OUTPUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, OUTPUT)
    os.chmod(OUTPUT, 0o644)


if __name__ == "__main__":
    main()
