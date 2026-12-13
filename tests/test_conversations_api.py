from fastapi.testclient import TestClient

from app.main import app
from app.api import conversations
from app.services.conversation_service import ConversationService


client = TestClient(app)


def test_get_conversations(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "conversations.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message(
        "conversation-1",
        "user",
        "Hello"
    )

    service.add_message(
        "conversation-1",
        "assistant",
        "Hello! How can I help?"
    )

    service.add_message(
        "conversation-2",
        "user",
        "I need help with my order"
    )

    response = client.get("/conversations")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["conversations"]) == 2

    first_conversation = data["conversations"][0]
    second_conversation = data["conversations"][1]

    assert first_conversation["id"] == "conversation-2"
    assert first_conversation["total_messages"] == 1

    assert second_conversation["id"] == "conversation-1"
    assert second_conversation["total_messages"] == 2

    assert first_conversation["created_at"]
    assert first_conversation["updated_at"]


def test_get_empty_conversations(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "empty.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.get("/conversations")

    assert response.status_code == 200
    assert response.json() == {
        "conversations": [],
        "total": 0
    }