import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


class GmailService:

    def __init__(self, db_path: str = "pulse_support.db"):

        self.db_path = str(db_path)

        self._initialize_database()

    def _get_connection(self):

        connection = sqlite3.connect(self.db_path)
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def _get_cipher(self) -> Fernet:

        key = settings.GOOGLE_TOKEN_ENCRYPTION_KEY

        if not key:
            raise RuntimeError(
                "GOOGLE_TOKEN_ENCRYPTION_KEY is not configured."
            )

        try:
            return Fernet(key.encode())

        except (ValueError, TypeError) as error:
            raise RuntimeError(
                "Invalid Gmail token encryption key."
            ) from error

    def _initialize_database(self):

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self._get_connection() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS gmail_connections (
                    user_id TEXT PRIMARY KEY,
                    google_email TEXT NOT NULL,
                    encrypted_credentials TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (user_id)
                        REFERENCES users(id)
                        ON DELETE CASCADE
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_gmail_connections_email
                ON gmail_connections(google_email)
            """)

    def save_connection(
        self,
        user_id: str,
        google_email: str,
        credentials: dict
    ) -> None:

        if not user_id:
            raise ValueError("User ID cannot be empty.")

        if not google_email:
            raise ValueError("Google email cannot be empty.")

        if not isinstance(credentials, dict) or not credentials:
            raise ValueError("Credentials must be a non-empty dictionary.")

        credentials_json = json.dumps(
            credentials,
            separators=(",", ":")
        )

        encrypted_credentials = self._get_cipher().encrypt(
            credentials_json.encode()
        ).decode()

        now = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as connection:

            connection.execute("""
                INSERT INTO gmail_connections (
                    user_id,
                    google_email,
                    encrypted_credentials,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?)

                ON CONFLICT(user_id)
                DO UPDATE SET
                    google_email = excluded.google_email,
                    encrypted_credentials =
                        excluded.encrypted_credentials,
                    updated_at = excluded.updated_at
            """, (
                user_id,
                google_email.strip().lower(),
                encrypted_credentials,
                now,
                now
            ))

    def get_connection(self, user_id: str) -> dict | None:

        if not user_id:
            return None

        with self._get_connection() as connection:

            row = connection.execute("""
                SELECT
                    google_email,
                    encrypted_credentials,
                    created_at,
                    updated_at
                FROM gmail_connections
                WHERE user_id = ?
            """, (user_id,)).fetchone()

        if row is None:
            return None

        try:

            decrypted_credentials = self._get_cipher().decrypt(
                row[1].encode()
            )

            credentials = json.loads(
                decrypted_credentials.decode()
            )

        except (InvalidToken, ValueError, UnicodeDecodeError) as error:

            raise RuntimeError(
                "Could not decrypt stored Gmail credentials."
            ) from error

        return {
            "google_email": row[0],
            "credentials": credentials,
            "created_at": row[2],
            "updated_at": row[3]
        }

    def is_connected(self, user_id: str) -> bool:

        if not user_id:
            return False

        with self._get_connection() as connection:

            result = connection.execute("""
                SELECT 1
                FROM gmail_connections
                WHERE user_id = ?
                LIMIT 1
            """, (user_id,)).fetchone()

        return result is not None

    def delete_connection(self, user_id: str) -> bool:

        if not user_id:
            return False

        with self._get_connection() as connection:

            result = connection.execute("""
                DELETE FROM gmail_connections
                WHERE user_id = ?
            """, (user_id,))

            return result.rowcount > 0


gmail_service = GmailService()