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

    service.add_message("conversation-1", "user", "Hello")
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
    assert data["limit"] == 10
    assert data["offset"] == 0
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
        "total": 0,
        "limit": 10,
        "offset": 0
    }


def test_get_conversations_with_pagination(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "pagination.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message("conversation-1", "user", "Hello 1")
    service.add_message("conversation-2", "user", "Hello 2")
    service.add_message("conversation-3", "user", "Hello 3")

    first_response = client.get(
        "/conversations?limit=1&offset=0"
    )

    second_response = client.get(
        "/conversations?limit=1&offset=1"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert first_data["total"] == 3
    assert second_data["total"] == 3

    assert first_data["limit"] == 1
    assert second_data["limit"] == 1

    assert first_data["offset"] == 0
    assert second_data["offset"] == 1

    assert len(first_data["conversations"]) == 1
    assert len(second_data["conversations"]) == 1

    assert (
        first_data["conversations"][0]["id"]
        != second_data["conversations"][0]["id"]
    )


def test_get_conversations_invalid_limit():

    response = client.get("/conversations?limit=0")

    assert response.status_code == 422


def test_get_conversations_invalid_offset():

    response = client.get("/conversations?offset=-1")

    assert response.status_code == 422


def test_get_conversations_limit_too_large():

    response = client.get("/conversations?limit=101")

    assert response.status_code == 422


def test_get_conversation_by_id(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "conversation_detail.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message("conversation-1", "user", "Hello")
    service.add_message(
        "conversation-1",
        "assistant",
        "Hello! How can I help?"
    )

    response = client.get("/conversations/conversation-1")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == "conversation-1"
    assert data["total_messages"] == 2
    assert len(data["messages"]) == 2

    assert data["messages"][0] == {
        "role": "user",
        "content": "Hello"
    }

    assert data["messages"][1] == {
        "role": "assistant",
        "content": "Hello! How can I help?"
    }

    assert data["created_at"]
    assert data["updated_at"]


def test_get_nonexistent_conversation(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "nonexistent.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.get(
        "/conversations/non-existent-conversation"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Conversation not found"
    }


def test_delete_conversation(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "delete.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message(
        "conversation-to-delete",
        "user",
        "Hello"
    )

    service.add_message(
        "conversation-to-delete",
        "assistant",
        "Hello! How can I help?"
    )

    response = client.delete(
        "/conversations/conversation-to-delete"
    )

    assert response.status_code == 204
    assert response.content == b""

    assert service.get_conversation(
        "conversation-to-delete"
    ) is None

    assert service.get_history(
        "conversation-to-delete"
    ) == []

    assert service.get_conversations_count() == 0


def test_delete_nonexistent_conversation(monkeypatch, tmp_path):

    service = ConversationService(
        str(tmp_path / "delete_nonexistent.db")
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.delete(
        "/conversations/non-existent-conversation"
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": "Conversation not found"
    }