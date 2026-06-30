# Infra

Configuration templates for the always-on services on Olymp.
Real configs (with secrets) live only on the server and are gitignored.
Copy each `*.example` to its real filename and fill in your values.

## caddy
Reverse proxy providing automatic HTTPS via Let's Encrypt using the
DNS-01 challenge through DuckDNS. Proxies the public domain to the
internal ntfy (Panoptes) container.

- `Caddyfile.example` -> `Caddyfile`
- `.env.example` -> `.env` (holds the DuckDNS token)

## panoptes
Self-hosted ntfy notification server. Delivers native push notifications
(SSH login alerts, system events) to desktop and mobile via Web Push.

- `server.yml.example` -> `server.yml`
- Generate VAPID keys: `docker exec panoptes ntfy webpush keys`
- Web Push requires HTTPS (provided by Caddy) and a persisted `webpush.db`.
