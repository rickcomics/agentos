from unittest import mock

from fastapi.testclient import TestClient

from system import config


def get_client():
    config.reset_cache()
    import api.server as server
    return TestClient(server.app)


def test_status_requires_key():
    client = get_client()
    r = client.get("/status/")
    assert r.status_code == 401


def test_status_ok_with_key():
    client = get_client()
    with mock.patch("api.routes.status.read_status", return_value={"running": True, "agents": {"intake": {"status": "running"}}}):
        r = client.get("/status/", headers={"Authorization": "Bearer dev-key"})
    assert r.status_code == 200
    assert r.json()["system"] == "running"


def test_submit_lead_validation():
    client = get_client()
    from api import deps
    deps._buckets.clear()  # не зависим от rate-limit окна других тестов
    r = client.post("/data/submit", json={"email": "x", "message": "hi"},
                    headers={"Authorization": "Bearer dev-key"})
    assert r.status_code in (422, 400)  # pydantic min_length


def test_rate_limit_blocks_burst():
    from api import deps
    deps._buckets.clear()
    client = get_client()
    headers = {"Authorization": "Bearer dev-key"}
    first = client.get("/status/", headers=headers)
    second = client.get("/status/", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 429
    deps._buckets.clear()


def test_unknown_route_404():
    client = get_client()
    from api import deps
    deps._buckets.clear()
    r = client.get("/nope", headers={"Authorization": "Bearer dev-key"})
    assert r.status_code == 404
