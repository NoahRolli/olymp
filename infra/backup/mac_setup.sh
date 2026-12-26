#!/bin/bash
# Nous-Backup, Teil auf dem Mac.
#   bash mac_setup.sh verteilen    Dateien auf alle drei Server kopieren
#   bash mac_setup.sh schluessel   SSH-Schlüssel von Olymp und Talos zu Thoth bringen
set -euo pipefail
cd "$(dirname "$0")"
KEY="$HOME/nous-backup/key.txt" DEST=nous-backup-setup AGE=1.4.0
SHA_amd64=63d2f666efd5456eff86c956449ecb322f2b6eb6c5a5af4714ebb318650867cd
SHA_arm64=2d6f8a8c3eb30f365103993601a71fce71e57eeccf6a4c43c42192f899eab436
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

fetch_age() {  # Architektur, erwartete Prüfsumme
  curl -fsSL -o "$TMP/age-$1.tar.gz" "https://github.com/FiloSottile/age/releases/download/v$AGE/age-v$AGE-linux-$1.tar.gz"
  echo "$2  $TMP/age-$1.tar.gz" | shasum -a 256 -c - >/dev/null || { echo "Prüfsumme von age stimmt nicht"; exit 1; }
}

case "${1:-}" in
  verteilen)
    [ -f "$KEY" ] || { echo "$KEY fehlt"; exit 1; }
    age-keygen -y "$KEY" > "$TMP/recipients.txt"   # nur der öffentliche Teil
    ssh thoth cat /etc/ssh/ssh_host_ed25519_key.pub > "$TMP/thoth_host_key.pub"
    fetch_age amd64 "$SHA_amd64"
    fetch_age arm64 "$SHA_arm64"
    for node in olymp talos thoth; do ssh "$node" "mkdir -p $DEST"; done
    for node in olymp talos; do
      scp -q nous_backup.py "config.$node.json" install_sender.sh nous-backup.service nous-backup.timer \
        "$TMP/recipients.txt" "$TMP/thoth_host_key.pub" "$node:$DEST/"
    done
    scp -q "$TMP/age-amd64.tar.gz" "olymp:$DEST/age.tar.gz"
    scp -q "$TMP/age-arm64.tar.gz" "talos:$DEST/age.tar.gz"
    scp -q receive.py check_age.py install_receiver.sh nous-backup-check.service nous-backup-check.timer "thoth:$DEST/"
    echo "OK: Dateien liegen auf allen drei Servern."
    ;;
  schluessel)
    for node in olymp talos; do
      scp -q "$node:$DEST/$node.pub" "$TMP/"
      scp -q "$TMP/$node.pub" "thoth:$DEST/"
    done
    echo "OK: Schlüssel liegen auf Thoth."
    ;;
  *) echo "Aufruf: bash mac_setup.sh verteilen|schluessel"; exit 1 ;;
esac
