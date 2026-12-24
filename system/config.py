# system/config.py
"""Загрузка конфигурации из .env (без жёсткой зависимости от python-dotenv).

Значения из реального окружения (os.environ) имеют приоритет над .env,
что позволяет запускать систему в контейнерах/CI без файла .env.
"""

import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(PROJECT_ROOT, ".env")

_cache = {}
_loaded = False


def _parse_env_file(path: str) -> dict:
    env = {}
    if not os.path.exists(path):
        return env

    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            # снимаем кавычки, если значение обёрнуто в них
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            env[key] = value
    return env


def load_env(force_reload: bool = False) -> dict:
    """Возвращает конфиг: .env + поверх него переменные окружения."""
    global _cache, _loaded
    if _loaded and not force_reload:
        return _cache

    env = _parse_env_file(ENV_PATH)
    env.update({k: v for k, v in os.environ.items() if v != ""})

    _cache = env
    _loaded = True
    return env


def get(key: str, default: str = "") -> str:
    return load_env().get(key, default)


def require(key: str) -> str:
    """Как get, но падает с понятной ошибкой, если ключ не настроен."""
    value = load_env().get(key)
    if not value:
        raise RuntimeError(
            f"Переменная '{key}' не задана. Скопируйте .env.example в .env и заполните её."
        )
    return value


def reset_cache():
    """Для тестов: сбрасывает кэш конфигурации."""
    global _cache, _loaded
    _cache = {}
    _loaded = False
