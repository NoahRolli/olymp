#!/usr/bin/env python3
"""Trägt den Token-Hash eines Nodes in /etc/olymp/nodes.json ein.

Aufruf auf Olymp: sudo python3 add_node.py <node> <sha256-hash>
"""
import json
import os
import re
import sys

FILE = "/etc/olymp/nodes.json"


def main():
    if len(sys.argv) != 3:
        sys.exit("Aufruf: sudo python3 add_node.py <node> <sha256-hash>")
    node, digest = sys.argv[1].lower(), sys.argv[2].lower()
    if not re.fullmatch(r"[a-z0-9-]{1,32}", node):
        sys.exit("Ungültiger Node-Name.")
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        sys.exit("Das ist kein SHA-256-Hash (64 Hex-Zeichen).")

    nodes = {}
    if os.path.exists(FILE):
        with open(FILE) as f:
            nodes = json.load(f)
    nodes[node] = digest

    tmp = FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(nodes, f, indent=2)
    os.replace(tmp, FILE)
    print("Eingetragen:", ", ".join(sorted(nodes)))


if __name__ == "__main__":
    main()
