from fastapi.testclient import TestClient

from app.main import app
from app.api import chat
from app.services.ai_service import AIServiceError

client = TestClient(app)


def test_chat_success(monkeypatch):

    def fake_response(message, conversation_id):
        return f"Test answer: {message}"

    monkeypatch.setattr(
        chat,
        "generate_response",
        fake_response
    )

    response = client.post(
        "/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "success"
    assert "Hello" in response.json()["answer"]
    assert response.json()["conversation_id"]


def test_chat_error(monkeypatch):

    def fake_error(message, conversation_id):
        raise AIServiceError("AI unavailable")

    monkeypatch.setattr(
        chat,
        "generate_response",
        fake_error
    )

    response = client.post(
        "/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 503


def test_chat_validation():

    response = client.post(
        "/chat",
        json={"message": ""}
    )

    assert response.status_code == 422