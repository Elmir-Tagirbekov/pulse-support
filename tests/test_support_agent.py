from app.agents import support_agent


def test_system_instruction_is_passed_to_gemini(monkeypatch):

    captured = {}

    class FakeResponse:
        text = "Hello! How can I help you?"

    class FakeModels:

        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(
        support_agent.settings,
        "GEMINI_API_KEY",
        "test-api-key"
    )

    monkeypatch.setattr(
        support_agent.genai,
        "Client",
        lambda **kwargs: FakeClient()
    )

    agent = support_agent.SupportAgent()

    response = agent.get_response("Hello!")

    assert response == "Hello! How can I help you?"

    assert captured["config"]["system_instruction"] == (
        agent.SYSTEM_INSTRUCTION
    )

    assert "SECURITY RULES" in agent.SYSTEM_INSTRUCTION


def test_conversation_history_is_passed_correctly(monkeypatch):

    captured = {}

    class FakeResponse:
        text = "Test response"

    class FakeModels:

        def generate_content(self, **kwargs):
            captured.update(kwargs)
            return FakeResponse()

    class FakeClient:
        models = FakeModels()

    monkeypatch.setattr(
        support_agent.settings,
        "GEMINI_API_KEY",
        "test-api-key"
    )

    monkeypatch.setattr(
        support_agent.genai,
        "Client",
        lambda **kwargs: FakeClient()
    )

    agent = support_agent.SupportAgent()

    history = [
        {
            "role": "user",
            "content": "Hello"
        },
        {
            "role": "assistant",
            "content": "Hi! How can I help?"
        }
    ]

    agent.get_response(
        message="I need help",
        history=history
    )

    contents = captured["contents"]

    assert len(contents) == 3

    assert contents[0]["role"] == "user"
    assert contents[0]["parts"][0]["text"] == "Hello"

    assert contents[1]["role"] == "model"
    assert contents[1]["parts"][0]["text"] == "Hi! How can I help?"

    assert contents[2]["role"] == "user"
    assert contents[2]["parts"][0]["text"] == "I need help"