import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path


class EmailAutomationService:

    def __init__(self, db_path: str = "pulse_support.db"):
        self.db_path = db_path
        self._initialize_database()

    def _get_connection(self):
        connection = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def _initialize_database(self):

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        connection = self._get_connection()

        try:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS email_automation_rules (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    email_address TEXT NOT NULL COLLATE NOCASE,
                    mode TEXT NOT NULL
                        CHECK(mode IN ('manual', 'approval', 'automatic')),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,

                    FOREIGN KEY(user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE,

                    UNIQUE(user_id, email_address)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_email_automation_user
                ON email_automation_rules(user_id)
            """)

            connection.commit()

        finally:
            connection.close()

    @staticmethod
    def _normalize_email(email_address: str) -> str:
        return email_address.strip().lower()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def get_rules(self, user_id: str):

        connection = self._get_connection()

        try:
            rows = connection.execute("""
                SELECT *
                FROM email_automation_rules
                WHERE user_id = ?
                ORDER BY email_address
            """, (user_id,)).fetchall()

            return [dict(row) for row in rows]

        finally:
            connection.close()

    def get_mode(
        self,
        user_id: str,
        email_address: str
    ) -> str:

        connection = self._get_connection()

        try:
            row = connection.execute("""
                SELECT mode
                FROM email_automation_rules
                WHERE user_id = ?
                AND email_address = ?
            """, (
                user_id,
                self._normalize_email(email_address)
            )).fetchone()

            if row is None:
                return "manual"

            return row["mode"]

        finally:
            connection.close()

    def save_rule(
        self,
        user_id: str,
        email_address: str,
        mode: str
    ):

        connection = self._get_connection()

        try:
            now = self._now()
            normalized_email = self._normalize_email(email_address)

            existing = connection.execute("""
                SELECT id, created_at
                FROM email_automation_rules
                WHERE user_id = ?
                AND email_address = ?
            """, (
                user_id,
                normalized_email
            )).fetchone()

            if existing:
                rule_id = existing["id"]
                created_at = existing["created_at"]

                connection.execute("""
                    UPDATE email_automation_rules
                    SET mode = ?, updated_at = ?
                    WHERE user_id = ?
                    AND email_address = ?
                """, (
                    mode,
                    now,
                    user_id,
                    normalized_email
                ))

            else:
                rule_id = str(uuid.uuid4())
                created_at = now

                connection.execute("""
                    INSERT INTO email_automation_rules (
                        id,
                        user_id,
                        email_address,
                        mode,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    rule_id,
                    user_id,
                    normalized_email,
                    mode,
                    created_at,
                    now
                ))

            connection.commit()

            row = connection.execute("""
                SELECT *
                FROM email_automation_rules
                WHERE id = ?
                AND user_id = ?
            """, (rule_id, user_id)).fetchone()

            return dict(row)

        finally:
            connection.close()

    def delete_rule(
        self,
        user_id: str,
        email_address: str
    ) -> bool:

        connection = self._get_connection()

        try:
            cursor = connection.execute("""
                DELETE FROM email_automation_rules
                WHERE user_id = ?
                AND email_address = ?
            """, (
                user_id,
                self._normalize_email(email_address)
            ))

            connection.commit()

            return cursor.rowcount > 0

        finally:
            connection.close()


email_automation_service = EmailAutomationService()