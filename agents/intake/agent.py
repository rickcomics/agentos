# agents/intake/agent.py
"""IntakeAgent — приём писем из IMAP и создание задач в Notion."""

from datetime import datetime, timezone

from agents.base import BaseAgent
from system.imap import fetch_messages
from system.notion import create_item


class Agent(BaseAgent):
    name = "intake"
    default_rhythm = 10

    @staticmethod
    def default_state():
        return {"last_uid": 0}

    def tick(self):
        last_uid = int(self.state.get("last_uid", 0))
        mailbox = self.config.get("mailbox", "INBOX")
        batch_size = int(self.config.get("batch_size", 5))

        messages = fetch_messages(mailbox=mailbox, since_uid=last_uid, limit=batch_size)
        if not messages:
            self.log.debug("Новых писем нет.")
            return

        self.log.info("Найдено новых писем: %s", len(messages))

        for uid, msg in messages:
            data = {
                "uid": uid,
                "sender": msg.get("from", ""),
                "subject": msg.get("subject", ""),
                "body": (msg.get("body") or "")[:2000],
                "received_at": datetime.now(timezone.utc).isoformat(),
            }

            created = create_item(data)
            if created is None:
                # не двигаем last_uid — письмо будет повторно обработано в следующем такте
                self.log.error("Не удалось создать задачу для UID=%s, останов batches", uid)
                break

            self.state["last_uid"] = uid
            self.save_state()
            self.log.info("Создана задача для письма UID=%s", uid)
