# api/state/registry.py
"""Разделяемое состояние runtime: статусы агентов и heartbeat.

runtime.py обновляет реестр, API читает его из файла JSON — так сервер и
дирижёр могут жить в разных процессах без соккетов и БД.
"""

import os

from system.utils import read_json, save_json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REGISTRY_PATH = os.path.join(ROOT, "data", "runtime_status.json")


def write_status(payload: dict):
    save_json(REGISTRY_PATH, payload)


def read_status() -> dict:
    return read_json(REGISTRY_PATH, default={"running": False, "agents": {}})
