# agents/integrator/agent.py
"""IntegratorAgent — внешние интеграции (webhook и т.п.) для завершённых задач.

Учитывает флаг Integrated, чтобы не отправлять одно и то же повторно,
и помечает Integrated только при успешном webhook.
"""

from datetime import datetime, timezone

import requests

from agents.base import BaseAgent
from system.notion import get_items_by_status, mark_integrated


class Agent(BaseAgent):
    name = "integrator"
    default_rhythm = 300

    @staticmethod
    def default_state():
        return {"last_sync": 0}

    def sync_webhook(self, item, cfg) -> bool:
        url = cfg.get("url")
        if not url:
            return False

        payload = {
            "uid": item["uid"],
            "sender": item.get("sender"),
            "subject": item.get("subject"),
            "body": item.get("body"),
            "status": item.get("status"),
            "result": item.get("result"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        try:
            r = requests.post(url, json=payload, timeout=10)
            ok = r.ok
            self.log.info("Webhook UID=%s → %s", item["uid"], r.status_code)
            return ok
        except requests.RequestException as e:
            self.log.error("Webhook UID=%s: %s", item["uid"], e)
            return False

    def tick(self):
        sync_status = self.config.get("sync_status", "Done")
        items = [i for i in get_items_by_status(sync_status) if not i.get("integrated")]
        if not items:
            self.log.debug("Нет задач для интеграции.")
            return

        self.log.info("К синхронизации: %s", len(items))
        webhook_cfg = self.integrations().get("webhook", {})
        enabled = webhook_cfg.get("enabled")

        for item in items:
            success = True
            if enabled:
                success = self.sync_webhook(item, webhook_cfg)
            if success:
                mark_integrated(item_id=item["id"])

        self.state["last_sync"] = datetime.now(timezone.utc).isoformat()
        self.save_state()

    def integrations(self) -> dict:
        return self.config.get("integrations", {})
