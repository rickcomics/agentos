# shutdown.py
"""Аккуратная остановка runtime: создаёт stop.flag, который подхватывает дирижёр."""

import os
import sys

from api.state.registry import REGISTRY_PATH
from system.utils import atomic_write

STOP_FLAG = os.path.join(os.path.dirname(REGISTRY_PATH), "stop.flag")


def main():
    atomic_write(STOP_FLAG, "stop")
    print(f"[Shutdown] Флаг остановки создан: {STOP_FLAG}")
    print("[Shutdown] Runtime завершится на ближайшем тике (до ~2 секунд).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
