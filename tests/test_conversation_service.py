from app.services.conversation_service import ConversationService


def test_add_message():

    service = ConversationService()

    service.add_message("conv1", "user", "Hello")

    history = service.get_history("conv1")

    assert len(history) == 1
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"


def test_conversation_history():

    service = ConversationService()

    service.add_message("conv1", "user", "Hello")
    service.add_message("conv1", "assistant", "Hi!")

    history = service.get_history("conv1")

    assert len(history) == 2
    assert history[1]["content"] == "Hi!"


def test_conversations_are_separate():

    service = ConversationService()

    service.add_message("conv1", "user", "Hello")
    service.add_message("conv2", "user", "Goodbye")

    assert len(service.get_history("conv1")) == 1
    assert len(service.get_history("conv2")) == 1