import sqlite3

from pathlib import Path
from datetime import datetime, timezone


class ConversationService:

    def __init__(self, db_path: str = "pulse_support.db"):
        self.db_path = str(db_path)
        self._initialize_database()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def check_database_connection(self) -> bool:

        try:
            with self._get_connection() as connection:

                connection.execute("SELECT 1")

            return True

        except sqlite3.Error:
            return False

    def _initialize_database(self):

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with self._get_connection() as connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    FOREIGN KEY (conversation_id)
                        REFERENCES conversations(id)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_messages_conversation
                ON messages(conversation_id, id)
            """)

            existing_conversations = connection.execute("""
                SELECT conversation_id
                FROM messages
                GROUP BY conversation_id
            """).fetchall()

            now = datetime.now(timezone.utc).isoformat()

            for (conversation_id,) in existing_conversations:

                connection.execute("""
                    INSERT OR IGNORE INTO conversations (
                        id,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?)
                """, (conversation_id, now, now))

    def conversation_exists(self, conversation_id: str) -> bool:

        with self._get_connection() as connection:

            result = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ?
                LIMIT 1
                """,
                (conversation_id,)
            ).fetchone()

        return result is not None

    def get_history(self, conversation_id: str) -> list[dict]:

        with self._get_connection() as connection:

            rows = connection.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id
                """,
                (conversation_id,)
            ).fetchall()

        return [
            {
                "role": row[0],
                "content": row[1]
            }
            for row in rows
        ]

    def get_conversation(self, conversation_id: str) -> dict | None:

        with self._get_connection() as connection:

            conversation = connection.execute(
                """
                SELECT id, created_at, updated_at
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,)
            ).fetchone()

            if conversation is None:
                return None

            messages = connection.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id
                """,
                (conversation_id,)
            ).fetchall()

        return {
            "id": conversation[0],
            "created_at": conversation[1],
            "updated_at": conversation[2],
            "messages": [
                {
                    "role": message[0],
                    "content": message[1]
                }
                for message in messages
            ],
            "total_messages": len(messages)
        }

    def get_conversations(
        self,
        limit: int = 10,
        offset: int = 0
    ) -> list[dict]:

        with self._get_connection() as connection:

            rows = connection.execute(
                """
                SELECT
                    conversations.id,
                    conversations.created_at,
                    conversations.updated_at,
                    COUNT(messages.id) AS total_messages
                FROM conversations
                LEFT JOIN messages
                    ON conversations.id = messages.conversation_id
                GROUP BY conversations.id
                ORDER BY conversations.updated_at DESC, conversations.id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset)
            ).fetchall()

        return [
            {
                "id": row[0],
                "created_at": row[1],
                "updated_at": row[2],
                "total_messages": row[3]
            }
            for row in rows
        ]

    def get_conversations_count(self) -> int:

        with self._get_connection() as connection:

            result = connection.execute(
                "SELECT COUNT(*) FROM conversations"
            ).fetchone()

        return result[0]

    def delete_conversation(self, conversation_id: str) -> bool:

        with self._get_connection() as connection:

            result = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ?
                LIMIT 1
                """,
                (conversation_id,)
            ).fetchone()

            if result is None:
                return False

            connection.execute(
                """
                DELETE FROM messages
                WHERE conversation_id = ?
                """,
                (conversation_id,)
            )

            connection.execute(
                """
                DELETE FROM conversations
                WHERE id = ?
                """,
                (conversation_id,)
            )

        return True

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:

        now = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as connection:

            connection.execute("""
                INSERT OR IGNORE INTO conversations (
                    id,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?)
            """, (conversation_id, now, now))

            connection.execute(
                """
                INSERT INTO messages (
                    conversation_id,
                    role,
                    content
                )
                VALUES (?, ?, ?)
                """,
                (conversation_id, role, content)
            )

            connection.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
            """, (now, conversation_id))


conversation_service = ConversationService()