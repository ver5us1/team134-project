from fastapi.testclient import TestClient


def login(client: TestClient, username: str, password: str) -> dict[str, str]:
    response = client.post(
        "/auth/token",
        data={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_info_health_and_models(client: TestClient) -> None:
    info = client.get("/info")
    assert info.status_code == 200
    assert info.json()["model_version"] == "huber_v1"

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    models = client.get("/models")
    assert models.status_code == 200
    versions = [item["version"] for item in models.json()["models"]]
    assert "huber_v1" in versions


def test_forward_validation_errors(client: TestClient) -> None:
    missing_field = client.post(
        "/forward",
        json={
            "timestamp": "2025-01-15T12:00:00Z",
            "consumption": 4800.0,
        },
    )
    assert missing_field.status_code == 422

    naive_timestamp = client.post(
        "/forward",
        json={
            "timestamp": "2025-01-15T12:00:00",
            "consumption": 4800.0,
            "wind": 80.0,
            "solar": 250.0,
            "nuclear": 1900.0,
            "temperature": 3.2,
            "exchange_net_export": -1100.0,
        },
    )
    assert naive_timestamp.status_code == 422

    negative_consumption = client.post(
        "/forward",
        json={
            "timestamp": "2025-01-15T12:00:00Z",
            "consumption": -1.0,
            "wind": 80.0,
            "solar": 250.0,
            "nuclear": 1900.0,
            "temperature": 3.2,
            "exchange_net_export": -1100.0,
        },
    )
    assert negative_consumption.status_code == 422


def test_forward_history_and_stats(
    client: TestClient,
    forward_payload: dict[str, object],
) -> None:
    response = client.post("/forward", json=forward_payload)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["model_version"] == "huber_v1"
    assert body["predicted_price"] >= 0

    history = client.get("/history")
    assert history.status_code == 200
    assert history.json()["total"] == 1

    stats = client.get("/stats")
    assert stats.status_code == 200
    stats_body = stats.json()
    assert stats_body["total_calls"] >= 1
    assert any(item["path"] == "/forward" for item in stats_body["by_path"])
    assert stats_body["latency"]["p95_ms"] >= 0


def test_forward_missing_history_returns_404(
    client: TestClient,
    forward_payload: dict[str, object],
) -> None:
    payload = dict(forward_payload)
    payload["timestamp"] = "2025-01-15T13:00:00Z"
    response = client.post("/forward", json=payload)
    assert response.status_code == 404


def test_delete_history_requires_admin(
    client: TestClient,
    forward_payload: dict[str, object],
    admin_password: str,
    viewer_password: str,
) -> None:
    assert client.post("/forward", json=forward_payload).status_code == 200

    no_token = client.delete("/history")
    assert no_token.status_code == 401

    bad_token = client.delete(
        "/history",
        headers={"Authorization": "Bearer definitely-invalid"},
    )
    assert bad_token.status_code == 401

    viewer_headers = login(client, "viewer", viewer_password)
    forbidden = client.delete("/history", headers=viewer_headers)
    assert forbidden.status_code == 403

    admin_headers = login(client, "admin", admin_password)
    deleted = client.delete("/history", headers=admin_headers)
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] == 1

    assert client.get("/history").json()["total"] == 0


def test_bad_login(client: TestClient) -> None:
    response = client.post(
        "/auth/token",
        data={"username": "admin", "password": "wrong"},
    )
    assert response.status_code == 401
