# agents/responder/agent.py
"""ResponderAgent — ответы клиентам на выполненные задачи."""

from agents.base import BaseAgent
from system.notion import get_done_items, update_reply_status
from system.smtp import send_email


class Agent(BaseAgent):
    name = "responder"
    default_rhythm = 120

    def build_reply(self, item) -> str:
        template = self.config.get("reply_template", "{body}")
        try:
            return template.format(subject=item.get("subject", ""), body=item.get("body", ""))
        except (KeyError, IndexError):
            return template

    def tick(self):
        items = get_done_items()
        if not items:
            self.log.debug("Нет задач для ответа.")
            return

        self.log.info("Найдено задач: %s", len(items))
        from_email = self.config.get("from_email", "")

        for item in items:
            if not item.get("sender"):
                self.log.warning("UID=%s: пустой отправитель, пропуск", item["uid"])
                continue

            reply_text = self.build_reply(item)
            sent = send_email(
                to=item["sender"],
                subject=f"Re: {item.get('subject', '')}",
                body=reply_text,
                from_email=from_email,
            )
            if not sent:
                # оставляем статус Done — попробуем ответить в следующем такте
                self.log.error("UID=%s: письмо не отправлено, повтор позже", item["uid"])
                continue

            updated = update_reply_status(item["id"], "Replied", reply_text=reply_text)
            if updated is None:
                self.log.error("UID=%s: ответ отправлен, но Notion не обновился", item["uid"])
            else:
                self.log.info("Ответ отправлен для UID=%s", item["uid"])

        self.save_state()
