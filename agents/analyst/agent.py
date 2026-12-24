# agents/analyst/agent.py
"""AnalystAgent — метрики по статусам и отчёт в базу аналитики."""

from datetime import datetime, timezone

from agents.base import BaseAgent
from system import config
from system.notion import (
    count_items_by_status,
    get_processing_times,
    write_analytics_report,
)

STATUSES = ["New", "Routed", "Done", "Replied", "Archived"]


class Agent(BaseAgent):
    name = "analyst"
    default_rhythm = 1800

    @staticmethod
    def default_state():
        return {"last_report": 0}

    def tick(self):
        metrics = {status: count_items_by_status(status) for status in STATUSES}
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metrics": metrics,
            "processing_times": get_processing_times(),
        }
        self.log.info("Метрики: %s", metrics)

        report_db = config.get("ANALYTICS_DB")
        if not report_db:
            self.log.warning("ANALYTICS_DB не задан — отчёт не записан.")
        else:
            written = write_analytics_report(report_db, report)
            if written is None:
                self.log.error("Не удалось записать аналитический отчёт.")
                return

        self.state["last_report"] = report["timestamp"]
        self.save_state()
        self.log.info("Отчёт создан.")
