#!/usr/bin/env python3
"""Erneuert den ntfy-Token von Olymp (Panoptes). Als root auf Olymp ausführen.

    sudo python3 rotate_panoptes_token.py

Ablauf: neuen Token anlegen, testen, in die Dateien schreiben, alten löschen.
Token werden nie angezeigt. Geht vorher etwas schief, bleibt der alte gültig.
"""
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("PANOPTES_CONFIG_DIR", "/etc/olymp"))
FILES = [CONFIG_DIR / "panoptes.env", CONFIG_DIR / "panoptes.token"]
USER = "olymp"
TOPIC = "alerts"
TOKEN = re.compile(r"tk_[A-Za-z0-9]+")


def ntfy_token(*args: str) -> str:
    """ntfy im Container aufrufen – bei Fehlern keine Ausgabe zeigen"""
    result = subprocess.run(
        ["docker", "exec", "panoptes", "ntfy", "token", *args],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ntfy token {args[0]} ist fehlgeschlagen")
    return result.stdout + result.stderr


def accepted(base_url: str, token: str) -> bool:
    """Prüft einen Token, ohne eine Nachricht zu senden"""
    request = urllib.request.Request(
        f"{base_url}/{TOPIC}/auth", headers={"Authorization": f"Bearer {token}"}
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status == 200
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            return False
        raise


def main() -> None:
    if os.geteuid() != 0:
        sys.exit("[!] Bitte mit sudo ausführen")
    contents = {path: path.read_text() for path in FILES}
    found = {token for text in contents.values() for token in TOKEN.findall(text)}
    url = re.search(r"https?://[^/\s\"']+", contents[FILES[0]])
    if len(found) != 1 or not url:
        sys.exit(f"[!] Abbruch: {len(found)} verschiedene Token, "
                 f"Adresse gefunden: {bool(url)}. Nichts geändert.")
    old, base_url = found.pop(), url.group(0)
    if old not in ntfy_token("list", USER) or not accepted(base_url, old):
        sys.exit(f"[!] Abbruch: Token gehört nicht zu {USER} oder ist ungültig. "
                 "Nichts geändert.")

    created = TOKEN.search(ntfy_token("add", USER))
    if not created:
        sys.exit("[!] Abbruch: kein neuer Token erhalten")
    new = created.group(0)
    try:
        if not accepted(base_url, new):
            raise RuntimeError("Neuer Token wird nicht angenommen")
        for path, text in contents.items():
            path.write_text(text.replace(old, new))  # Rechte bleiben erhalten
    except Exception:
        for path, text in contents.items():
            path.write_text(text)
        ntfy_token("remove", USER, new)
        print("[!] Fehler, alter Stand wiederhergestellt")
        raise
    ntfy_token("remove", USER, old)
    print("[ok] Neuer Token aktiv:", accepted(base_url, new))
    print("[ok] Alter Token gesperrt:", not accepted(base_url, old))


if __name__ == "__main__":
    main()
