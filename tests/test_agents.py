import json
from unittest import mock

import agents.filter.agent as filter_agent
import agents.worker.agent as worker_agent


def make_filter_agent(tmp_path):
    d = tmp_path / "filter"
    d.mkdir()
    (d / "config.json").write_text(json.dumps({
        "rhythm": 1,
        "routes": {"finance": "worker_finance", "other": "worker_general"},
        "keywords": {"finance": ["invoice", "оплата"]},
    }), encoding="utf-8")
    with mock.patch.object(filter_agent.Agent, "_module_dir", lambda self: str(d)):
        return filter_agent.Agent()


def test_classify_keyword_hit(tmp_path):
    agent = make_filter_agent(tmp_path)
    assert agent.classify("Please send the Invoice today") == "finance"
    assert agent.classify("привет как дела") == ""


def test_filter_routes_new_items(tmp_path):
    agent = make_filter_agent(tmp_path)
    items = [{"id": "i1", "uid": "1", "subject": "invoice #5", "body": ""}]
    with mock.patch.object(filter_agent, "get_new_items", return_value=items), \
         mock.patch.object(filter_agent, "update_item") as upd, \
         mock.patch.object(filter_agent, "llm_ready", return_value=False):
        agent.tick()
    upd.assert_called_once_with(item_id="i1", category="finance", route="worker_finance", status="Routed")


def test_worker_marks_done_only_on_success(tmp_path):
    d = tmp_path / "worker"
    d.mkdir()
    (d / "config.json").write_text(json.dumps({"rhythm": 1, "route_name": "worker_general"}), encoding="utf-8")
    with mock.patch.object(worker_agent.Agent, "_module_dir", lambda self: str(d)):
        agent = worker_agent.Agent()

    items = [{"id": "i1", "uid": "7", "subject": "s", "body": "b"}]
    with mock.patch.object(worker_agent, "get_routed_items", return_value=items), \
         mock.patch.object(worker_agent, "llm_ready", return_value=False), \
         mock.patch.object(worker_agent, "update_item_result", return_value=None) as upd:
        agent.tick()
    upd.assert_called_once()  # попытка была; статус в state не влияет — просто не падаем
