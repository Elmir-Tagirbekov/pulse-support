import sqlite3

from pathlib import Path


class ConversationService:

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
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_messages_conversation
                ON messages(conversation_id, id)
            """)

    def conversation_exists(self, conversation_id: str) -> bool:

        with self._get_connection() as connection:

            result = connection.execute(
                """
                SELECT 1
                FROM messages
                WHERE conversation_id = ?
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

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str
    ) -> None:

        with self._get_connection() as connection:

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


conversation_service = ConversationService()