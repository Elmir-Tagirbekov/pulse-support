import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.api import chat
from app.services.ai_service import AIServiceError
from app.services.conversation_service import ConversationService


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


@pytest.mark.parametrize(
    "status_code",
    [429, 502, 503, 500]
)
def test_chat_returns_ai_service_error_status(
    monkeypatch,
    status_code
):

    def fake_error(message, conversation_id):
        raise AIServiceError(
            "AI service error",
            status_code=status_code
        )

    monkeypatch.setattr(
        chat,
        "generate_response",
        fake_error
    )

    response = client.post(
        "/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == status_code
    assert response.json()["detail"] == "AI service error"


def test_chat_validation():

    response = client.post(
        "/chat",
        json={"message": ""}
    )

    assert response.status_code == 422


def test_get_conversation_history(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "api.db")
    )

    monkeypatch.setattr(
        chat,
        "conversation_service",
        service
    )

    conversation_id = "test-history"

    service.add_message(
        conversation_id,
        "user",
        "Hello"
    )

    service.add_message(
        conversation_id,
        "assistant",
        "Hello! How can I help?"
    )

    response = client.get(
        f"/chat/{conversation_id}/history"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == conversation_id
    assert data["total_messages"] == 2
    assert data["messages"][0]["role"] == "user"
    assert data["messages"][0]["content"] == "Hello"
    assert data["messages"][1]["role"] == "assistant"


def test_get_nonexistent_conversation_history(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "api.db")
    )

    monkeypatch.setattr(
        chat,
        "conversation_service",
        service
    )

    response = client.get(
        "/chat/nonexistent/history"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"