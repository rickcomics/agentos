# api/routes/status.py
from fastapi import APIRouter, Depends

from api.deps import check_auth
from api.state.registry import read_status

router = APIRouter(dependencies=[Depends(check_auth)])


@router.get("/")
async def system_status():
    state = read_status()
    agents = state.get("agents", {})
    return {
        "system": "running" if state.get("running") else "stopped",
        "agents": {name: info.get("status", "unknown") for name, info in agents.items()},
        "uptime_seconds": state.get("uptime_seconds", 0),
        "version": "0.2",
    }
