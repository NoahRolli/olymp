from fastapi import APIRouter, Depends, Query, HTTPException
from services.docker_service import get_containers, get_container_logs
from config import DOCKER_SOCKET
from middleware.auth import require_dashboard

router = APIRouter(prefix="/api", tags=["docker"])


@router.get("/docker", dependencies=[Depends(require_dashboard)])
def docker_info():
    try:
        return {"containers": get_containers(DOCKER_SOCKET)}
    except Exception as e:
        return {"error": str(e)}


@router.get("/docker/logs", dependencies=[Depends(require_dashboard)])
def docker_logs(name: str = Query(...), tail: int = Query(200, ge=1, le=2000)):
    try:
        known = {c["name"] for c in get_containers(DOCKER_SOCKET)}
        if name not in known:
            raise HTTPException(status_code=404, detail="Unknown container")
        return {"name": name, "logs": get_container_logs(name, tail, DOCKER_SOCKET)}
    except HTTPException:
        raise
    except Exception as e:
        return {"error": str(e)}
