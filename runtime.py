# runtime.py
"""Дирижёр AgentOS: запускает всех агентов параллельно, следит за heartbeat.

- каждый агент живёт в своём потоке и своём ритме;
- статусы пишутся в data/runtime_status.json (читается API);
- корректное завершение по SIGINT/SIGTERM или файлу data/stop.flag;
- state.json агентов пишется атомарно (см. system/utils.py).
"""

import importlib
import os
import signal
import threading
import time
from datetime import datetime, timezone

from api.state.registry import REGISTRY_PATH, write_status
from system import config

ROOT = os.path.dirname(os.path.abspath(__file__))
STOP_FLAG = os.path.join(ROOT, "data", "stop.flag")

RUNNING = True
_lock = threading.Lock()
_agents_state: dict = {}
_started_at = time.time()


def _stop(signum, frame):
    global RUNNING
    RUNNING = False
    print("\n[Runtime] Получен сигнал остановки...")


signal.signal(signal.SIGINT, _stop)
signal.signal(signal.SIGTERM, _stop)


def load_agents_list():
    agents_dir = os.path.join(ROOT, "agents")
    return sorted(
        name for name in os.listdir(agents_dir)
        if os.path.isdir(os.path.join(agents_dir, name))
        and os.path.exists(os.path.join(agents_dir, name, "agent.py"))
    )


def publish_status():
    with _lock:
        snapshot = {
            "running": RUNNING,
            "pid": os.getpid(),
            "started_at": datetime.fromtimestamp(_started_at, timezone.utc).isoformat(),
            "uptime_seconds": int(time.time() - _started_at),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "agents": {k: dict(v) for k, v in _agents_state.items()},
        }
    try:
        write_status(snapshot)
    except OSError:
        pass


def run_agent(name: str):
    module = importlib.import_module(f"agents.{name}.agent")
    agent = module.Agent()

    with _lock:
        _agents_state[name] = {"status": "running", "rhythm": agent.rhythm, "errors": 0,
                               "last_run": None}
    print(f"[Runtime] Агент '{name}' запущен. Ритм: {agent.rhythm} сек")

    while RUNNING:
        ok = agent.run_once()
        with _lock:
            st = _agents_state[name]
            st["last_run"] = datetime.now(timezone.utc).isoformat()
            st["errors"] = agent.consecutive_errors
            st["status"] = "running" if ok else "degraded"
        time.sleep(agent.rhythm)

    with _lock:
        _agents_state[name]["status"] = "stopped"
    print(f"[Runtime] Агент '{name}' остановлен.")


def main():
    global RUNNING
    config.load_env()

    # свежий запуск — убираем старый стоп-флаг
    if os.path.exists(STOP_FLAG):
        os.unlink(STOP_FLAG)

    names = load_agents_list()
    print("[Runtime] Найдены агенты:", names)

    threads = []
    for name in names:
        t = threading.Thread(target=run_agent, args=(name,), daemon=True, name=f"agent-{name}")
        t.start()
        threads.append(t)

    print("[Runtime] Все агенты запущены. PID:", os.getpid())

    try:
        while RUNNING:
            if os.path.exists(STOP_FLAG):
                os.unlink(STOP_FLAG)
                RUNNING = False
            publish_status()
            time.sleep(2)
    finally:
        publish_status()
        print("[Runtime] Ожидание завершения потоков...")
        for t in threads:
            t.join(timeout=10)
        write_status({"running": False, "agents": _agents_state})
        print("[Runtime] Система остановлена.")


if __name__ == "__main__":
    main()
