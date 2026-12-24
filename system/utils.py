# system/utils.py
"""Общие утилиты: атомарная запись, чтение JSON, безопасные срезы текста."""

import json
import os
import tempfile


def read_json(path: str, default=None):
    """Читает JSON-файл; при отсутствии/битом файле возвращает default."""
    if default is None:
        default = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def atomic_write(path: str, content: str):
    """Атомарная запись: пишем во временный файл и переименовываем.

    Гарантирует, что state.json не окажется обрезанным при падении процесса
    посреди записи.
    """
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def save_json(path: str, data):
    atomic_write(path, json.dumps(data, ensure_ascii=False, indent=4))


def truncate(text: str, limit: int) -> str:
    """Безопасный срез строки (None → '')."""
    return (text or "")[:limit]
