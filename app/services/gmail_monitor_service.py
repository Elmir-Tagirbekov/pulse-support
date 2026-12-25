import asyncio
import logging
import sqlite3

from datetime import datetime, timezone
from email.utils import parseaddr

from googleapiclient.errors import HttpError

from app.services.gmail_service import gmail_service
from app.services.email_automation_service import (
    email_automation_service
)
from app.services.email_analysis_service import (
    email_analysis_service
)
from app.services.approval_queue_service import (
    approval_queue_service
)
from app.agents.email_analyzer import EmailAnalyzerError


logger = logging.getLogger(__name__)


class GmailMonitorService:

    POLL_INTERVAL = 60
    HISTORY_PAGE_SIZE = 500

    def __init__(self):
        self.db_path = gmail_service.db_path
        self._task = None
        self._running = False
        self._initialize_database()

    # DATABASE

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _initialize_database(self):
        with self._get_connection() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS gmail_monitor_processed (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    gmail_message_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    processed_at TEXT NOT NULL,
                    UNIQUE(user_id, gmail_message_id)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_gmail_monitor_user
                ON gmail_monitor_processed(user_id)
            """)

            connection.execute("""
                CREATE TABLE IF NOT EXISTS gmail_monitor_state (
                    user_id TEXT PRIMARY KEY,
                    history_id TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)

    def _is_processed(self, user_id, message_id):
        with self._get_connection() as connection:
            row = connection.execute(
                """
                SELECT id
                FROM gmail_monitor_processed
                WHERE user_id = ?
                AND gmail_message_id = ?
                """,
                (user_id, message_id)
            ).fetchone()

        return row is not None

    def _mark_processed(self, user_id, message_id, status):
        with self._get_connection() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO gmail_monitor_processed (
                    user_id,
                    gmail_message_id,
                    status,
                    processed_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    user_id,
                    message_id,
                    status,
                    datetime.now(timezone.utc).isoformat()
                )
            )

    def _get_saved_history_id(self, user_id):
        with self._get_connection() as connection:
            row = connection.execute(
                """
                SELECT history_id
                FROM gmail_monitor_state
                WHERE user_id = ?
                """,
                (user_id,)
            ).fetchone()

        return row[0] if row else None

    def _save_history_id(self, user_id, history_id):
        with self._get_connection() as connection:
            connection.execute(
                """
                INSERT INTO gmail_monitor_state (
                    user_id,
                    history_id,
                    updated_at
                )
                VALUES (?, ?, ?)
                ON CONFLICT(user_id)
                DO UPDATE SET
                    history_id = excluded.history_id,
                    updated_at = excluded.updated_at
                """,
                (
                    user_id,
                    str(history_id),
                    datetime.now(timezone.utc).isoformat()
                )
            )

    # CONNECTED USERS

    def _get_connected_user_ids(self):
        with self._get_connection() as connection:
            rows = connection.execute(
                """
                SELECT user_id
                FROM gmail_connections
                """
            ).fetchall()

        return [row[0] for row in rows]

    # GMAIL HISTORY

    def _get_current_history_id(self, gmail_client):
        profile = (
            gmail_client.users()
            .getProfile(userId="me")
            .execute()
        )

        history_id = profile.get("historyId")

        if not history_id:
            raise ValueError(
                "Gmail profile did not return a history ID."
            )

        return str(history_id)

    def _get_new_message_ids(
        self,
        gmail_client,
        start_history_id
    ):
        message_ids = set()
        page_token = None
        latest_history_id = None

        while True:
            params = {
                "userId": "me",
                "startHistoryId": start_history_id,
                "historyTypes": ["messageAdded"],
                "labelId": "INBOX",
                "maxResults": self.HISTORY_PAGE_SIZE
            }

            if page_token:
                params["pageToken"] = page_token

            response = (
                gmail_client.users()
                .history()
                .list(**params)
                .execute()
            )

            latest_history_id = response.get(
                "historyId",
                latest_history_id
            )

            for history_item in response.get("history", []):
                for added in history_item.get(
                    "messagesAdded",
                    []
                ):
                    message = added.get("message", {})
                    message_id = message.get("id")

                    if message_id:
                        message_ids.add(message_id)

            page_token = response.get("nextPageToken")

            if not page_token:
                break

        if not latest_history_id:
            raise ValueError(
                "Gmail history response did not return historyId."
            )

        return list(message_ids), str(latest_history_id)

    # EMAIL PROCESSING

    def _process_email(self, user_id, gmail_client, message_id):
        from app.api.gmail import (
            extract_email_body,
            format_email_metadata
        )

        message = (
            gmail_client.users()
            .messages()
            .get(
                userId="me",
                id=message_id,
                format="full"
            )
            .execute()
        )

        labels = message.get("labelIds", [])

        if "INBOX" not in labels or "SENT" in labels:
            self._mark_processed(
                user_id,
                message_id,
                "ignored"
            )
            return

        email_data = format_email_metadata(message)
        sender = email_data.get("from") or ""
        sender_email = parseaddr(sender)[1].strip().lower()

        if not sender_email:
            self._mark_processed(
                user_id,
                message_id,
                "invalid_sender"
            )
            return

        mode = email_automation_service.get_mode(
            user_id,
            sender_email
        )

        if mode == "manual":
            self._mark_processed(
                user_id,
                message_id,
                "manual"
            )
            return

        if mode == "automatic":
            self._mark_processed(
                user_id,
                message_id,
                "automatic_disabled"
            )
            return

        if mode != "approval":
            self._mark_processed(
                user_id,
                message_id,
                "ignored"
            )
            return

        subject = (
            email_data.get("subject")
            or "(No subject)"
        )

        body = extract_email_body(
            message.get("payload", {})
        )

        if not body.strip():
            self._mark_processed(
                user_id,
                message_id,
                "empty_body"
            )
            return

        analysis = email_analysis_service.analyze_email(
            subject=subject,
            body=body
        )

        if not isinstance(analysis, dict):
            raise ValueError(
                "Email analysis returned an invalid result."
            )

        draft_body = analysis.get("suggested_reply")

        if (
            not isinstance(draft_body, str)
            or not draft_body.strip()
        ):
            raise ValueError(
                "AI did not generate a valid suggested reply."
            )

        approval_queue_service.create_draft(
            user_id=user_id,
            gmail_message_id=message_id,
            gmail_thread_id=email_data.get("thread_id"),
            recipient=sender_email,
            subject=(
                subject
                if subject.lower().startswith("re:")
                else f"Re: {subject}"
            ),
            draft_body=draft_body
        )

        self._mark_processed(
            user_id,
            message_id,
            "approval"
        )

        logger.info(
            "event=gmail_monitor_email_added_to_queue "
            "user_id=%s message_id=%s",
            user_id,
            message_id
        )

    # USER MONITORING

    def _poll_user(self, user_id):
        from app.api.gmail import get_gmail_client

        try:
            gmail_client = get_gmail_client(user_id)

            current_history_id = (
                self._get_current_history_id(gmail_client)
            )

            saved_history_id = (
                self._get_saved_history_id(user_id)
            )

            if saved_history_id is None:
                self._save_history_id(
                    user_id,
                    current_history_id
                )

                logger.info(
                    "event=gmail_monitor_baseline_created "
                    "user_id=%s",
                    user_id
                )
                return

            try:
                message_ids, latest_history_id = (
                    self._get_new_message_ids(
                        gmail_client,
                        saved_history_id
                    )
                )

            except HttpError as error:
                if getattr(error.resp, "status", None) == 404:
                    self._save_history_id(
                        user_id,
                        current_history_id
                    )

                    logger.warning(
                        "event=gmail_monitor_history_reset "
                        "user_id=%s",
                        user_id
                    )
                    return

                raise

            processing_failed = False

            for message_id in message_ids:
                if self._is_processed(user_id, message_id):
                    continue

                try:
                    self._process_email(
                        user_id,
                        gmail_client,
                        message_id
                    )

                except HttpError as error:
                    status_code = getattr(
                        error.resp,
                        "status",
                        None
                    )

                    if status_code == 404:
                        self._mark_processed(
                            user_id,
                            message_id,
                            "unavailable"
                        )

                        logger.warning(
                            "event=gmail_monitor_message_unavailable "
                            "user_id=%s message_id=%s",
                            user_id,
                            message_id
                        )
                        continue

                    processing_failed = True

                    logger.exception(
                        "event=gmail_monitor_email_error "
                        "user_id=%s message_id=%s",
                        user_id,
                        message_id
                    )

                except EmailAnalyzerError:
                    processing_failed = True

                    logger.exception(
                        "event=gmail_monitor_ai_error "
                        "user_id=%s message_id=%s",
                        user_id,
                        message_id
                    )

                except Exception:
                    processing_failed = True

                    logger.exception(
                        "event=gmail_monitor_email_error "
                        "user_id=%s message_id=%s",
                        user_id,
                        message_id
                    )

            if not processing_failed:
                self._save_history_id(
                    user_id,
                    latest_history_id
                )

        except Exception:
            logger.exception(
                "event=gmail_monitor_user_error user_id=%s",
                user_id
            )

    # POLLING

    def poll_all_users(self):
        user_ids = self._get_connected_user_ids()

        for user_id in user_ids:
            self._poll_user(user_id)

    async def _monitor_loop(self):
        logger.info("event=gmail_monitor_started")

        while self._running:
            try:
                await asyncio.to_thread(
                    self.poll_all_users
                )

            except Exception:
                logger.exception(
                    "event=gmail_monitor_cycle_failed"
                )

            if not self._running:
                break

            await asyncio.sleep(self.POLL_INTERVAL)

        logger.info("event=gmail_monitor_stopped")

    # START / STOP

    async def start(self):
        if self._running:
            return

        self._running = True

        self._task = asyncio.create_task(
            self._monitor_loop()
        )

        logger.info(
            "event=gmail_monitor_background_task_created"
        )

    async def stop(self):
        self._running = False

        if self._task:
            self._task.cancel()

            try:
                await self._task

            except asyncio.CancelledError:
                pass

            self._task = None


gmail_monitor_service = GmailMonitorService()