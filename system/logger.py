# system/logger.py
"""Единый логгер AgentOS: консоль + ротация файла в data/logs/agentos.log."""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "logs")
LOG_FILE = os.path.join(LOG_DIR, "agentos.log")

_configured = False


def get_logger(name: str) -> logging.Logger:
    global _configured
    logger = logging.getLogger("agentos")

    if not _configured:
        logger.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        logger.addHandler(sh)

        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            fh = RotatingFileHandler(LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            fh.setFormatter(fmt)
            logger.addHandler(fh)
        except OSError:
            pass  # если каталог недоступен — остаёмся только на консоли

        _configured = True

    return logger.getChild(name)
