import json
import socket as sock
import http.client
from urllib.parse import quote


class UnixSocketHTTPConnection(http.client.HTTPConnection):
    def __init__(self, socket_path: str):
        super().__init__("localhost")
        self.socket_path = socket_path

    def connect(self):
        self.sock = sock.socket(sock.AF_UNIX, sock.SOCK_STREAM)
        self.sock.connect(self.socket_path)


def get_containers(socket_path: str = "/var/run/docker.sock") -> list[dict]:
    conn = UnixSocketHTTPConnection(socket_path)
    conn.request("GET", "/containers/json?all=true")
    response = conn.getresponse()
    data = json.loads(response.read().decode())
    conn.close()

    containers = []
    for c in data:
        containers.append({
            "name": c["Names"][0].strip("/"),
            "status": c["Status"],
            "state": c["State"],
            "image": c["Image"],
        })
    return containers

def _demux_stream(data: bytes) -> str:
    """Docker multiplexes a container's stdout and stderr into frames, each
    prefixed with an 8-byte header: byte 0 is the stream type (1=stdout,
    2=stderr) and bytes 4-7 are the payload length (big-endian uint32).
    Containers started with a TTY send a raw stream with no headers, so if
    the bytes don't look like a valid header we just decode the lot as-is."""
    output: list[str] = []
    i, n = 0, len(data)
    while i + 8 <= n:
        stream_type = data[i]
        if stream_type not in (1, 2) or data[i + 1:i + 4] != b"\x00\x00\x00":
            return data.decode("utf-8", errors="replace")
        size = int.from_bytes(data[i + 4:i + 8], "big")
        i += 8
        output.append(data[i:i + size].decode("utf-8", errors="replace"))
        i += size
    return "".join(output)


def get_container_logs(
    name: str,
    tail: int = 200,
    socket_path: str = "/var/run/docker.sock",
) -> str:
    conn = UnixSocketHTTPConnection(socket_path)
    path = f"/containers/{quote(name, safe='')}/logs?stdout=true&stderr=true&tail={tail}"
    conn.request("GET", path)
    response = conn.getresponse()
    raw = response.read()
    conn.close()
    return _demux_stream(raw)
