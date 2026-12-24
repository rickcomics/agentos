# api/deps.py
"""Зависимости FastAPI: аутентификация по API-ключу и rate-limit."""

import time

from fastapi import HTTPException, Request

from system import config

_buckets: dict = {}


def check_auth(request: Request):
    api_key = config.get("API_KEY", "dev-key")
    key = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
    if not key or key != api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")


def check_rate_limit(request: Request):
    """Скользящее окно на IP: не чаще RATE_LIMIT_SECONDS между запросами."""
    try:
        interval = float(config.get("RATE_LIMIT_SECONDS", "0.5"))
    except ValueError:
        interval = 0.5

    client = request.client.host if request.client else "unknown"
    now = time.time()
    last = _buckets.get(client, 0)
    if interval > 0 and now - last < interval:
        raise HTTPException(status_code=429, detail="Too many requests")
    _buckets[client] = now
