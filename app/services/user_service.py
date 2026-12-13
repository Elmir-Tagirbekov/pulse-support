import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from app.core.security import hash_password


class UserService:

    def __init__(self, db_path: str = "pulse_support.db"):
        self.db_path = str(db_path)
        self._initialize_database()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _initialize_database(self):

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self._get_connection() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_users_email
                ON users(email)
            """)

    def create_user(
        self,
        email: str,
        password: str
    ) -> dict | None:

        normalized_email = email.strip().lower()
        password_hash_value = hash_password(password)
        user_id = str(uuid4())
        created_at = datetime.now(timezone.utc).isoformat()

        try:

            with self._get_connection() as connection:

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
                        normalized_email,
                        password_hash_value,
                        created_at
                    )
                )

        except sqlite3.IntegrityError:
            return None

        return {
            "id": user_id,
            "email": normalized_email,
            "created_at": created_at
        }

    def get_user_by_email(self, email: str) -> dict | None:

        normalized_email = email.strip().lower()

        with self._get_connection() as connection:

            row = connection.execute(
                """
                SELECT id, email, password_hash, created_at
                FROM users
                WHERE email = ?
                """,
                (normalized_email,)
            ).fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "email": row[1],
            "password_hash": row[2],
            "created_at": row[3]
        }

    def get_user_by_id(self, user_id: str) -> dict | None:

        with self._get_connection() as connection:

            row = connection.execute(
                """
                SELECT id, email, created_at
                FROM users
                WHERE id = ?
                """,
                (user_id,)
            ).fetchone()

        if row is None:
            return None

        return {
            "id": row[0],
            "email": row[1],
            "created_at": row[2]
        }


user_service = UserService()