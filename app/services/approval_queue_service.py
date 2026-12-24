import json
import sqlite3
import uuid

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


class ApprovalQueueError(Exception):
    """Raised when an approval queue operation fails."""


class ApprovalQueueService:

    VALID_STATUSES = {
        "pending",
        "approved",
        "rejected",
        "sending",
        "sent",
        "failed"
    }

    def __init__(self, db_path: str = "pulse_support.db"):
        self.db_path = str(db_path)
        self._initialize_database()

    @contextmanager
    def _get_connection(self):

        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        try:
            yield connection
            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _initialize_database(self):

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self._get_connection() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS approval_queue (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    gmail_message_id TEXT NOT NULL,
                    gmail_thread_id TEXT,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    draft_body TEXT NOT NULL,

                    status TEXT NOT NULL DEFAULT 'pending'
                        CHECK(status IN (
                            'pending',
                            'approved',
                            'rejected',
                            'sending',
                            'sent',
                            'failed'
                        )),

                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,

                    FOREIGN KEY(user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    UNIQUE(user_id, gmail_message_id)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_approval_queue_user_status
                ON approval_queue(user_id, status, created_at)
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS approval_queue_history (
                    id TEXT PRIMARY KEY,
                    queue_item_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    created_at TEXT NOT NULL,

                    FOREIGN KEY(queue_item_id)
                        REFERENCES approval_queue(id)
                        ON DELETE CASCADE,

                    FOREIGN KEY(user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_approval_history_item
                ON approval_queue_history(
                    queue_item_id,
                    created_at
                )
            """)

    @staticmethod
    def _normalize_email(email: str) -> str:

        return email.strip().lower()

    def _record_history(
        self,
        connection,
        queue_item_id: str,
        user_id: str,
        action: str,
        details: dict | None = None
    ):

        action_messages = {
            "created": "Email added to approval queue.",
            "draft_updated": "Suggested reply was updated.",
            "approved": "Reply approved.",
            "rejected": "Reply rejected.",
            "sending_started": "Email sending started through Gmail.",
            "sent": "Email successfully sent through Gmail.",
            "sending_failed": "Email sending failed."
        }

        history_details = dict(details or {})
        history_details.setdefault(
            "message",
            action_messages.get(action, "Queue activity recorded.")
        )

        connection.execute("""
            INSERT INTO approval_queue_history (
                id,
                queue_item_id,
                user_id,
                action,
                details,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            str(uuid.uuid4()),
            queue_item_id,
            user_id,
            action,
            json.dumps(history_details),
            self._now()
        ))

    def create_draft(
        self,
        user_id: str,
        gmail_message_id: str,
        recipient: str,
        subject: str,
        draft_body: str,
        gmail_thread_id: str | None = None
    ) -> dict:

        if not all([
            user_id,
            gmail_message_id,
            recipient,
            subject,
            draft_body
        ]):
            raise ApprovalQueueError(
                "Required approval queue fields are missing."
            )

        now = self._now()

        with self._get_connection() as connection:

            connection.execute("BEGIN IMMEDIATE")

            existing = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE user_id = ?
                  AND gmail_message_id = ?
            """, (
                user_id,
                gmail_message_id
            )).fetchone()

            if existing:
                return dict(existing)

            item_id = str(uuid.uuid4())

            connection.execute("""
                INSERT INTO approval_queue (
                    id,
                    user_id,
                    gmail_message_id,
                    gmail_thread_id,
                    recipient,
                    subject,
                    draft_body,
                    status,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            """, (
                item_id,
                user_id,
                gmail_message_id,
                gmail_thread_id,
                self._normalize_email(recipient),
                subject,
                draft_body,
                now,
                now
            ))

            self._record_history(
                connection,
                item_id,
                user_id,
                "created"
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def get_item(
        self,
        item_id: str,
        user_id: str
    ) -> dict | None:

        with self._get_connection() as connection:

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

        return dict(row) if row else None

    def get_items(
        self,
        user_id: str,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0
    ) -> list[dict]:

        if status and status not in self.VALID_STATUSES:
            raise ApprovalQueueError(
                "Invalid approval queue status."
            )

        query = """
            SELECT *
            FROM approval_queue
            WHERE user_id = ?
        """

        parameters = [user_id]

        if status:
            query += " AND status = ?"
            parameters.append(status)

        query += """
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
        """

        parameters.extend([limit, offset])

        with self._get_connection() as connection:

            rows = connection.execute(
                query,
                parameters
            ).fetchall()

        return [dict(row) for row in rows]

    def get_items_count(
        self,
        user_id: str,
        status: str | None = None
    ) -> int:

        query = """
            SELECT COUNT(*)
            FROM approval_queue
            WHERE user_id = ?
        """

        parameters = [user_id]

        if status:
            if status not in self.VALID_STATUSES:
                raise ApprovalQueueError(
                    "Invalid approval queue status."
                )

            query += " AND status = ?"
            parameters.append(status)

        with self._get_connection() as connection:

            result = connection.execute(
                query,
                parameters
            ).fetchone()

        return result[0]

    def update_draft(
        self,
        item_id: str,
        user_id: str,
        draft_body: str
    ) -> dict | None:

        if not isinstance(draft_body, str) or not draft_body.strip():
            raise ApprovalQueueError(
                "Draft body cannot be empty."
            )

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET draft_body = ?,
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'pending'
            """, (
                draft_body,
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "draft_updated"
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def approve_item(
        self,
        item_id: str,
        user_id: str
    ) -> dict | None:

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET status = 'approved',
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'pending'
            """, (
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "approved"
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def reject_item(
        self,
        item_id: str,
        user_id: str
    ) -> dict | None:

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET status = 'rejected',
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'pending'
            """, (
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "rejected"
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def mark_sending(
        self,
        item_id: str,
        user_id: str
    ) -> dict | None:

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET status = 'sending',
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'approved'
            """, (
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "sending_started"
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def mark_sent(
        self,
        item_id: str,
        user_id: str,
        gmail_sent_message_id: str | None = None
    ) -> dict | None:

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET status = 'sent',
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'sending'
            """, (
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "sent",
                {
                    "gmail_sent_message_id": gmail_sent_message_id
                }
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def mark_failed(
        self,
        item_id: str,
        user_id: str,
        error_message: str
    ) -> dict | None:

        now = self._now()

        with self._get_connection() as connection:

            result = connection.execute("""
                UPDATE approval_queue
                SET status = 'failed',
                    updated_at = ?
                WHERE id = ?
                  AND user_id = ?
                  AND status = 'sending'
            """, (
                now,
                item_id,
                user_id
            ))

            if result.rowcount == 0:
                return None

            self._record_history(
                connection,
                item_id,
                user_id,
                "sending_failed",
                {
                    "error": error_message[:500]
                }
            )

            row = connection.execute("""
                SELECT *
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            return dict(row)

    def get_history(
        self,
        item_id: str,
        user_id: str
    ) -> list[dict]:

        with self._get_connection() as connection:

            item = connection.execute("""
                SELECT 1
                FROM approval_queue
                WHERE id = ?
                  AND user_id = ?
            """, (
                item_id,
                user_id
            )).fetchone()

            if item is None:
                return []

            rows = connection.execute("""
                SELECT *
                FROM approval_queue_history
                WHERE queue_item_id = ?
                  AND user_id = ?
                ORDER BY created_at ASC
            """, (
                item_id,
                user_id
            )).fetchall()

        history = []

        for row in rows:

            item = dict(row)

            try:
                item["details"] = json.loads(
                    item["details"] or "{}"
                )
            except (ValueError, TypeError):
                item["details"] = {}

            history.append(item)

        return history


approval_queue_service = ApprovalQueueService()