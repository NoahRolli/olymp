#!/bin/bash
# Richtet das Backup auf einem Node ein. Aufruf: sudo bash install_sender.sh olymp|talos <thoth-adresse> <ssh-port>
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten"; exit 1; }
NODE=${1:-}; HOST=${2:-}; PORT=${3:-}
[ -f "config.$NODE.json" ] && [ -n "$HOST" ] && [[ "$PORT" =~ ^[0-9]+$ ]] || { echo "Aufruf: $0 olymp|talos <thoth-adresse> <ssh-port>"; exit 1; }
for file in recipients.txt thoth_host_key.pub age.tar.gz; do
  [ -s "$file" ] || { echo "$file fehlt: zuerst auf dem Mac 'bash mac_setup.sh verteilen'"; exit 1; }
done

LIB=/usr/local/lib/nous-backup CONF=/etc/nous-backup
install -d -m 755 "$LIB"
install -d -m 700 "$CONF"
tar -xzf age.tar.gz -C "$LIB" --strip-components=1 --no-same-owner age/age
install -m 644 nous_backup.py "$LIB/"
install -m 600 recipients.txt "$CONF/"
echo "[$HOST]:$PORT $(cut -d' ' -f1,2 thoth_host_key.pub)" > "$CONF/known_hosts"
sed -e "s/192\.0\.2\.1/$HOST/" -e "s/\"port\": 22/\"port\": $PORT/" "config.$NODE.json" > "$CONF/config.json"
[ -f "$CONF/ssh_key" ] || ssh-keygen -q -t ed25519 -N "" -C "nous-backup-$NODE" -f "$CONF/ssh_key"
chmod 600 "$CONF"/*
install -m 644 "$CONF/ssh_key.pub" "./$NODE.pub"

install -m 644 nous-backup.service nous-backup.timer /etc/systemd/system/
systemctl daemon-reload
# Probe: Kann diese age-Version mit deinem Schlüssel umgehen?
echo probe | "$LIB/age" -R "$CONF/recipients.txt" > /dev/null
echo "OK: $NODE ist vorbereitet ($("$LIB/age" --version)). Der Zeitplan ist noch aus."
