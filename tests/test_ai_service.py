from app.services import ai_service
from app.services.conversation_service import ConversationService


def test_generate_response(monkeypatch):

    class FakeAgent:

        received_history = []

        def get_response(self, message, history=None):
            self.received_history.append(list(history or []))
            return f"Test response: {message}"

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    monkeypatch.setattr(
        ai_service,
        "conversation_service",
        ConversationService()
    )

    message = "I need help with my order"
    conversation_id = "test-conversation"

    response = ai_service.generate_response(
        message,
        conversation_id
    )

    assert isinstance(response, str)
    assert message in response
    assert len(response) > 0

    second_message = "Where is my order?"

    second_response = ai_service.generate_response(
        second_message,
        conversation_id
    )

    assert second_message in second_response

    history = ai_service.conversation_service.get_history(
        conversation_id
    )

    assert len(history) == 4
    assert history[0]["content"] == message
    assert history[1]["content"] == response
    assert history[2]["content"] == second_message
    assert history[3]["content"] == second_response