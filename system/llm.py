# system/llm.py
"""Мост к LLM: любой OpenAI-совместимый endpoint (ollama, vLLM, OpenAI...).

Если LLM не настроен или недоступен — тихий fallback на None,
агенты должны уметь работать без него (эвристики/шаблоны).
"""

import requests

from system import config
from system.logger import get_logger

log = get_logger("llm")

TIMEOUT = 60


def is_configured() -> bool:
    return bool(config.get("LLM_API_URL"))


def complete(prompt: str, system: str = "", temperature: float = 0.3):
    """Возвращает текст ответа модели или None, если LLM недоступен."""
    if not is_configured():
        return None

    url = config.get("LLM_API_URL").rstrip("/") + "/chat/completions"
    headers = {"Content-Type": "application/json"}
    api_key = config.get("LLM_API_KEY")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": config.get("LLM_MODEL", "qwen2.5:7b"),
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:  # noqa: BLE001 — мост не должен ронять агента
        log.warning("LLM недоступен (%s), fallback на эвристику", e)
        return None
