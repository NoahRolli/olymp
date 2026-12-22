"""Liest einzelne Zustände aus Home Assistant, über den Caddy-Proxy."""
import json
import threading
import time
import urllib.request
from datetime import datetime

from config import HA_PROXY_URL

CACHE_SECONDS = 5

_lock = threading.Lock()
_cache: dict[str, tuple[float, dict | None]] = {}


def _fetch(entity: str) -> dict | None:
    try:
        with urllib.request.urlopen(f"{HA_PROXY_URL}/api/states/{entity}", timeout=3) as r:
            data = json.load(r)
        return {
            "state": str(data["state"]),
            "since": datetime.fromisoformat(data["last_changed"]).timestamp(),
        }
    except (OSError, ValueError, KeyError, TypeError):
        return None


def get_state(entity: str) -> dict | None:
    """{"state", "since"} oder None, wenn HA nicht erreichbar ist."""
    with _lock:
        cached = _cache.get(entity)
        if cached and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        result = _fetch(entity)
        _cache[entity] = (time.monotonic(), result)
        return result
