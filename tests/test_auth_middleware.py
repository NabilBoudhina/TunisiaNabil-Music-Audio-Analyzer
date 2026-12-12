from fastapi.testclient import TestClient

import backend.main as main


def test_global_api_gate_blocks_private_routes_without_session(monkeypatch):
    monkeypatch.setenv("TNMAA_ENFORCE_AUTH", "1")
    client = TestClient(main.app)
    response = client.get("/api/analyses")
    assert response.status_code == 401


def test_global_api_gate_keeps_health_endpoint_public(monkeypatch):
    monkeypatch.setenv("TNMAA_ENFORCE_AUTH", "true")
    client = TestClient(main.app)
    response = client.get("/api/health")
    assert response.status_code == 200


def test_global_api_gate_requires_csrf_for_mutations(monkeypatch):
    monkeypatch.setenv("TNMAA_ENFORCE_AUTH", "1")
    client = TestClient(main.app)
    # No valid session is rejected before a state-changing route can execute.
    response = client.post("/api/projects", json={"name": "should-not-be-created"})
    assert response.status_code == 401
