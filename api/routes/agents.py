# api/routes/agents.py
"""Управление агентами без os.system: сигнальный файл для живого runtime.

/api/agents/stop  → runtime получит сигнал остановиться и корректно завершится.
Запуск дирижёра изнутри API-процесса осознанно убран (был `os.system("python runtime.py &")`):
это плодило клоны процессов и дыры в безопасности. Runtime запускается отдельно
(systemd/Docker), API лишь наблюдает и подаёт сигналы.
"""

import os

from fastapi import APIRouter, Depends

from api.deps import check_auth
from api.state.registry import REGISTRY_PATH, read_status
from system.utils import atomic_write

router = APIRouter(dependencies=[Depends(check_auth)])

STOP_FLAG = os.path.join(os.path.dirname(REGISTRY_PATH), "stop.flag")


@router.get("/")
async def list_agents():
    return read_status().get("agents", {})


@router.post("/stop")
async def stop_agents():
    if not read_status().get("running"):
        return {"status": "not_running"}
    atomic_write(STOP_FLAG, "stop")
    return {"status": "stopping"}
