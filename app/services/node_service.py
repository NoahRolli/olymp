"""Nimmt Node-Werte entgegen und hält den letzten Stand im Speicher.

Kein Schreiben auf die Platte: Nach einem Neustart füllt sich der Stand
innerhalb von zehn Sekunden wieder.
"""
import hashlib
import hmac
import json
import threading
import time
from collections import deque

from config import NODES_FILE, NODE_STALE_SECONDS
from models.nodes import NodeMetrics

HISTORY_SECONDS = 3600

_lock = threading.Lock()
_latest: dict[str, tuple[float, NodeMetrics]] = {}
_temperatures: dict[str, deque] = {}


def _load_hashes() -> dict[str, str]:
    """Fehlt die Datei oder ist sie kaputt, wird kein Node akzeptiert."""
    try:
        data = json.loads(NODES_FILE.read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, str) and len(v) == 64}


def identify_node(token: str) -> str | None:
    """Der Token bestimmt den Node, nie der Inhalt der Meldung."""
    digest = hashlib.sha256(token.encode()).hexdigest()
    found = None
    for node, expected in _load_hashes().items():
        if hmac.compare_digest(digest.encode(), expected.encode()):
            found = node
    return found


def store(node: str, metrics: NodeMetrics) -> None:
    now = time.time()
    with _lock:
        _latest[node] = (now, metrics)
        if metrics.temperature_c is not None:
            history = _temperatures.setdefault(node, deque())
            history.append((now, metrics.temperature_c))
            while history[0][0] < now - HISTORY_SECONDS:
                history.popleft()


def get_metrics(node: str) -> NodeMetrics | None:
    """Letzte Werte, aber nur wenn sie frisch sind."""
    with _lock:
        entry = _latest.get(node)
    if entry is None or time.time() - entry[0] > NODE_STALE_SECONDS:
        return None
    return entry[1]


def get_peak(node: str) -> tuple[float, float] | None:
    """(Zeitpunkt, °C) der höchsten Temperatur der letzten Stunde."""
    cutoff = time.time() - HISTORY_SECONDS
    with _lock:
        values = [v for v in _temperatures.get(node, ()) if v[0] >= cutoff]
    return max(values, key=lambda v: v[1]) if values else None


def list_nodes() -> list[dict]:
    """Alle eingetragenen Nodes, auch solche, die noch nie gemeldet haben."""
    now = time.time()
    with _lock:
        latest = dict(_latest)
    result = []
    for node in sorted(_load_hashes()):
        seen, metrics = latest.get(node, (None, None))
        result.append({
            "name": node,
            "online": seen is not None and now - seen <= NODE_STALE_SECONDS,
            "last_seen": seen,
            "metrics": metrics.model_dump() if metrics else None,
        })
    return result
