from app.services.conversation_service import ConversationService


def test_add_message(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    service.add_message("conv1", "user", "Hello")

    history = service.get_history("conv1")

    assert len(history) == 1
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"


def test_conversation_history(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    service.add_message("conv1", "user", "Hello")
    service.add_message("conv1", "assistant", "Hi!")

    history = service.get_history("conv1")

    assert len(history) == 2
    assert history[0]["content"] == "Hello"
    assert history[1]["content"] == "Hi!"


def test_conversations_are_separate(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    service.add_message("conv1", "user", "Hello")
    service.add_message("conv2", "user", "Goodbye")

    assert len(service.get_history("conv1")) == 1
    assert len(service.get_history("conv2")) == 1


def test_conversation_persistence(tmp_path):

    db_path = tmp_path / "test.db"

    service1 = ConversationService(str(db_path))

    service1.add_message("conv1", "user", "Hello")
    service1.add_message("conv1", "assistant", "Hi!")

    service2 = ConversationService(str(db_path))

    history = service2.get_history("conv1")

    assert len(history) == 2
    assert history[0]["content"] == "Hello"
    assert history[1]["content"] == "Hi!"


def test_conversation_exists(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    service.add_message("conv1", "user", "Hello")

    assert service.conversation_exists("conv1") is True
    assert service.conversation_exists("unknown") is False