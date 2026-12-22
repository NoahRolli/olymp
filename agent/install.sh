#!/usr/bin/env bash
# Installiert den Nous-Agent auf einem Node.
# Aufruf: sudo bash install.sh https://<dashboard>/api/nodes/push
set -euo pipefail

URL="${1:-}"
[[ $EUID -eq 0 ]] || { echo "Bitte mit sudo ausführen."; exit 1; }
[[ "$URL" == https://* ]] || { echo "Aufruf: sudo bash install.sh https://.../api/nodes/push"; exit 1; }
cd "$(dirname "$0")"

install -d -m 755 /opt/nous-agent
install -d -m 700 /etc/nous-agent
install -m 644 nous_agent.py /opt/nous-agent/nous_agent.py
install -m 644 nous-agent.service /etc/systemd/system/nous-agent.service
(umask 077; printf 'NOUS_URL=%s\nNOUS_INTERVAL=10\n' "$URL" > /etc/nous-agent/agent.env)

# Bestehenden Token behalten, sonst neu erzeugen. Er wird nie angezeigt.
if [[ ! -s /etc/nous-agent/token ]]; then
  (umask 077; openssl rand -hex 32 | tr -d '\n' > /etc/nous-agent/token)
fi

systemctl daemon-reload
systemctl enable nous-agent
systemctl restart nous-agent

echo
echo "SHA-256-Hash für Olymp (nicht geheim):"
sha256sum /etc/nous-agent/token | cut -d' ' -f1
