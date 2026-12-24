# agents/filter/agent.py
"""FilterAgent — классификация входящих задач и маршрутизация.

Сначала эвристика по ключевым словам из config.json; если ничего не найдено
и настроен LLM — пробуем классифицировать через него; иначе 'other'.
"""

from agents.base import BaseAgent
from system.llm import complete as llm_complete, is_configured as llm_ready
from system.notion import get_new_items, update_item

VALID_STATUSES_HINT = ("finance", "tech", "personal", "other")


class Agent(BaseAgent):
    name = "filter"
    default_rhythm = 30

    def classify(self, text: str) -> str:
        lowered = text.lower()
        for category, words in self.config.get("keywords", {}).items():
            if any(w.lower() in lowered for w in words):
                return category
        return ""

    def classify_with_llm(self, text: str) -> str:
        categories = list(self.config.get("routes", {}).keys()) or list(VALID_STATUSES_HINT)
        answer = llm_complete(
            prompt=f"Определи категорию письма. Категории: {', '.join(categories)}. "
                   f"Ответь одним словом.\n\n{text[:1500]}",
            system="Ты — классификатор входящей корреспонденции.",
        )
        if answer:
            candidate = answer.strip().lower()
            if candidate in categories:
                return candidate
        return ""

    def tick(self):
        items = get_new_items()
        if not items:
            self.log.debug("Новых задач нет.")
            return

        self.log.info("Найдено новых задач: %s", len(items))
        routes = self.config.get("routes", {})

        for item in items:
            text = f"{item.get('subject', '')} {item.get('body', '')}"

            category = self.classify(text)
            if not category and llm_ready():
                category = self.classify_with_llm(text)
            if not category:
                category = "other"

            route = routes.get(category, "worker_general")
            result = update_item(item_id=item["id"], category=category, route=route, status="Routed")

            if result is None:
                self.log.error("Не удалось маршрут-обновить UID=%s", item["uid"])
                continue

            self.log.info("UID=%s → %s → %s", item["uid"], category, route)

        self.state["last_timestamp"] = self._now()
        self.save_state()

    @staticmethod
    def _now() -> str:
        return datetime_now()


def datetime_now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()
