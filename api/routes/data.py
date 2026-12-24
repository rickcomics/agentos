# api/routes/data.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import check_auth
from system.notion import create_item, get_new_items, get_routed_items
from datetime import datetime, timezone

router = APIRouter(dependencies=[Depends(check_auth)])


class Lead(BaseModel):
    email: str = Field(min_length=3)
    message: str = Field(min_length=1, max_length=2000)


@router.get("/new")
async def new_items():
    return get_new_items()


@router.get("/routed/{route_name}")
async def routed_items(route_name: str):
    return get_routed_items(route_name)


@router.post("/submit", status_code=201)
async def submit_lead(lead: Lead):
    """Приём заявки с сайта-визитки: создаёт задачу в обход IMAP."""
    if "@" not in lead.email:
        raise HTTPException(status_code=422, detail="Некорректный email")

    data = {
        "uid": f"web-{int(datetime.now(timezone.utc).timestamp())}",
        "sender": lead.email,
        "subject": "Заявка с сайта",
        "body": lead.message,
        "received_at": datetime.now(timezone.utc).isoformat(),
    }
    created = create_item(data)
    if created is None:
        raise HTTPException(status_code=502, detail="Не удалось создать задачу")
    return {"status": "created", "id": created.get("id")}
