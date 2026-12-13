import sqlite3

import pytest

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


def test_add_message(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "Hello"
    )

    history = service.get_history("conv1", "user1")

    assert len(history) == 1
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"


def test_conversation_history(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message("conv1", "user1", "user", "Hello")
    service.add_message("conv1", "user1", "assistant", "Hi!")

    history = service.get_history("conv1", "user1")

    assert len(history) == 2
    assert history[0]["content"] == "Hello"
    assert history[1]["content"] == "Hi!"


def test_conversations_are_separate(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message("conv1", "user1", "user", "Hello")
    service.add_message("conv2", "user1", "user", "Goodbye")

    assert len(service.get_history("conv1", "user1")) == 1
    assert len(service.get_history("conv2", "user1")) == 1


def test_conversation_persistence(tmp_path):

    db_path = tmp_path / "test.db"

    service1 = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service1.add_message("conv1", "user1", "user", "Hello")
    service1.add_message("conv1", "user1", "assistant", "Hi!")

    service2 = ConversationService(str(db_path))

    history = service2.get_history("conv1", "user1")

    assert len(history) == 2
    assert history[0]["content"] == "Hello"
    assert history[1]["content"] == "Hi!"


def test_conversation_exists(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message("conv1", "user1", "user", "Hello")

    assert service.conversation_exists("conv1", "user1") is True
    assert service.conversation_exists("unknown", "user1") is False


def test_user_cannot_access_another_users_conversation(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")
    create_test_user(db_path, "user2")

    service.add_message("conv1", "user1", "user", "Private message")

    assert service.conversation_exists("conv1", "user1") is True
    assert service.conversation_exists("conv1", "user2") is False

    assert service.get_history("conv1", "user2") == []


def test_user_cannot_add_message_to_another_users_conversation(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")
    create_test_user(db_path, "user2")

    service.add_message("conv1", "user1", "user", "Hello")

    with pytest.raises(PermissionError):
        service.add_message(
            "conv1",
            "user2",
            "user",
            "Unauthorized message"
        )

    history = service.get_history("conv1", "user1")

    assert len(history) == 1
    assert history[0]["content"] == "Hello"


def test_user_cannot_delete_another_users_conversation(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")
    create_test_user(db_path, "user2")

    service.add_message("conv1", "user1", "user", "Hello")

    deleted = service.delete_conversation("conv1", "user2")

    assert deleted is False
    assert service.conversation_exists("conv1", "user1") is True


def test_conversations_are_isolated_between_users(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")
    create_test_user(db_path, "user2")

    service.add_message("conv1", "user1", "user", "First user")
    service.add_message("conv2", "user2", "user", "Second user")

    user1_conversations = service.get_conversations("user1")
    user2_conversations = service.get_conversations("user2")

    assert len(user1_conversations) == 1
    assert len(user2_conversations) == 1

    assert user1_conversations[0]["id"] == "conv1"
    assert user2_conversations[0]["id"] == "conv2"

    assert service.get_conversations_count("user1") == 1
    assert service.get_conversations_count("user2") == 1