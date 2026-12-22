"""Node-Übersicht: Agents schicken Werte, das Dashboard liest sie."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import ValidationError

from middleware.auth import require_dashboard
from models.nodes import NodeMetrics
from services import explain_service, node_service

router = APIRouter(prefix="/api/nodes", tags=["nodes"])

MAX_BODY = 64 * 1024


@router.post("/push", status_code=204)
async def push(request: Request):
    # Zuerst der Token, erst danach wird der Inhalt überhaupt gelesen
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    node = node_service.identify_node(token) if scheme.lower() == "bearer" and token else None
    if node is None:
        raise HTTPException(status_code=401, detail="Unbekannter Node.")

    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY:
            raise HTTPException(status_code=413, detail="Meldung zu gross.")
    try:
        metrics = NodeMetrics.model_validate_json(bytes(body))
    except ValidationError:
        raise HTTPException(status_code=422, detail="Ungültige Werte.")
    node_service.store(node, metrics)
    return Response(status_code=204)


@router.get("", dependencies=[Depends(require_dashboard)])
def nodes():
    return {"nodes": node_service.list_nodes()}


@router.get("/thoth/fan", dependencies=[Depends(require_dashboard)])
def thoth_fan():
    return explain_service.explain_fan()
