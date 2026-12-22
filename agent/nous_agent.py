#!/usr/bin/env python3
"""Nous-Agent – schickt Kennzahlen eines Nodes per HTTPS an das Nous-Dashboard.

Nur Standardbibliothek, öffnet keinen Port und führt keine Befehle aus.
Docker wird ausschliesslich mit GET abgefragt. CPU-Werte sind immer Anteile
des ganzen Nodes (0-100 %), nicht pro Kern.
"""
import http.client
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DOCKER_SOCKET = "/var/run/docker.sock"
TOP_N = 5
CONTAINER_CGROUP = re.compile(r"docker[-/][0-9a-f]{64}")
# Sensoren in Prüfreihenfolge: AMD, Intel, Raspberry Pi
SENSORS = (("k10temp", "Tctl"), ("coretemp", "Package id 0"), ("cpu_thermal", None))


def read(path) -> str | None:
    try:
        return Path(path).read_text().strip()
    except (OSError, UnicodeDecodeError):
        return None


def cpu_ticks() -> tuple[int, int]:
    """(gesamt, untätig) aus /proc/stat. guest steckt schon in user."""
    values = [int(v) for v in read("/proc/stat").splitlines()[0].split()[1:9]]
    return sum(values), values[3] + values[4]


def temperature() -> float | None:
    chips = {read(p / "name"): p for p in Path("/sys/class/hwmon").glob("hwmon*")}
    for chip, label in SENSORS:
        base = chips.get(chip)
        if base is None:
            continue
        for sensor in sorted(base.glob("temp*_input")):
            name = read(str(sensor).replace("_input", "_label"))
            if label is None or name == label:
                raw = read(sensor)
                return round(int(raw) / 1000, 1) if raw else None
    return None


def gpu_percent() -> int | None:
    values = [read(p) for p in Path("/sys/class/drm").glob("card*/device/gpu_busy_percent")]
    values = [int(v) for v in values if v and v.isdigit()]
    return max(values) if values else None


def memory() -> dict:
    info = {}
    for line in read("/proc/meminfo").splitlines():
        key, value = line.split(":")
        info[key] = int(value.split()[0]) * 1024
    total = info["MemTotal"]
    return {"total_bytes": total, "used_bytes": total - info["MemAvailable"]}


def disk() -> dict:
    s = os.statvfs("/")
    return {"total_bytes": s.f_blocks * s.f_frsize,
            "used_bytes": (s.f_blocks - s.f_bfree) * s.f_frsize}


def process_ticks() -> dict[tuple[int, str], int]:
    """CPU-Ticks aller Prozesse ausserhalb von Containern.

    Nur der kurze Prozessname, nie die Befehlszeile: dort könnten Secrets stehen.
    """
    result = {}
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        stat = read(entry / "stat")
        if not stat or CONTAINER_CGROUP.search(read(entry / "cgroup") or ""):
            continue
        name = stat[stat.index("(") + 1:stat.rindex(")")]
        fields = stat[stat.rindex(")") + 2:].split()
        result[(int(entry.name), name)] = int(fields[11]) + int(fields[12])
    return result


class DockerConnection(http.client.HTTPConnection):
    def __init__(self):
        super().__init__("localhost", timeout=5)

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(DOCKER_SOCKET)


def docker_get(path: str):
    conn = DockerConnection()
    try:
        conn.request("GET", path)
        response = conn.getresponse()
        body = response.read()
        if response.status != 200:
            raise OSError(f"Docker antwortet mit {response.status}")
        return json.loads(body)
    finally:
        conn.close()


def containers() -> list[dict] | None:
    """Alle Container; None heisst: Docker ist nicht erreichbar."""
    try:
        listed = docker_get("/containers/json?all=true")
    except (OSError, ValueError, http.client.HTTPException) as e:
        print(f"Docker nicht lesbar: {e}", file=sys.stderr)
        return None
    result = []
    for c in listed:
        item = {"id": c["Id"], "name": c["Names"][0].lstrip("/"),
                "state": c["State"], "status": c["Status"], "cpu_ns": None}
        if c["State"] == "running":
            try:
                stats = docker_get(f"/containers/{c['Id']}/stats?stream=false&one-shot=true")
                item["cpu_ns"] = stats["cpu_stats"]["cpu_usage"]["total_usage"]
            except (OSError, ValueError, KeyError, http.client.HTTPException):
                pass  # Container wurde gerade beendet
        result.append(item)
    return result


