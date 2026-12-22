from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from config import API_TITLE, API_VERSION
from routers import system, docker, network, files, auth, maintenance, nodes
from services.startup_check import require_valid_auth

# Ohne gültige auth.json kontrolliert abbrechen, kein offener Fallback
require_valid_auth()

app = FastAPI(title=API_TITLE, version=API_VERSION)

# Auth-Router (OHNE Protection – muss erreichbar sein zum Einloggen)
app.include_router(auth.router)

# Node-Router (Push mit eigenem Token, Lesen nur mit Login)
app.include_router(nodes.router)

# Geschützte Router
app.include_router(system.router)
app.include_router(docker.router)
app.include_router(network.router)
app.include_router(files.router)
app.include_router(maintenance.router)

# Frontend servieren
app.mount("/assets", StaticFiles(directory="/frontend/assets"), name="assets")


@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    # Immer nachfragen, sonst zeigt der Browser nach einem Deploy tagelang die alte Version
    return FileResponse("/frontend/index.html", headers={"Cache-Control": "no-cache"})
