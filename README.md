# Nous Dashboard

Shows the state of my self-hosted servers in one place: what is running, how
busy each machine is, and why the fan just started.

![Overview with three servers and the answer about the fan](docs/images/overview.png)

*Pictures with sample values. The interface is in German.*

Part of the [Nous home server](https://github.com/nous-infra/server-docs).
The repository is called `olymp` because it started as the dashboard of a
single server with that name.

## Features

- **Nodes:** CPU, GPU, memory, disk, temperature and containers of each machine
- **"Why is the fan running?":** a plain answer from live temperature, load and
  the state of the fan
- **Containers:** status and logs
- **Maintenance:** open updates and pending restarts
- **File manager:** upload, download and preview on the encrypted SSD, behind a
  second password

![Containers of all machines](docs/images/containers.png)

## How it works

```mermaid
flowchart LR
    a1[Agent on Thoth] -- HTTPS, every 10 s --> caddy[Caddy]
    a2[Agent on Talos] -- HTTPS, every 10 s --> caddy
    browser[Browser] -- HTTPS --> caddy
    caddy --> app[Dashboard<br/>FastAPI and React]
    app -- read-only --> ha[Home Assistant<br/>fan state]
```

The machines send their values themselves. The dashboard needs no access to
them, and the agents open no port and run no commands. The fan answer comes
from fixed rules, not from a language model, so it cannot be made up.

## Security

| Topic | Solution |
|---|---|
| Network | No published port; reachable only through Caddy, at home or by VPN |
| Login | bcrypt, lockout after repeated failures |
| Session | Signed token in a `Secure`, `HttpOnly`, `SameSite=Strict` cookie |
| File manager | Separate password, short session |
| Agents | One token per machine; the server stores only its SHA-256 hash |
| Startup | Stops if the login file is missing or invalid |

## Tech stack

FastAPI (Python 3.12), React 19, TypeScript, Tailwind CSS 4, Vite, Docker,
Caddy. The agent uses only the Python standard library.

## Project structure

```text
app/        Backend: routers, services, models
frontend/   React app
agent/      Agent for the other machines, with installer
infra/      Templates for Caddy and ntfy, encrypted backup
scripts/    Set up the login, add a machine
```

## Getting started

Requires Docker, Node.js and a Caddy container on the external Docker network
`nous_edge`. See `infra/caddy/Caddyfile.example`.

```bash
sudo python3 scripts/setup_auth.py
cd frontend && npm install && npm run build && cp -r dist/. ../frontend-dist/ && cd ..
docker compose up -d --build
```

To add a machine, follow [agent/README.md](agent/README.md).

## Copyright

© 2026 Noah Rolli. All rights reserved. The code is public so that you can read
it. Please ask me before you copy, change or use it.
