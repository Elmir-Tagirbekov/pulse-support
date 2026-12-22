import sqlite3

import pytest

from app.services.conversation_service import ConversationService
from app.services.approval_queue_service import (
    ApprovalQueueService,
    ApprovalQueueError,
)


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
                "2026-01-01T00:00:00+00:00",
            ),
        )


@pytest.fixture
def queue(tmp_path):
    db_path = tmp_path / "approval_test.db"

    # Initialize users table.
    ConversationService(str(db_path))

    create_test_user(db_path, "user1")
    create_test_user(db_path, "user2")

    return ApprovalQueueService(str(db_path))


def create_draft(queue, user_id="user1", message_id="message1"):
    return queue.create_draft(
        user_id=user_id,
        gmail_message_id=message_id,
        gmail_thread_id="thread1",
        recipient="Customer@Example.com",
        subject="Order question",
        draft_body="Thank you for contacting support.",
    )


def test_create_draft(queue):
    item = create_draft(queue)

    assert item["status"] == "pending"
    assert item["user_id"] == "user1"
    assert item["gmail_message_id"] == "message1"
    assert item["recipient"] == "customer@example.com"


def test_create_draft_records_history(queue):
    item = create_draft(queue)

    history = queue.get_history(item["id"], "user1")

    assert len(history) == 1
    assert history[0]["action"] == "created"


def test_duplicate_draft_is_not_created(queue):
    first = create_draft(queue)
    second = create_draft(queue)

    assert first["id"] == second["id"]
    assert queue.get_items_count("user1") == 1


def test_users_can_have_same_gmail_message_id(queue):
    first = create_draft(queue, "user1", "same-message")
    second = create_draft(queue, "user2", "same-message")

    assert first["id"] != second["id"]

    assert queue.get_items_count("user1") == 1
    assert queue.get_items_count("user2") == 1


def test_get_item_isolated_between_users(queue):
    item = create_draft(queue)

    assert queue.get_item(item["id"], "user1") is not None
    assert queue.get_item(item["id"], "user2") is None


def test_get_items_isolated_between_users(queue):
    create_draft(queue, "user1", "message1")
    create_draft(queue, "user2", "message2")

    user1_items = queue.get_items("user1")
    user2_items = queue.get_items("user2")

    assert len(user1_items) == 1
    assert len(user2_items) == 1

    assert user1_items[0]["user_id"] == "user1"
    assert user2_items[0]["user_id"] == "user2"


def test_update_pending_draft(queue):
    item = create_draft(queue)

    updated = queue.update_draft(
        item["id"],
        "user1",
        "Updated reply.",
    )

    assert updated is not None
    assert updated["draft_body"] == "Updated reply."
    assert updated["status"] == "pending"


def test_update_draft_records_history(queue):
    item = create_draft(queue)

    queue.update_draft(
        item["id"],
        "user1",
        "Updated reply.",
    )

    history = queue.get_history(item["id"], "user1")
    actions = [entry["action"] for entry in history]

    assert "created" in actions
    assert "draft_updated" in actions


def test_empty_draft_cannot_be_saved(queue):
    item = create_draft(queue)

    with pytest.raises(ApprovalQueueError):
        queue.update_draft(
            item["id"],
            "user1",
            "   ",
        )


def test_user_cannot_update_another_users_draft(queue):
    item = create_draft(queue)

    result = queue.update_draft(
        item["id"],
        "user2",
        "Unauthorized update.",
    )

    assert result is None

    original = queue.get_item(item["id"], "user1")
    assert original["draft_body"] == "Thank you for contacting support."


def test_approve_pending_item(queue):
    item = create_draft(queue)

    approved = queue.approve_item(item["id"], "user1")

    assert approved is not None
    assert approved["status"] == "approved"


def test_reject_pending_item(queue):
    item = create_draft(queue)

    rejected = queue.reject_item(item["id"], "user1")

    assert rejected is not None
    assert rejected["status"] == "rejected"


def test_rejected_item_cannot_be_approved(queue):
    item = create_draft(queue)

    queue.reject_item(item["id"], "user1")

    result = queue.approve_item(item["id"], "user1")

    assert result is None


def test_approved_item_cannot_be_rejected(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")

    result = queue.reject_item(item["id"], "user1")

    assert result is None


def test_approved_item_can_enter_sending_state(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")

    sending = queue.mark_sending(item["id"], "user1")

    assert sending is not None
    assert sending["status"] == "sending"


def test_pending_item_cannot_enter_sending_state(queue):
    item = create_draft(queue)

    result = queue.mark_sending(item["id"], "user1")

    assert result is None


def test_item_cannot_enter_sending_state_twice(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")

    first = queue.mark_sending(item["id"], "user1")
    second = queue.mark_sending(item["id"], "user1")

    assert first is not None
    assert second is None


def test_sending_item_can_be_marked_sent(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")
    queue.mark_sending(item["id"], "user1")

    sent = queue.mark_sent(
        item["id"],
        "user1",
        "gmail-message-123",
    )

    assert sent is not None
    assert sent["status"] == "sent"


def test_sent_item_records_gmail_message_id(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")
    queue.mark_sending(item["id"], "user1")

    queue.mark_sent(
        item["id"],
        "user1",
        "gmail-message-123",
    )

    history = queue.get_history(item["id"], "user1")
    sent_event = next(
        entry for entry in history
        if entry["action"] == "sent"
    )

    assert sent_event["details"]["gmail_sent_message_id"] == (
        "gmail-message-123"
    )


def test_sending_item_can_be_marked_failed(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")
    queue.mark_sending(item["id"], "user1")

    failed = queue.mark_failed(
        item["id"],
        "user1",
        "Gmail API error",
    )

    assert failed is not None
    assert failed["status"] == "failed"


def test_failed_item_records_error(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")
    queue.mark_sending(item["id"], "user1")
    queue.mark_failed(item["id"], "user1", "Gmail API error")

    history = queue.get_history(item["id"], "user1")

    failed_event = next(
        entry for entry in history
        if entry["action"] == "sending_failed"
    )

    assert failed_event["details"]["error"] == "Gmail API error"


def test_sent_item_cannot_be_sent_again(queue):
    item = create_draft(queue)

    queue.approve_item(item["id"], "user1")
    queue.mark_sending(item["id"], "user1")
    queue.mark_sent(item["id"], "user1")

    result = queue.mark_sending(item["id"], "user1")

    assert result is None


def test_history_is_not_visible_to_another_user(queue):
    item = create_draft(queue)

    assert len(queue.get_history(item["id"], "user1")) == 1
    assert queue.get_history(item["id"], "user2") == []


def test_get_items_by_status(queue):
    first = create_draft(queue, "user1", "message1")
    second = create_draft(queue, "user1", "message2")

    queue.approve_item(first["id"], "user1")

    pending = queue.get_items("user1", status="pending")
    approved = queue.get_items("user1", status="approved")

    assert len(pending) == 1
    assert len(approved) == 1

    assert pending[0]["id"] == second["id"]
    assert approved[0]["id"] == first["id"]


def test_invalid_status_is_rejected(queue):
    with pytest.raises(ApprovalQueueError):
        queue.get_items("user1", status="unknown")


def test_pagination(queue):
    create_draft(queue, "user1", "message1")
    create_draft(queue, "user1", "message2")
    create_draft(queue, "user1", "message3")

    items = queue.get_items(
        user_id="user1",
        limit=2,
        offset=1,
    )

    assert len(items) == 2
    assert queue.get_items_count("user1") == 3