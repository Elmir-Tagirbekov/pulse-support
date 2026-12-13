import sqlite3

import pytest

from app.services import ai_service
from app.services.conversation_service import ConversationService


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


def test_generate_response(monkeypatch, tmp_path):

    class FakeAgent:

        def __init__(self):
            self.received_history = []

        def get_response(self, message, history=None):
            self.received_history.append(list(history or []))
            return f"Test response: {message}"

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    test_database = tmp_path / "test_ai.db"

    service = ConversationService(str(test_database))

    create_test_user(test_database, "test-user")

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        service
    )

    message = "I need help with my order"
    conversation_id = "test-conversation"
    user_id = "test-user"

    response = ai_service.generate_response(
        message,
        conversation_id,
        user_id
    )

    assert isinstance(response, str)
    assert message in response
    assert len(response) > 0

    second_message = "Where is my order?"

    second_response = ai_service.generate_response(
        second_message,
        conversation_id,
        user_id
    )

    assert second_message in second_response

    history = service.get_history(
        conversation_id,
        user_id
    )

    assert len(history) == 4
    assert history[0]["content"] == message
    assert history[1]["content"] == response
    assert history[2]["content"] == second_message
    assert history[3]["content"] == second_response


def test_generate_response_empty_answer(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response(self, message, history=None):
            return ""

    test_database = tmp_path / "empty.db"

    service = ConversationService(str(test_database))

    create_test_user(test_database, "test-user")

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        service
    )

    with pytest.raises(ai_service.AIServiceError) as error:

        ai_service.generate_response(
            "Hello",
            "test-conversation",
            "test-user"
        )

    assert error.value.status_code == 502
    assert str(error.value) == "AI service returned an empty response."


def test_generate_response_configuration_error(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response(self, message, history=None):
            raise ValueError("Configuration error")

    test_database = tmp_path / "config.db"

    service = ConversationService(str(test_database))

    create_test_user(test_database, "test-user")

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        service
    )

    with pytest.raises(ai_service.AIServiceError) as error:

        ai_service.generate_response(
            "Hello",
            "test-conversation",
            "test-user"
        )

    assert error.value.status_code == 503
    assert str(error.value) == "Gemini service is not configured."


def test_generate_response_unexpected_error(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response(self, message, history=None):
            raise RuntimeError("Unexpected error")

    test_database = tmp_path / "unexpected.db"

    service = ConversationService(str(test_database))

    create_test_user(test_database, "test-user")

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        service
    )

    with pytest.raises(ai_service.AIServiceError) as error:

        ai_service.generate_response(
            "Hello",
            "test-conversation",
            "test-user"
        )

    assert error.value.status_code == 500

    assert str(error.value) == (
        "An unexpected error occurred in the AI service."
    )