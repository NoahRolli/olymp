#!/bin/bash
# Richtet Thoth als Ablage ein. Aufruf: sudo bash install_receiver.sh <olymp-adresse> <talos-adresse>
set -euo pipefail
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "Bitte mit sudo starten"; exit 1; }
[ $# -eq 2 ] || { echo "Aufruf: $0 <olymp-adresse> <talos-adresse>"; exit 1; }
[ -s olymp.pub ] && [ -s talos.pub ] || { echo "Schlüssel fehlen: zuerst auf dem Mac 'bash mac_setup.sh schluessel'"; exit 1; }

LIB=/usr/local/lib/nous-backup USER_NAME=nousbackup HOME_DIR=/var/lib/nousbackup
id "$USER_NAME" >/dev/null 2>&1 || useradd --system --user-group --home-dir "$HOME_DIR" --shell /bin/sh "$USER_NAME"
install -d -m 755 "$LIB"
install -m 644 receive.py check_age.py "$LIB/"
install -d -m 755 "$HOME_DIR" "$HOME_DIR/.ssh"
install -d -m 750 -o "$USER_NAME" -g "$USER_NAME" /srv/backups /srv/backups/olymp /srv/backups/talos

# Die Datei gehört root: Der Backup-Benutzer kann seine eigenen Rechte nicht ändern.
line() { echo "restrict,from=\"$2\",command=\"/usr/bin/python3 -I $LIB/receive.py $1\" $(cat "$1.pub")"; }
{ line olymp "$1"; line talos "$2"; } > "$HOME_DIR/.ssh/authorized_keys"
chmod 644 "$HOME_DIR/.ssh/authorized_keys"

# Du darfst die verschlüsselten Dateien lesen, um sie auf den Mac oder die SSD zu kopieren.
[ -z "${SUDO_USER:-}" ] || usermod -aG "$USER_NAME" "$SUDO_USER"

# Keine Login-Meldung bei jedem Backup
ALERT=/usr/local/bin/thoth-ssh-notify.sh
if [ -f "$ALERT" ] && ! grep -q "$USER_NAME" "$ALERT"; then
  cp -p "$ALERT" "$ALERT.bak"
  sed -i "1a [ \"\${PAM_USER:-}\" = \"$USER_NAME\" ] \&\& exit 0" "$ALERT"
  bash -n "$ALERT" || { cp -p "$ALERT.bak" "$ALERT"; echo "Meldungsskript unverändert gelassen"; }
fi

install -m 644 nous-backup-check.service nous-backup-check.timer /etc/systemd/system/
systemctl daemon-reload
echo "OK: Thoth nimmt Sicherungen an. Die tägliche Kontrolle ist noch aus."
