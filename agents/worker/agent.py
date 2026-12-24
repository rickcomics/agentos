# agents/worker/agent.py
"""WorkerAgent — выполнение задач своего маршрута.

Обработка: summary через LLM (если настроен), иначе детерминированная заглушка.
Статус меняется на Done только если запись результата в Notion успешна.
"""

from agents.base import BaseAgent
from system.llm import complete as llm_complete, is_configured as llm_ready
from system.notion import get_routed_items, update_item_result


class Agent(BaseAgent):
    name = "worker"
    default_rhythm = 60

    def process(self, item) -> str:
        if llm_ready():
            answer = llm_complete(
                prompt=f"Сформулируй краткий результат по письму.\n\n"
                       f"Тема: {item.get('subject', '')}\nТекст: {item.get('body', '')}",
                system="Ты — рабочий агент автономной компании. Ответь коротко и по делу.",
            )
            if answer:
                return answer[:2000]
        return f"Задача UID={item['uid']} обработана."

    def tick(self):
        route_name = self.config.get("route_name", "worker_general")
        items = get_routed_items(route_name)
        if not items:
            self.log.debug("Нет задач для маршрута '%s'.", route_name)
            return

        self.log.info("Найдено задач (%s): %s", route_name, len(items))

        for item in items:
            result = self.process(item)
            updated = update_item_result(item_id=item["id"], result=result, status="Done")
            if updated is None:
                self.log.error("Не удалось сохранить результат для UID=%s", item["uid"])
                continue
            self.log.info("UID=%s выполнен", item["uid"])

        self.save_state()
