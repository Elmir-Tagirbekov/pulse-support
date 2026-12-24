import base64
import logging

from email.message import EmailMessage
from email.utils import parseaddr

from googleapiclient.errors import HttpError


logger = logging.getLogger(__name__)


class GmailSendError(Exception):
    """Raised when Gmail email sending fails."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.status_code = status_code


class GmailSendService:

    MAX_RECIPIENT_LENGTH = 254
    MAX_SUBJECT_LENGTH = 998
    MAX_BODY_LENGTH = 100_000

    @staticmethod
    def _validate_email(email: str) -> str:

        if not isinstance(email, str):
            raise GmailSendError("Invalid recipient email address.", 422)

        email = email.strip()

        if len(email) > GmailSendService.MAX_RECIPIENT_LENGTH:
            raise GmailSendError("Recipient email address is too long.", 422)

        _, parsed_email = parseaddr(email)

        if (
            not parsed_email
            or parsed_email != email
            or "@" not in email
            or email.startswith("@")
            or email.endswith("@")
        ):
            raise GmailSendError("Invalid recipient email address.", 422)

        return email

    @staticmethod
    def _build_message(
        recipient: str,
        subject: str,
        body: str,
        html_body: str | None = None,
        in_reply_to: str | None = None,
        references: str | None = None,
    ) -> EmailMessage:

        recipient = GmailSendService._validate_email(recipient)

        if not isinstance(subject, str):
            raise GmailSendError("Invalid email subject.", 422)

        if not isinstance(body, str):
            raise GmailSendError("Invalid email body.", 422)

        if len(subject) > GmailSendService.MAX_SUBJECT_LENGTH:
            raise GmailSendError("Email subject is too long.", 422)

        if len(body) > GmailSendService.MAX_BODY_LENGTH:
            raise GmailSendError("Email body is too long.", 422)

        if not body.strip():
            raise GmailSendError("Email body cannot be empty.", 422)

        if any(char in subject for char in ("\r", "\n")):
            raise GmailSendError(
                "Email subject contains invalid characters.",
                422
            )

        message = EmailMessage()

        message["To"] = recipient
        message["Subject"] = subject

        if in_reply_to:
            message["In-Reply-To"] = in_reply_to

        if references:
            message["References"] = references

        message.set_content(body)

        if html_body is not None:
            if not isinstance(html_body, str):
                raise GmailSendError("Invalid HTML email body.", 422)

            if len(html_body) > GmailSendService.MAX_BODY_LENGTH:
                raise GmailSendError("HTML email body is too long.", 422)

            if html_body:
                message.add_alternative(html_body, subtype="html")

        return message

    @staticmethod
    def _send(
        user_id: str,
        message: EmailMessage,
        thread_id: str | None = None,
    ) -> dict:

        if not user_id or not isinstance(user_id, str):
            raise GmailSendError("Invalid user.", 401)

        encoded_message = base64.urlsafe_b64encode(
            message.as_bytes()
        ).decode("utf-8")

        try:
            from app.api.gmail import get_gmail_client

            gmail_client = get_gmail_client(user_id)

            request_body = {
                "raw": encoded_message
            }

            if thread_id:
                request_body["threadId"] = thread_id

            response = (
                gmail_client.users()
                .messages()
                .send(
                    userId="me",
                    body=request_body
                )
                .execute()
            )

            logger.info(
                "event=gmail_email_sent user_id=%s message_id=%s",
                user_id,
                response.get("id")
            )

            return {
                "success": True,
                "message_id": response.get("id"),
                "thread_id": response.get("threadId")
            }

        except HttpError as error:

            status_code = getattr(error.resp, "status", 502)

            logger.warning(
                "event=gmail_email_send_failed user_id=%s status=%s",
                user_id,
                status_code
            )

            messages = {
                401: "Gmail authorization expired. Reconnect Gmail.",
                403: "Gmail sending permission was denied.",
                429: "Gmail sending rate limit exceeded.",
            }

            raise GmailSendError(
                messages.get(status_code, "Gmail could not send the email."),
                status_code if status_code in messages else 502
            ) from error

    @staticmethod
    def send_email(
        user_id: str,
        recipient: str,
        subject: str,
        body: str,
        html_body: str | None = None
    ) -> dict:

        message = GmailSendService._build_message(
            recipient=recipient,
            subject=subject,
            body=body,
            html_body=html_body
        )

        return GmailSendService._send(
            user_id=user_id,
            message=message
        )

    @staticmethod
    def send_reply(
        user_id: str,
        recipient: str,
        subject: str,
        body: str,
        thread_id: str,
        in_reply_to: str,
        references: str | None = None,
    ) -> dict:

        if not thread_id or not isinstance(thread_id, str):
            raise GmailSendError("Original Gmail thread ID is missing.", 422)

        if not in_reply_to or not isinstance(in_reply_to, str):
            raise GmailSendError("Original email Message-ID is missing.", 422)

        message = GmailSendService._build_message(
            recipient=recipient,
            subject=subject,
            body=body,
            in_reply_to=in_reply_to,
            references=references,
        )

        return GmailSendService._send(
            user_id=user_id,
            message=message,
            thread_id=thread_id,
        )


gmail_send_service = GmailSendService()