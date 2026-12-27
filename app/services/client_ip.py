"""Adresse des Geräts hinter Caddy."""
from fastapi import Request


def get_client_ip(request: Request) -> str:
    """X-Forwarded-For setzt Caddy selbst, Angaben von aussen überschreibt es."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
