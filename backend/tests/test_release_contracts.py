from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_critical_routes_are_documented() -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/api/v1/chat/conversations" in paths
    assert "/api/v1/research/start" in paths
    assert "/api/v1/documents/{document_id}/summarize" in paths
    assert "/api/v1/exports/create" in paths


def test_protected_critical_routes_require_authentication() -> None:
    assert client.get("/api/v1/chat/conversations").status_code == 401
    assert client.post("/api/v1/research/start", json={"research_question": "What changed?", "document_ids": ["doc"]}).status_code == 401
    assert client.post("/api/v1/comparison/create", json={"document_ids": ["one", "two"]}).status_code == 401
