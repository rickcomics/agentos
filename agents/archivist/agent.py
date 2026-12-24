# agents/archivist/agent.py
"""ArchivistAgent — архивация отвеченных задач."""

from datetime import datetime, timezone

from agents.base import BaseAgent
from system.notion import archive_item, get_items_by_status


class Agent(BaseAgent):
    name = "archivist"
    default_rhythm = 3600

    def tick(self):
        source = self.config.get("archive_status", "Replied")
        target = self.config.get("archive_to", "Archived")

        items = get_items_by_status(source)
        if not items:
            self.log.debug("Нет задач со статусом '%s'.", source)
            return

        self.log.info("К архивации: %s", len(items))
        archived = 0
        for item in items:
            ok = archive_item(
                item_id=item["id"],
                new_status=target,
                archived_at=datetime.now(timezone.utc).isoformat(),
            )
            if ok is not None:
                archived += 1

        self.state["last_timestamp"] = datetime.now(timezone.utc).isoformat()
        self.state["last_archived_count"] = archived
        self.save_state()
        self.log.info("Архивировано: %s/%s", archived, len(items))
