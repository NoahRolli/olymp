import json

from fastapi import APIRouter, Depends
from middleware.auth import require_dashboard

router = APIRouter(prefix="/api", tags=["maintenance"])

MAINTENANCE_FILE = "/etc/olymp/maintenance.json"


@router.get("/maintenance", dependencies=[Depends(require_dashboard)])
def maintenance_status():
    try:
        with open(MAINTENANCE_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {
            "reboot_required": False,
            "updates": 0,
            "security_updates": 0,
            "checked_at": None,
        }
    except Exception as e:
        return {"error": str(e)}
