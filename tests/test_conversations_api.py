import sqlite3

import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.api import conversations
from app.api.auth import get_current_user
from app.services.conversation_service import ConversationService


client = TestClient(app)


@pytest.fixture
def authenticated_user():

    app.dependency_overrides[get_current_user] = lambda: {
        "id": "test-user"
    }

    yield

    app.dependency_overrides.pop(get_current_user, None)


def create_test_user(db_path, user_id):

    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            INSERT INTO users (
                id,
                email,
                password_hash,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                user_id,
                f"{user_id}@example.com",
                "test-hash",
                "2026-01-01T00:00:00+00:00"
            )
        )


def test_get_conversations(monkeypatch, tmp_path, authenticated_user):

    db_path = tmp_path / "conversations.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message("conversation-1", "test-user", "user", "Hello")
    service.add_message(
        "conversation-1",
        "test-user",
        "assistant",
        "Hello! How can I help?"
    )
    service.add_message(
        "conversation-2",
        "test-user",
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


def test_get_empty_conversations(monkeypatch, tmp_path, authenticated_user):

    service = ConversationService(str(tmp_path / "empty.db"))

    create_test_user(tmp_path / "empty.db", "test-user")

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


def test_get_conversations_with_pagination(
    monkeypatch,
    tmp_path,
    authenticated_user
):

    db_path = tmp_path / "pagination.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message("conversation-1", "test-user", "user", "Hello 1")
    service.add_message("conversation-2", "test-user", "user", "Hello 2")
    service.add_message("conversation-3", "test-user", "user", "Hello 3")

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


def test_get_conversations_invalid_limit(authenticated_user):

    response = client.get("/conversations?limit=0")

    assert response.status_code == 422


def test_get_conversations_invalid_offset(authenticated_user):

    response = client.get("/conversations?offset=-1")

    assert response.status_code == 422


def test_get_conversations_limit_too_large(authenticated_user):

    response = client.get("/conversations?limit=101")

    assert response.status_code == 422


def test_get_conversation_by_id(monkeypatch, tmp_path, authenticated_user):

    db_path = tmp_path / "conversation_detail.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message("conversation-1", "test-user", "user", "Hello")
    service.add_message(
        "conversation-1",
        "test-user",
        "assistant",
        "Hello! How can I help?"
    )

    response = client.get("/conversations/conversation-1")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == "conversation-1"
    assert data["total_messages"] == 2
    assert len(data["messages"]) == 2

    first_message = data["messages"][0]
    second_message = data["messages"][1]

    assert first_message["id"] is not None
    assert first_message["role"] == "user"
    assert first_message["content"] == "Hello"

    assert second_message["id"] is not None
    assert second_message["role"] == "assistant"
    assert second_message["content"] == "Hello! How can I help?"

    assert first_message["id"] != second_message["id"]

    assert data["created_at"]
    assert data["updated_at"]


def test_get_nonexistent_conversation(
    monkeypatch,
    tmp_path,
    authenticated_user
):

    service = ConversationService(str(tmp_path / "nonexistent.db"))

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


def test_user_cannot_view_another_users_conversation(
    monkeypatch,
    tmp_path,
    authenticated_user
):

    db_path = tmp_path / "private.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "another-user")

    service.add_message(
        "private-conversation",
        "another-user",
        "user",
        "Private message"
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.get(
        "/conversations/private-conversation"
    )

    assert response.status_code == 404


def test_delete_conversation(monkeypatch, tmp_path, authenticated_user):

    db_path = tmp_path / "delete.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    service.add_message(
        "conversation-to-delete",
        "test-user",
        "user",
        "Hello"
    )

    service.add_message(
        "conversation-to-delete",
        "test-user",
        "assistant",
        "Hello! How can I help?"
    )

    response = client.delete(
        "/conversations/conversation-to-delete"
    )

    assert response.status_code == 204
    assert response.content == b""

    assert service.get_conversation(
        "conversation-to-delete",
        "test-user"
    ) is None

    assert service.get_history(
        "conversation-to-delete",
        "test-user"
    ) == []

    assert service.get_conversations_count("test-user") == 0


def test_delete_nonexistent_conversation(
    monkeypatch,
    tmp_path,
    authenticated_user
):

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


def test_user_cannot_delete_another_users_conversation(
    monkeypatch,
    tmp_path,
    authenticated_user
):

    db_path = tmp_path / "delete_private.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "another-user")

    service.add_message(
        "private-conversation",
        "another-user",
        "user",
        "Private message"
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.delete(
        "/conversations/private-conversation"
    )

    assert response.status_code == 404

    assert service.conversation_exists(
        "private-conversation",
        "another-user"
    ) is True


def test_user_only_sees_own_conversations(
    monkeypatch,
    tmp_path,
    authenticated_user
):

    db_path = tmp_path / "isolation.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")
    create_test_user(db_path, "another-user")

    service.add_message(
        "my-conversation",
        "test-user",
        "user",
        "My message"
    )

    service.add_message(
        "private-conversation",
        "another-user",
        "user",
        "Another user's message"
    )

    monkeypatch.setattr(
        conversations,
        "conversation_service",
        service
    )

    response = client.get("/conversations")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 1
    assert len(data["conversations"]) == 1
    assert data["conversations"][0]["id"] == "my-conversation"