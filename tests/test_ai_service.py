from app.services import ai_service


def test_generate_response(monkeypatch):

    class FakeAgent:

        def get_response(self, message):
            return f"Test response: {message}"

    monkeypatch.setattr(
        ai_service,
        "SupportAgent",
        FakeAgent
    )

    message = "I need help with my order"

    response = ai_service.generate_response(message)

    assert isinstance(response, str)
    assert message in response
    assert len(response) > 0