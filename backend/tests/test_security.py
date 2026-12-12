from fastapi.testclient import TestClient

from .conftest import PROFILE


def test_foreign_origin_is_rejected(client: TestClient) -> None:
    r = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403


def test_own_origin_allowed(client: TestClient) -> None:
    r = client.get("/api/health", headers={"Origin": "http://127.0.0.1:8765"})
    assert r.status_code == 200


def test_dns_rebinding_host_rejected(client: TestClient) -> None:
    r = client.get("/api/health", headers={"Host": "attacker.example:8765"})
    assert r.status_code == 403


def test_simple_form_post_rejected(client: TestClient) -> None:
    # A cross-site HTML form can only send "simple" content types; these must never mutate state.
    r = client.put(
        "/api/profile",
        content="user_name=x",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 415
    r = client.post("/api/memories", content='{"content":"x"}', headers={"Content-Type": "text/plain"})
    assert r.status_code == 415


def test_security_headers(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"


def test_profile_put_json_ok(client: TestClient) -> None:
    assert client.put("/api/profile", json=PROFILE).status_code == 200
