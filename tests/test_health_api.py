from fastapi.testclient import TestClient

from app.main import app
from app import main


client = TestClient(app)


def test_health_check_healthy(monkeypatch):

    monkeypatch.setattr(
        main.conversation_service,
        "check_database_connection",
        lambda: True
    )

    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "database": "connected"
    }


def test_health_check_database_unavailable(monkeypatch):

    monkeypatch.setattr(
        main.conversation_service,
        "check_database_connection",
        lambda: False
    )

    response = client.get("/health")

    assert response.status_code == 503

    assert response.json() == {
        "detail": {
            "status": "unhealthy",
            "database": "disconnected"
        }
    }