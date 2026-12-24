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
    r = client.post("/data/submit", json={"email": "x", "message": "hi"},
                    headers={"Authorization": "Bearer dev-key"})
    assert r.status_code in (422, 400)  # pydantic min_length


def test_unknown_route_404():
    client = get_client()
    r = client.get("/nope", headers={"Authorization": "Bearer dev-key"})
    assert r.status_code == 404
