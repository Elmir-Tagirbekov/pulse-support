import sqlite3

import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.api import chat
from app.api.auth import get_current_user
from app.services.ai_service import AIServiceError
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


def test_chat_requires_authentication():

    app.dependency_overrides.pop(get_current_user, None)

    response = client.post(
        "/chat",
        json={"message": "Hello"}
    )

    assert response.status_code == 401


def test_chat_success(monkeypatch, authenticated_user):

    def fake_response(message, conversation_id, user_id):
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


def test_chat_error(monkeypatch, authenticated_user):

    def fake_error(message, conversation_id, user_id):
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
    authenticated_user,
    status_code
):

    def fake_error(message, conversation_id, user_id):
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


def test_chat_validation(authenticated_user):

    response = client.post(
        "/chat",
        json={"message": ""}
    )

    assert response.status_code == 422


def test_chat_cannot_access_another_users_conversation(
    monkeypatch,
    authenticated_user,
    tmp_path
):

    service = ConversationService(
        str(tmp_path / "api.db")
    )

    create_test_user(tmp_path / "api.db", "another-user")

    service.add_message(
        "private-conversation",
        "another-user",
        "user",
        "Private message"
    )

    monkeypatch.setattr(
        chat,
        "conversation_service",
        service
    )

    response = client.post(
        "/chat",
        json={
            "message": "Hello",
            "conversation_id": "private-conversation"
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"


def test_get_conversation_history(
    monkeypatch,
    authenticated_user,
    tmp_path
):

    db_path = tmp_path / "api.db"

    service = ConversationService(str(db_path))

    create_test_user(db_path, "test-user")

    monkeypatch.setattr(
        chat,
        "conversation_service",
        service
    )

    conversation_id = "test-history"

    service.add_message(
        conversation_id,
        "test-user",
        "user",
        "Hello"
    )

    service.add_message(
        conversation_id,
        "test-user",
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


def test_get_nonexistent_conversation_history(
    monkeypatch,
    authenticated_user,
    tmp_path
):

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


def test_user_cannot_access_another_users_history(
    monkeypatch,
    authenticated_user,
    tmp_path
):

    db_path = tmp_path / "api.db"

    service = ConversationService(str(db_path))

    create_test_user(db_path, "another-user")

    service.add_message(
        "private-conversation",
        "another-user",
        "user",
        "Private message"
    )

    monkeypatch.setattr(
        chat,
        "conversation_service",
        service
    )

    response = client.get(
        "/chat/private-conversation/history"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"