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


# Conversation title tests


def test_title_is_generated_from_first_user_message(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "How can I track my order?"
    )

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "How can I track my order?"


def test_assistant_message_does_not_set_conversation_title(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "assistant",
        "Hello! How can I help?"
    )

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "Conversation conv1"

    service.add_message(
        "conv1",
        "user1",
        "user",
        "I need help with my order."
    )

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "I need help with my order."


def test_subsequent_user_messages_do_not_change_title(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "First message"
    )

    service.add_message(
        "conv1",
        "user1",
        "assistant",
        "First answer"
    )

    service.add_message(
        "conv1",
        "user1",
        "user",
        "Second message"
    )

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "First message"


def test_conversation_title_normalizes_whitespace(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "  How   can\n\nI\ttrack   my order?  "
    )

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "How can I track my order?"


def test_conversation_title_is_limited_to_60_characters(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    message = "A" * 100

    service.add_message(
        "conv1",
        "user1",
        "user",
        message
    )

    conversation = service.get_conversation("conv1", "user1")

    assert len(conversation["title"]) == 60
    assert conversation["title"].endswith("...")


def test_conversations_can_be_searched_by_title(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "How can I track my package?"
    )

    service.add_message(
        "conv2",
        "user1",
        "user",
        "I need help with billing."
    )

    results = service.get_conversations(
        user_id="user1",
        search="track my package"
    )

    assert len(results) == 1
    assert results[0]["id"] == "conv1"
    assert results[0]["title"] == "How can I track my package?"

    assert service.get_conversations_count(
        "user1",
        "track my package"
    ) == 1


def test_editing_first_message_updates_conversation_title(tmp_path):

    db_path = tmp_path / "test.db"
    service = ConversationService(str(db_path))

    create_test_user(db_path, "user1")

    service.add_message(
        "conv1",
        "user1",
        "user",
        "Original message"
    )

    service.add_message(
        "conv1",
        "user1",
        "assistant",
        "Original answer"
    )

    with sqlite3.connect(db_path) as connection:
        message_id = connection.execute(
            """
            SELECT id
            FROM messages
            WHERE conversation_id = ?
              AND role = 'user'
            ORDER BY id
            LIMIT 1
            """,
            ("conv1",)
        ).fetchone()[0]

    result = service.replace_user_message(
        conversation_id="conv1",
        user_id="user1",
        message_id=message_id,
        new_content="Updated message",
        assistant_answer="Updated answer"
    )

    assert result is True

    conversation = service.get_conversation("conv1", "user1")

    assert conversation["title"] == "Updated message"


def test_old_database_migration_generates_conversation_titles(tmp_path):

    db_path = tmp_path / "old_database.db"

    with sqlite3.connect(db_path) as connection:

        connection.execute("""
            CREATE TABLE users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE conversations (
                id TEXT PRIMARY KEY,
                user_id TEXT REFERENCES users(id),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
            )
        """)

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
                "user1",
                "user1@example.com",
                "test-hash",
                "2026-01-01T00:00:00+00:00"
            )
        )

        connection.execute(
            """
            INSERT INTO conversations (
                id,
                user_id,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "oldconv1",
                "user1",
                "2026-01-01T00:00:00+00:00",
                "2026-01-01T00:00:00+00:00"
            )
        )

        connection.execute(
            """
            INSERT INTO messages (
                conversation_id,
                role,
                content
            )
            VALUES (?, ?, ?)
            """,
            (
                "oldconv1",
                "user",
                "Where is my package?"
            )
        )

        connection.execute(
            """
            INSERT INTO conversations (
                id,
                user_id,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                "oldconv2",
                "user1",
                "2026-01-02T00:00:00+00:00",
                "2026-01-02T00:00:00+00:00"
            )
        )

    service = ConversationService(str(db_path))

    first = service.get_conversation("oldconv1", "user1")
    second = service.get_conversation("oldconv2", "user1")

    assert first["title"] == "Where is my package?"
    assert second["title"] == "Conversation oldconv2"

    with sqlite3.connect(db_path) as connection:
        columns = {
            column[1]
            for column in connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()
        }

    assert "title" in columns