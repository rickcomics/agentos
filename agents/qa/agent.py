# agents/qa/agent.py
"""QAAgent — проверки целостности данных и отчёт в QA-базу."""

from datetime import datetime, timezone

from agents.base import BaseAgent
from system import config
from system.notion import get_all_items, write_qa_report


class Agent(BaseAgent):
    name = "qa"
    default_rhythm = 600

    @staticmethod
    def default_state():
        return {"last_check": 0}

    def check(self, items) -> list:
        checks = self.config.get("checks", {})
        issues = []

        for item in items:
            uid = item.get("uid")
            status = item.get("status")

            if checks.get("missing_route") and status in ("Routed", "Done", "Replied") and not item.get("route"):
                issues.append(f"UID={uid}: отсутствует Route")
            if checks.get("missing_category") and status in ("Routed", "Done", "Replied") and not item.get("category"):
                issues.append(f"UID={uid}: отсутствует Category")
            if checks.get("empty_result") and status == "Done" and not item.get("result"):
                issues.append(f"UID={uid}: статус Done, но Result пустой")
            if checks.get("reply_missing") and status == "Replied" and not item.get("reply"):
                issues.append(f"UID={uid}: статус Replied, но письмо ответа не зафиксировано")

        return issues

    def tick(self):
        items = get_all_items()
        issues = self.check(items)

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "issues": issues,
            "issues_count": len(issues),
        }
        self.log.info("Проверено %s задач, проблем: %s", len(items), len(issues))

        qa_db = config.get("QA_DB")
        if not qa_db:
            self.log.warning("QA_DB не задан — отчёт не записан.")
        else:
            written = write_qa_report(qa_db, report)
            if written is None:
                self.log.error("Не удалось записать QA-отчёт.")
                return

        self.state["last_check"] = report["timestamp"]
        self.save_state()
