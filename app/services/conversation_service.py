import sqlite3

from pathlib import Path
from datetime import datetime, timedelta, timezone


class ConversationService:

    TITLE_MAX_LENGTH = 60

    def __init__(self, db_path: str = "pulse_support.db"):
        self.db_path = str(db_path)
        self._initialize_database()

    def _get_connection(self):

        connection = sqlite3.connect(self.db_path)
        connection.execute("PRAGMA foreign_keys = ON")

        return connection

    def check_database_connection(self) -> bool:

        try:
            with self._get_connection() as connection:
                connection.execute("SELECT 1")

            return True

        except sqlite3.Error:
            return False

    @classmethod
    def _build_title(cls, content: str) -> str:

        title = " ".join(content.split())

        if len(title) > cls.TITLE_MAX_LENGTH:
            title = (
                title[:cls.TITLE_MAX_LENGTH - 3].rstrip()
                + "..."
            )

        return title

    @staticmethod
    def _build_fallback_title(conversation_id: str) -> str:

        return f"Conversation {conversation_id[:8]}"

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
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    user_id TEXT REFERENCES users(id),
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

            columns = connection.execute(
                "PRAGMA table_info(conversations)"
            ).fetchall()

            column_names = {
                column[1] for column in columns
            }

            if "user_id" not in column_names:

                connection.execute("""
                    ALTER TABLE conversations
                    ADD COLUMN user_id TEXT REFERENCES users(id)
                """)

            if "title" not in column_names:

                connection.execute("""
                    ALTER TABLE conversations
                    ADD COLUMN title TEXT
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

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_conversations_user
                ON conversations(user_id, updated_at)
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

            conversations_without_titles = connection.execute("""
                SELECT id
                FROM conversations
                WHERE title IS NULL OR TRIM(title) = ''
            """).fetchall()

            for (conversation_id,) in conversations_without_titles:

                first_user_message = connection.execute("""
                    SELECT content
                    FROM messages
                    WHERE conversation_id = ?
                      AND role = 'user'
                    ORDER BY id
                    LIMIT 1
                """, (conversation_id,)).fetchone()

                if first_user_message is not None:

                    title = self._build_title(
                        first_user_message[0]
                    )

                else:

                    title = self._build_fallback_title(
                        conversation_id
                    )

                connection.execute("""
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ?
                """, (title, conversation_id))

    def _build_search_pattern(self, search: str | None) -> str | None:

        if not search:
            return None

        search = search.strip()

        if not search:
            return None

        escaped_search = (
            search
            .replace("!", "!!")
            .replace("%", "!%")
            .replace("_", "!_")
        )

        return f"%{escaped_search}%"

    def conversation_exists(
        self,
        conversation_id: str,
        user_id: str
    ) -> bool:

        with self._get_connection() as connection:

            result = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ? AND user_id = ?
                LIMIT 1
                """,
                (conversation_id, user_id)
            ).fetchone()

        return result is not None

    def get_history(
        self,
        conversation_id: str,
        user_id: str
    ) -> list[dict]:

        with self._get_connection() as connection:

            rows = connection.execute(
                """
                SELECT messages.role, messages.content
                FROM messages
                INNER JOIN conversations
                    ON conversations.id = messages.conversation_id
                WHERE conversations.id = ?
                  AND conversations.user_id = ?
                ORDER BY messages.id
                """,
                (conversation_id, user_id)
            ).fetchall()

        return [
            {
                "role": row[0],
                "content": row[1]
            }
            for row in rows
        ]

    def get_history_before_message(
        self,
        conversation_id: str,
        user_id: str,
        message_id: int
    ) -> list[dict] | None:

        with self._get_connection() as connection:

            target = connection.execute(
                """
                SELECT messages.role
                FROM messages
                INNER JOIN conversations
                    ON conversations.id = messages.conversation_id
                WHERE messages.id = ?
                  AND messages.conversation_id = ?
                  AND conversations.user_id = ?
                """,
                (message_id, conversation_id, user_id)
            ).fetchone()

            if target is None or target[0] != "user":
                return None

            rows = connection.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = ?
                  AND id < ?
                ORDER BY id
                """,
                (conversation_id, message_id)
            ).fetchall()

        return [
            {
                "role": row[0],
                "content": row[1]
            }
            for row in rows
        ]

    def replace_user_message(
        self,
        conversation_id: str,
        user_id: str,
        message_id: int,
        new_content: str,
        assistant_answer: str
    ) -> bool:

        now = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as connection:

            target = connection.execute(
                """
                SELECT messages.role
                FROM messages
                INNER JOIN conversations
                    ON conversations.id = messages.conversation_id
                WHERE messages.id = ?
                  AND messages.conversation_id = ?
                  AND conversations.user_id = ?
                """,
                (message_id, conversation_id, user_id)
            ).fetchone()

            if target is None or target[0] != "user":
                return False

            first_user_message = connection.execute(
                """
                SELECT MIN(id)
                FROM messages
                WHERE conversation_id = ?
                  AND role = 'user'
                """,
                (conversation_id,)
            ).fetchone()[0]

            connection.execute(
                """
                UPDATE messages
                SET content = ?
                WHERE id = ?
                  AND conversation_id = ?
                """,
                (new_content, message_id, conversation_id)
            )

            connection.execute(
                """
                DELETE FROM messages
                WHERE conversation_id = ?
                  AND id > ?
                """,
                (conversation_id, message_id)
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
                (conversation_id, "assistant", assistant_answer)
            )

            if message_id == first_user_message:

                title = self._build_title(new_content)

                connection.execute(
                    """
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (title, conversation_id, user_id)
                )

            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (now, conversation_id, user_id)
            )

        return True

    def get_conversation(
        self,
        conversation_id: str,
        user_id: str
    ) -> dict | None:

        with self._get_connection() as connection:

            conversation = connection.execute(
                """
                SELECT id, title, created_at, updated_at
                FROM conversations
                WHERE id = ? AND user_id = ?
                """,
                (conversation_id, user_id)
            ).fetchone()

            if conversation is None:
                return None

            messages = connection.execute(
                """
                SELECT id, role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id
                """,
                (conversation_id,)
            ).fetchall()

        return {
            "id": conversation[0],
            "title": conversation[1],
            "created_at": conversation[2],
            "updated_at": conversation[3],
            "messages": [
                {
                    "id": message[0],
                    "role": message[1],
                    "content": message[2]
                }
                for message in messages
            ],
            "total_messages": len(messages)
        }

    def _build_date_filter(self, date_filter: str) -> str | None:

        now = datetime.now(timezone.utc)

        if date_filter == "today":
            start_date = now.date().isoformat()

        elif date_filter == "7days":
            start_date = (
                now.date() - timedelta(days=6)
            ).isoformat()

        elif date_filter == "30days":
            start_date = (
                now.date() - timedelta(days=29)
            ).isoformat()

        elif date_filter == "all":
            return None

        else:
            raise ValueError(
                "Date filter must be all, today, 7days, or 30days."
            )

        return start_date

    def get_conversations(
        self,
        user_id: str,
        limit: int = 10,
        offset: int = 0,
        search: str | None = None,
        date_filter: str = "all"
    ) -> list[dict]:

        search_pattern = self._build_search_pattern(search)
        start_date = self._build_date_filter(date_filter)

        query = """
            SELECT
                conversations.id,
                conversations.title,
                conversations.created_at,
                conversations.updated_at,
                COUNT(messages.id) AS total_messages
            FROM conversations
            LEFT JOIN messages
                ON conversations.id = messages.conversation_id
            WHERE conversations.user_id = ?
        """

        parameters = [user_id]

        if start_date:
            query += """
                AND conversations.created_at >= ?
            """
            parameters.append(start_date)

        if search_pattern:
            query += """
                AND (
                    conversations.id LIKE ? ESCAPE '!'
                    OR conversations.title LIKE ? ESCAPE '!'
                    OR EXISTS (
                        SELECT 1
                        FROM messages AS search_messages
                        WHERE search_messages.conversation_id =
                            conversations.id
                        AND search_messages.content LIKE ? ESCAPE '!'
                    )
                )
            """

            parameters.extend([
                search_pattern,
                search_pattern,
                search_pattern
            ])

        query += """
            GROUP BY conversations.id
            ORDER BY
                conversations.updated_at DESC,
                conversations.id DESC
            LIMIT ? OFFSET ?
        """

        parameters.extend([limit, offset])

        with self._get_connection() as connection:
            rows = connection.execute(
                query,
                parameters
            ).fetchall()

        return [
            {
                "id": row[0],
                "title": row[1],
                "created_at": row[2],
                "updated_at": row[3],
                "total_messages": row[4]
            }
            for row in rows
        ]

    def get_conversations_count(
        self,
        user_id: str,
        search: str | None = None,
        date_filter: str = "all"
    ) -> int:

        search_pattern = self._build_search_pattern(search)
        start_date = self._build_date_filter(date_filter)

        query = """
            SELECT COUNT(*)
            FROM conversations
            WHERE user_id = ?
        """

        parameters = [user_id]

        if start_date:
            query += """
                AND created_at >= ?
            """
            parameters.append(start_date)

        if search_pattern:
            query += """
                AND (
                    id LIKE ? ESCAPE '!'
                    OR title LIKE ? ESCAPE '!'
                    OR EXISTS (
                        SELECT 1
                        FROM messages AS search_messages
                        WHERE search_messages.conversation_id =
                            conversations.id
                        AND search_messages.content LIKE ? ESCAPE '!'
                    )
                )
            """

            parameters.extend([
                search_pattern,
                search_pattern,
                search_pattern
            ])

        with self._get_connection() as connection:
            result = connection.execute(
                query,
                parameters
            ).fetchone()

        return result[0]
    
    def get_conversations_count(
        self,
        user_id: str,
        search: str | None = None
    ) -> int:

        search_pattern = self._build_search_pattern(search)

        query = """
            SELECT COUNT(*)
            FROM conversations
            WHERE user_id = ?
        """

        parameters = [user_id]

        if search_pattern:

            query += """
                AND (
                    id LIKE ? ESCAPE '!'
                    OR title LIKE ? ESCAPE '!'
                    OR EXISTS (
                        SELECT 1
                        FROM messages AS search_messages
                        WHERE search_messages.conversation_id =
                            conversations.id
                        AND search_messages.content LIKE ? ESCAPE '!'
                    )
                )
            """

            parameters.extend([
                search_pattern,
                search_pattern,
                search_pattern
            ])

        with self._get_connection() as connection:

            result = connection.execute(
                query,
                parameters
            ).fetchone()

        return result[0]

    def get_dashboard_stats(
        self,
        user_id: str,
        period_days: int = 7
    ) -> dict:

        now = datetime.now(timezone.utc)
        today = now.date()

        active_since = (
            now - timedelta(hours=24)
        ).isoformat()

        if period_days not in (7, 30, 90):
            raise ValueError('Period must be 7, 30, or 90 days.')

        first_day = today - timedelta(days=period_days - 1)

        with self._get_connection() as connection:

            total_conversations = connection.execute(
                """
                SELECT COUNT(*)
                FROM conversations
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()[0]

            message_stats = connection.execute(
                """
                SELECT
                    COUNT(messages.id),
                    SUM(
                        CASE WHEN messages.role = 'user'
                        THEN 1 ELSE 0 END
                    ),
                    SUM(
                        CASE WHEN messages.role = 'assistant'
                        THEN 1 ELSE 0 END
                    )
                FROM messages
                INNER JOIN conversations
                    ON conversations.id = messages.conversation_id
                WHERE conversations.user_id = ?
                """,
                (user_id,)
            ).fetchone()

            total_messages = message_stats[0] or 0
            total_user_messages = message_stats[1] or 0
            total_ai_responses = message_stats[2] or 0

            conversations_today = connection.execute(
                """
                SELECT COUNT(*)
                FROM conversations
                WHERE user_id = ?
                  AND substr(created_at, 1, 10) = ?
                """,
                (user_id, today.isoformat())
            ).fetchone()[0]

            active_conversations = connection.execute(
                """
                SELECT COUNT(*)
                FROM conversations
                WHERE user_id = ?
                  AND updated_at >= ?
                """,
                (user_id, active_since)
            ).fetchone()[0]

            activity_rows = connection.execute(
                """
                SELECT
                    substr(created_at, 1, 10) AS activity_date,
                    COUNT(*) AS conversation_count
                FROM conversations
                WHERE user_id = ?
                  AND created_at >= ?
                GROUP BY activity_date
                ORDER BY activity_date
                """,
                (user_id, first_day.isoformat())
            ).fetchall()

        activity_by_date = {
            row[0]: row[1]
            for row in activity_rows
        }

        activity = [
            {
                "date": (
                    first_day + timedelta(days=day)
                ).isoformat(),
                "conversations": activity_by_date.get(
                    (
                        first_day + timedelta(days=day)
                    ).isoformat(),
                    0
                )
            }
            for day in range(period_days)
        ]

        average_messages_per_conversation = (
            round(total_messages / total_conversations, 2)
            if total_conversations > 0
            else 0
        )

        tracked_messages = (
            total_user_messages + total_ai_responses
        )

        ai_response_share = (
            round(
                total_ai_responses / tracked_messages * 100,
                1
            )
            if tracked_messages > 0
            else 0
        )

        return {
            "total_conversations": total_conversations,
            "total_messages": total_messages,
            "conversations_today": conversations_today,
            "active_conversations": active_conversations,
            "activity_last_7_days": activity if period_days == 7 else [],
            "activity": activity,
            "period_days": period_days,
            "total_user_messages": total_user_messages,
            "total_ai_responses": total_ai_responses,
            "average_messages_per_conversation": (
                average_messages_per_conversation
            ),
            "ai_response_share": ai_response_share
        }

    def rename_conversation(
        self,
        conversation_id: str,
        user_id: str,
        title: str
    ) -> bool:

        title = " ".join(title.split())

        if not title:
            raise ValueError(
                "Conversation title cannot be empty."
            )

        if len(title) > self.TITLE_MAX_LENGTH:
            raise ValueError(
                f"Conversation title cannot exceed "
                f"{self.TITLE_MAX_LENGTH} characters."
            )

        now = datetime.now(timezone.utc).isoformat()

        with self._get_connection() as connection:

            result = connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    title,
                    now,
                    conversation_id,
                    user_id
                )
            )

            return result.rowcount > 0

    def delete_conversation(
        self,
        conversation_id: str,
        user_id: str
    ) -> bool:

        with self._get_connection() as connection:

            result = connection.execute(
                """
                SELECT 1
                FROM conversations
                WHERE id = ? AND user_id = ?
                LIMIT 1
                """,
                (conversation_id, user_id)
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
                WHERE id = ? AND user_id = ?
                """,
                (conversation_id, user_id)
            )

        return True

    def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str
    ) -> None:

        now = datetime.now(timezone.utc).isoformat()

        fallback_title = self._build_fallback_title(
            conversation_id
        )

        with self._get_connection() as connection:

            connection.execute("""
                INSERT OR IGNORE INTO conversations (
                    id,
                    user_id,
                    created_at,
                    updated_at,
                    title
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                conversation_id,
                user_id,
                now,
                now,
                fallback_title
            ))

            conversation = connection.execute(
                """
                SELECT user_id
                FROM conversations
                WHERE id = ?
                """,
                (conversation_id,)
            ).fetchone()

            if conversation is None or conversation[0] != user_id:
                raise PermissionError(
                    "Conversation does not belong to this user."
                )

            first_user_message = connection.execute(
                """
                SELECT 1
                FROM messages
                WHERE conversation_id = ?
                  AND role = 'user'
                LIMIT 1
                """,
                (conversation_id,)
            ).fetchone()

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

            if role == "user" and first_user_message is None:

                title = self._build_title(content)

                connection.execute(
                    """
                    UPDATE conversations
                    SET title = ?
                    WHERE id = ? AND user_id = ?
                    """,
                    (title, conversation_id, user_id)
                )

            connection.execute("""
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ? AND user_id = ?
            """, (now, conversation_id, user_id))


conversation_service = ConversationService()