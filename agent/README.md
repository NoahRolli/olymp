# Nous-Agent

Kleiner, nur lesender Agent. Er schickt alle zehn Sekunden CPU, GPU, RAM, Disk,
Temperatur, Container und Top-Prozesse per HTTPS an das Dashboard. Er öffnet
keinen Port und führt keine Befehle aus.

1. Auf dem Node: `sudo bash install.sh https://<dashboard>/api/nodes/push`
2. Auf Olymp: `sudo python3 add_node.py <node> <hash>` (aus `scripts/`)

Der Token bleibt auf dem Node (`/etc/nous-agent/token`, 600). Auf Olymp liegt
nur sein SHA-256-Hash in `/etc/olymp/nodes.json`.
