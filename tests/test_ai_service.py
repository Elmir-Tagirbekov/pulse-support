import sqlite3
from types import SimpleNamespace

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


def create_test_service(monkeypatch, tmp_path, database_name="test.db"):

    test_database = tmp_path / database_name

    service = ConversationService(str(test_database))

    create_test_user(test_database, "test-user")

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        service
    )

    return service


def test_generate_response(monkeypatch, tmp_path):

    class FakeAgent:

        def __init__(self):
            self.received_history = []

        def get_response(self, message, history=None):
            self.received_history.append(list(history or []))
            return f"Test response: {message}"

    service = create_test_service(
        monkeypatch,
        tmp_path
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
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

    service = create_test_service(
        monkeypatch,
        tmp_path,
        "empty.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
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

    create_test_service(
        monkeypatch,
        tmp_path,
        "config.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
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

    create_test_service(
        monkeypatch,
        tmp_path,
        "unexpected.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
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


def test_generate_response_stream(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response_stream(self, message, history=None):
            yield "Hello"
            yield " "
            yield "from "
            yield "Pulse AI!"

    service = create_test_service(
        monkeypatch,
        tmp_path,
        "stream.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    chunks = list(
        ai_service.generate_response_stream(
            "Hello",
            "stream-conversation",
            "test-user"
        )
    )

    assert chunks == ["Hello", " ", "from ", "Pulse AI!"]

    history = service.get_history(
        "stream-conversation",
        "test-user"
    )

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == "Hello from Pulse AI!"


def test_generate_response_stream_empty_answer(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response_stream(self, message, history=None):
            yield ""
            yield None
            yield 123

    service = create_test_service(
        monkeypatch,
        tmp_path,
        "empty_stream.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    generator = ai_service.generate_response_stream(
        "Hello",
        "empty-stream-conversation",
        "test-user"
    )

    with pytest.raises(ai_service.AIServiceError) as error:
        list(generator)

    assert error.value.status_code == 502
    assert str(error.value) == "AI service returned an empty response."

    history = service.get_history(
        "empty-stream-conversation",
        "test-user"
    )

    assert history == []


def test_generate_response_stream_unexpected_error(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response_stream(self, message, history=None):
            yield "Partial response"
            raise RuntimeError("Streaming failed")

    create_test_service(
        monkeypatch,
        tmp_path,
        "stream_error.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    generator = ai_service.generate_response_stream(
        "Hello",
        "stream-error-conversation",
        "test-user"
    )

    with pytest.raises(ai_service.AIServiceError) as error:
        list(generator)

    assert error.value.status_code == 500

    assert str(error.value) == (
        "An unexpected error occurred in the AI service."
    )


def test_generate_response_stream_configuration_error(monkeypatch, tmp_path):

    class FakeAgent:

        def get_response_stream(self, message, history=None):
            raise ValueError("Configuration error")
            yield ""

    create_test_service(
        monkeypatch,
        tmp_path,
        "stream_config.db"
    )

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    generator = ai_service.generate_response_stream(
        "Hello",
        "stream-config-conversation",
        "test-user"
    )

    with pytest.raises(ai_service.AIServiceError) as error:
        list(generator)

    assert error.value.status_code == 503
    assert str(error.value) == "Gemini service is not configured."


@pytest.mark.parametrize(
    ("code", "expected_status", "expected_message"),
    [
        (
            429,
            429,
            "Gemini API rate limit exceeded."
        ),
        (
            401,
            502,
            "Gemini API authentication failed."
        ),
        (
            403,
            502,
            "Gemini API authentication failed."
        ),
        (
            503,
            503,
            "Gemini service is temporarily unavailable."
        ),
        (
            400,
            502,
            "Gemini API request failed."
        ),
    ]
)
def test_convert_gemini_error(
    code,
    expected_status,
    expected_message
):

    error = SimpleNamespace(code=code)

    result = ai_service._convert_gemini_error(error)

    assert result.status_code == expected_status
    assert str(result) == expected_message


def test_validate_answer_rejects_invalid_values():

    invalid_answers = [
        None,
        "",
        "   ",
        123,
        [],
        {},
    ]

    for answer in invalid_answers:

        with pytest.raises(ai_service.AIServiceError) as error:
            ai_service._validate_answer(answer)

        assert error.value.status_code == 502


def test_validate_answer_trims_whitespace():

    result = ai_service._validate_answer(
        "  Valid response  "
    )

    assert result == "Valid response"
