# agents/base.py
"""Базовый класс агента AgentOS.

Устраняет дублирование: загрузка config.json, чтение/атомарная запись state.json,
ритм, счётчики ошибок и backoff. Каждый агент — наследник BaseAgent с методом tick().
"""

import json
import os
import time

from system.logger import get_logger
from system.utils import read_json, save_json


class BaseAgent:
    name = "base"
    default_rhythm = 60

    def __init__(self):
        # путь к папке агента определяем по модулю: agents/<name>/agent.py
        module_file = self._module_dir()
        self.agent_dir = module_file

        cfg = read_json(os.path.join(module_file, "config.json"), default={})
        self.config = cfg
        self.rhythm = cfg.get("rhythm", self.default_rhythm)

        self.state_path = os.path.join(module_file, "state.json")
        self.state = read_json(self.state_path, default=self.default_state())

        self.log = get_logger(self.name)
        self.consecutive_errors = 0

    def _module_dir(self):
        import sys
        module = sys.modules.get(self.__class__.__module__)
        path = getattr(module, "__file__", None)
        if path:
            return os.path.dirname(os.path.abspath(path))
        return os.getcwd()

    @staticmethod
    def default_state():
        return {"last_timestamp": 0}

    def save_state(self):
        """Атомарная запись состояния — не оставляет обрезанный state.json."""
        save_json(self.state_path, self.state)

    def load_config(self):
        with open(os.path.join(self.agent_dir, "config.json"), "r", encoding="utf-8") as f:
            return json.load(f)

    # --- переопределяется в потомках ---

    def tick(self):
        """Один такт работы агента. Бросать исключения не нужно — runtime перехватит."""
        raise NotImplementedError

    # --- цикл жизни ---

    def run_once(self) -> bool:
        """Один запуск с учётом backoff при ошибках. Возвращает True при успехе."""
        try:
            self.tick()
            self.consecutive_errors = 0
            return True
        except Exception as e:  # noqa: BLE001
            self.consecutive_errors += 1
            delay = min(self.rhythm * (2 ** min(self.consecutive_errors, 5)), 900)
            self.log.error("Ошибка (%s-й подряд), пауза %s сек: %s",
                           self.consecutive_errors, delay, e)
            time.sleep(min(delay, 60))  # доп. задержка внутри такта
            return False
