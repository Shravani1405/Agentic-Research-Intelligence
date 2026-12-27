
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "online"


def test_health_endpoint():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_empty_prompt_rejected():
    response = client.post(
        "/api/v1/gemini-test",
        json={"prompt": ""}
    )

    assert response.status_code == 422