class Collector:
    """Merkt sich die letzten Zählerstände und rechnet daraus Prozentwerte."""

    def __init__(self):
        self.cores = os.cpu_count() or 1
        self.cpu = cpu_ticks()
        self.procs = process_ticks()
        self.containers: dict[str, tuple[float, int]] = {}
        self._container_list()

    def _container_list(self) -> list[dict] | None:
        current = containers()
        if current is None:
            return None
        now, counters, result = time.monotonic(), {}, []
        for c in current:
            percent = None
            if c["cpu_ns"] is not None:
                counters[c["id"]] = (now, c["cpu_ns"])
                before = self.containers.get(c["id"])
                if before and c["cpu_ns"] >= before[1] and now > before[0]:
                    percent = (c["cpu_ns"] - before[1]) / ((now - before[0]) * 1e9)
                    percent = round(min(percent / self.cores * 100, 100), 1)
            result.append({"name": c["name"], "state": c["state"],
                           "status": c["status"], "cpu_percent": percent})
        self.containers = counters
        return sorted(result, key=lambda c: c["cpu_percent"] or 0, reverse=True)

    def _processes(self, total_delta: int) -> list[dict]:
        current, usage = process_ticks(), {}
        for key, ticks in current.items():
            used = ticks - self.procs.get(key, ticks)
            usage[key[1]] = usage.get(key[1], 0) + max(used, 0)
        self.procs = current
        top = sorted(usage.items(), key=lambda kv: kv[1], reverse=True)[:TOP_N]
        return [{"name": n, "cpu_percent": round(min(t / total_delta * 100, 100), 1)}
                for n, t in top if t > 0]

    def sample(self) -> dict:
        total, idle = cpu_ticks()
        total_delta = max(total - self.cpu[0], 1)
        busy = 100 * (1 - (idle - self.cpu[1]) / total_delta)
        self.cpu = (total, idle)
        return {
            "cpu_percent": round(min(max(busy, 0), 100), 1),
            "cpu_count": self.cores,
            "gpu_percent": gpu_percent(),
            "temperature_c": temperature(),
            "memory": memory(),
            "disk": disk(),
            "uptime_seconds": int(float(read("/proc/uptime").split()[0])),
            "containers": self._container_list(),
            "processes": self._processes(total_delta),
        }


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keine Weiterleitungen: sonst könnte der Token woanders landen."""

    def redirect_request(self, *args, **kwargs):
        return None


def push(opener, url: str, token: str, payload: dict) -> None:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with opener.open(request, timeout=8):
        pass


def main() -> None:
    url = os.environ.get("NOUS_URL", "")
    interval = max(int(os.environ.get("NOUS_INTERVAL", "10")), 5)
    if not url.startswith("https://"):
        sys.exit("NOUS_URL fehlt oder ist nicht https://")
    token = read(Path(os.environ.get("CREDENTIALS_DIRECTORY", "/nonexistent")) / "token")
    if not token:
        sys.exit("Token fehlt (LoadCredential in der systemd-Unit prüfen)")

    opener = urllib.request.build_opener(NoRedirect)
    collector, last_error = Collector(), None
    print(f"Nous-Agent gestartet, alle {interval} s", flush=True)
    while True:
        time.sleep(interval)
        try:
            push(opener, url, token, collector.sample())
            error = None
        except (OSError, http.client.HTTPException) as e:
            error = str(e)
        if error != last_error:  # nur Wechsel melden, nicht alle 10 s
            print(f"Push fehlgeschlagen: {error}" if error else "Push läuft", flush=True)
            last_error = error


if __name__ == "__main__":
    main()
