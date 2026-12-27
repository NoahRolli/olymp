from pathlib import Path
import os

TRESOR_ROOT = Path(os.getenv("TRESOR_ROOT", "/mnt/tresor"))
DOCKER_SOCKET = os.getenv("DOCKER_SOCKET", "/var/run/docker.sock")
API_TITLE = "Nous Dashboard API"
API_VERSION = "1.1.0"

# Node-Agents: Datei mit {"node": "<sha256 des Tokens>"}
NODES_FILE = Path(os.getenv("NODES_FILE", "/etc/olymp/nodes.json"))
NODE_STALE_SECONDS = 45

# Wandpanel: bleibt 7 Tage angemeldet, weil Kleis davor die PIN oder Face ID verlangt.
# Leer = kein Panel, alle Geräte gleich.
PANEL_IP = os.getenv("PANEL_IP", "").strip()

# Home Assistant nur über den eingeschränkten Caddy-Proxy (Token bleibt in Caddy)
HA_PROXY_URL = os.getenv("HA_PROXY_URL", "http://caddy:8125")
FAN_ENTITY = "switch.thoth_fan"
# Schwellen der HA-Automation "Thoth Lüfter" – bei Änderung dort auch hier anpassen
FAN_ON_C = float(os.getenv("FAN_ON_C", "60"))
FAN_OFF_C = float(os.getenv("FAN_OFF_C", "55"))
