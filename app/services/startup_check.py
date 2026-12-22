"""Startprüfung: ohne gültige auth.json startet das Dashboard nicht."""
import json

from services.auth_service import AUTH_FILE


def require_valid_auth() -> None:
    try:
        config = json.loads(AUTH_FILE.read_text())
        hashes = [config["dashboard"]["password_hash"], config["tresor"]["password_hash"]]
        secret = config["jwt_secret"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        # Nur der Fehlertyp, damit nie Inhalte im Log landen
        raise RuntimeError(f"{AUTH_FILE} fehlt oder ist ungültig ({type(e).__name__})") from None
    if not all(isinstance(h, str) and h.startswith("$2") for h in hashes):
        raise RuntimeError(f"{AUTH_FILE}: Passwort-Hash ist kein bcrypt-Hash")
    if not isinstance(secret, str) or len(secret) < 32:
        raise RuntimeError(f"{AUTH_FILE}: jwt_secret fehlt oder ist zu kurz")
