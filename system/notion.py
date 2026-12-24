# system/notion.py
"""Мост к Notion API.

Все запросы идут через один helper с таймаутом и понятными ошибками.
Чтение свойств — безопасное (пустые поля не роняют агент).
Поддержана пагинация (Notion отдаёт максимум 100 страниц за запрос).
"""

import requests

from system import config
from system.logger import get_logger

log = get_logger("notion")

NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"
TIMEOUT = 30


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {config.require('NOTION_TOKEN')}",
        "Content-Type": "application/json",
        "Notion-Version": NOTION_VERSION,
    }


def _request(method: str, path: str, **kwargs):
    """Единая точка выхода в Notion. Возвращает dict|list|None."""
    try:
        resp = requests.request(
            method, f"{BASE_URL}{path}", headers=_headers(), timeout=TIMEOUT, **kwargs
        )
    except requests.RequestException as e:
        log.error("Notion: сетевая ошибка %s %s: %s", method, path, e)
        return None

    if resp.status_code == 429:
        log.warning("Notion: rate limit, retry через %s сек", resp.headers.get("Retry-After", "?"))

    if resp.status_code != 200:
        log.error("Notion: %s %s → %s: %s", method, path, resp.status_code, resp.text[:500])
        return None

    try:
        return resp.json()
    except ValueError:
        log.error("Notion: не-JSON ответ на %s %s", method, path)
        return None


# ---------- Безопасное чтение свойств ----------

def _text(prop) -> str:
    """rich_text / title → строка."""
    if not prop:
        return ""
    arr = prop.get("rich_text") or prop.get("title") or []
    if not arr:
        return ""
    return arr[0].get("plain_text") or arr[0].get("text", {}).get("content", "")


def _select(prop) -> str:
    if not prop:
        return ""
    sel = prop.get("select") or {}
    return sel.get("name", "") if sel else ""


def _checkbox(prop) -> bool:
    return bool(prop and prop.get("checkbox"))


def _parse_item(page: dict) -> dict:
    props = page.get("properties", {})
    return {
        "id": page.get("id"),
        "uid": _text(props.get("Email ID")),
        "sender": _text(props.get("Sender")),
        "subject": _text(props.get("Subject of the letter")),
        "body": _text(props.get("Summary")),
        "status": _select(props.get("Processing status")),
        "category": _select(props.get("Category")),
        "route": _text(props.get("Route")),
        "result": _text(props.get("Result")),
        "reply": _text(props.get("Reply")),
        "integrated": _checkbox(props.get("Integrated")),
    }


def _query_database(payload: dict) -> list:
    """Запрос к основной базе с пагинацией. Возвращает список элементов."""
    db = config.require("NOTION_DATABASE")
    pages = []
    cursor = None
    while True:
        if cursor:
            payload = {**payload, "start_cursor": cursor}
        data = _request("POST", f"/databases/{db}/query", json=payload)
        if data is None:
            break
        pages.extend(data.get("results", []))
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
    return [_parse_item(p) for p in pages]


def _by_status_filter(status: str) -> dict:
    return {"filter": {"property": "Processing status", "select": {"equals": status}}}


# ---------- Публичный API ----------

def get_items_by_status(status: str) -> list:
    return _query_database(_by_status_filter(status))


def get_new_items() -> list:
    return get_items_by_status("New")


def get_done_items() -> list:
    return get_items_by_status("Done")


def get_routed_items(route_name: str) -> list:
    return _query_database({
        "filter": {
            "and": [
                {"property": "Processing status", "select": {"equals": "Routed"}},
                {"property": "Route", "rich_text": {"equals": route_name}},
            ]
        }
    })


def get_all_items() -> list:
    return _query_database({"page_size": 100})


def count_items_by_status(status: str) -> int:
    return len(get_items_by_status(status))


def _update_page(item_id: str, properties: dict):
    return _request("PATCH", f"/pages/{item_id}", json={"properties": properties})


def update_item(item_id: str, category: str, route: str, status: str):
    return _update_page(item_id, {
        "Category": {"select": {"name": category}},
        "Route": {"rich_text": [{"text": {"content": route}}]},
        "Processing status": {"select": {"name": status}},
    })


def update_item_result(item_id: str, result: str, status: str):
    return _update_page(item_id, {
        "Result": {"rich_text": [{"text": {"content": result[:2000]}}]},
        "Processing status": {"select": {"name": status}},
    })


def update_reply_status(item_id: str, status: str, reply_text: str = ""):
    props = {"Processing status": {"select": {"name": status}}}
    if reply_text:
        props["Reply"] = {"rich_text": [{"text": {"content": reply_text[:2000]}}]}
    return _update_page(item_id, props)


def archive_item(item_id: str, new_status: str, archived_at: str):
    return _update_page(item_id, {
        "Processing status": {"select": {"name": new_status}},
        "Archived at": {"date": {"start": archived_at}},
    })


def mark_integrated(item_id: str):
    return _update_page(item_id, {"Integrated": {"checkbox": True}})


def create_item(data: dict):
    def rt(value):
        return [{"text": {"content": str(value or "")[:2000]}}]

    payload = {
        "parent": {"database_id": config.require("NOTION_DATABASE")},
        "properties": {
            "Email ID": {"title": rt(data["uid"])},
            "Sender": {"rich_text": rt(data.get("sender"))},
            "Subject of the letter": {"rich_text": rt(data.get("subject"))},
            "Summary": {"rich_text": rt(data.get("body"))},
            "Time of receipt": {"date": {"start": data["received_at"]}},
            "Processing status": {"select": {"name": "New"}},
        },
    }
    return _request("POST", "/pages", json=payload)


def write_report(database_id: str, title: str, number_fields: dict = None, text: str = ""):
    """Универсальная запись отчёта (аналитика/QA) в указанную базу."""
    if not database_id:
        log.warning("Notion: база для отчётов не настроена, пропуск записи")
        return None

    properties = {"Timestamp": {"title": [{"text": {"content": title}}]}}
    for name, value in (number_fields or {}).items():
        properties[name] = {"number": value}
    if text:
        properties["Issues"] = {"rich_text": [{"text": {"content": text[:2000]}}]}

    return _request("POST", "/pages", json={"parent": {"database_id": database_id}, "properties": properties})


def write_analytics_report(database_id: str, report: dict):
    return write_report(
        database_id,
        title=report["timestamp"],
        number_fields=dict(report.get("metrics", {})),
    )


def write_qa_report(database_id: str, report: dict):
    issues_text = "\n".join(report["issues"][:50]) if report["issues"] else "Нет проблем"
    return write_report(
        database_id,
        title=report["timestamp"],
        number_fields={"Issues count": report["issues_count"]},
        text=issues_text,
    )


def get_processing_times() -> dict:
    """Заглушка под расширенную аналитику (New→Routed→Done→Replied→Archived)."""
    return {"avg_processing_time": "N/A", "avg_reply_time": "N/A"}
