import logging

from email.utils import getaddresses

from app.services.gmail_service import gmail_service


logger = logging.getLogger(__name__)


class CustomerService:

    MAX_EMAILS = 100

    def _get_gmail_data(self, user_id: str):
        from app.api.gmail import (
            get_gmail_client,
            format_email_metadata
        )

        connection = gmail_service.get_connection(user_id)

        if connection is None:
            raise ValueError("Gmail account is not connected.")

        gmail_client = get_gmail_client(user_id)

        response = (
            gmail_client.users()
            .messages()
            .list(
                userId="me",
                q="in:anywhere -in:spam -in:trash",
                maxResults=self.MAX_EMAILS
            )
            .execute()
        )

        messages = []

        for item in response.get("messages", []):
            message = (
                gmail_client.users()
                .messages()
                .get(
                    userId="me",
                    id=item["id"],
                    format="metadata",
                    metadataHeaders=[
                        "From",
                        "To",
                        "Cc",
                        "Subject",
                        "Date",
                        "Auto-Submitted",
                        "Precedence",
                        "List-Unsubscribe",
                        "X-Auto-Response-Suppress"
                    ]
                )
                .execute()
            )

            messages.append(format_email_metadata(message))

        return connection["google_email"], messages

    @staticmethod
    def _is_automated_message(message: dict) -> bool:
        auto_submitted = (
            message.get("auto_submitted") or ""
        ).strip().lower()

        precedence = (
            message.get("precedence") or ""
        ).strip().lower()

        list_unsubscribe = (
            message.get("list_unsubscribe") or ""
        ).strip()

        # Auto-Submitted: auto-generated / auto-replied
        if auto_submitted and auto_submitted != "no":
            return True

        # Bulk, list and junk messages are not treated as customers.
        if precedence in {"bulk", "list", "junk"}:
            return True

        # List-Unsubscribe is a strong newsletter/marketing signal.
        if list_unsubscribe:
            return True

        # X-Auto-Response-Suppress alone is not sufficient:
        # legitimate business emails may contain this header.
        return False

    @staticmethod
    def _get_addresses(value: str | None) -> list[tuple[str, str]]:
        if not value:
            return []

        return [
            (name.strip(), email.strip().lower())
            for name, email in getaddresses([value])
            if email.strip()
        ]

    @classmethod
    def _normalize_email(cls, value: str | None) -> str:
        addresses = cls._get_addresses(value)

        if not addresses:
            return ""

        return addresses[0][1]

    @classmethod
    def _get_display_name(cls, value: str | None) -> str | None:
        addresses = cls._get_addresses(value)

        if not addresses:
            return None

        return addresses[0][0] or None

    @classmethod
    def _get_external_recipients(
        cls,
        message: dict,
        own_email: str
    ) -> list[tuple[str, str]]:

        recipient_values = [
            message.get("to", ""),
            message.get("cc", "")
        ]

        recipients = {}

        for value in recipient_values:
            for name, email in cls._get_addresses(value):

                if not email or email == own_email:
                    continue

                if email not in recipients:
                    recipients[email] = name

        return [
            (name, email)
            for email, name in recipients.items()
        ]

    def list_customers(
        self,
        user_id: str,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0
    ) -> dict:

        own_email, messages = self._get_gmail_data(user_id)
        own_email = own_email.strip().lower()

        customers = {}

        for message in messages:

            if self._is_automated_message(message):
                continue

            sender = message.get("from", "")
            sender_email = self._normalize_email(sender)

            if not sender_email:
                continue

            if sender_email == own_email:
                direction = "sent"

                customer_addresses = self._get_external_recipients(
                    message,
                    own_email
                )
            else:
                direction = "received"

                customer_addresses = [
                    (self._get_display_name(sender), sender_email)
                ]

            for customer_name, customer_email in customer_addresses:

                if (
                    not customer_email
                    or customer_email == own_email
                ):
                    continue

                if customer_email not in customers:
                    customers[customer_email] = {
                        "email": customer_email,
                        "name": customer_name,
                        "last_contact_at": message.get("date"),
                        "total_received": 0,
                        "total_sent": 0,
                        "latest_subject": message.get("subject"),
                        "latest_snippet": message.get("snippet"),
                    }

                customer = customers[customer_email]

                if customer_name and not customer["name"]:
                    customer["name"] = customer_name

                if direction == "received":
                    customer["total_received"] += 1
                else:
                    customer["total_sent"] += 1

                message_date = message.get("date")

                if message_date and (
                    not customer["last_contact_at"]
                    or message_date > customer["last_contact_at"]
                ):
                    customer["last_contact_at"] = message_date
                    customer["latest_subject"] = message.get("subject")
                    customer["latest_snippet"] = message.get("snippet")

        result = list(customers.values())

        if search:
            search_value = search.strip().lower()

            result = [
                customer
                for customer in result
                if search_value in customer["email"].lower()
                or search_value in (customer["name"] or "").lower()
            ]

        result.sort(
            key=lambda customer: customer["last_contact_at"] or "",
            reverse=True
        )

        total = len(result)

        return {
            "customers": result[offset:offset + limit],
            "total": total
        }

    def get_customer(
        self,
        user_id: str,
        customer_email: str
    ) -> dict | None:

        own_email, messages = self._get_gmail_data(user_id)

        own_email = own_email.strip().lower()
        customer_email = customer_email.strip().lower()

        if not customer_email or customer_email == own_email:
            return None

        history = []
        customer_name = None

        for message in messages:

            if self._is_automated_message(message):
                continue

            sender = message.get("from", "")
            sender_email = self._normalize_email(sender)

            recipients = self._get_external_recipients(
                message,
                own_email
            )

            recipient_emails = {
                email
                for _, email in recipients
            }

            if sender_email == customer_email:
                direction = "received"

                customer_name = (
                    customer_name
                    or self._get_display_name(sender)
                )

            elif (
                sender_email == own_email
                and customer_email in recipient_emails
            ):
                direction = "sent"

                for name, email in recipients:
                    if email == customer_email:
                        customer_name = customer_name or name or None
                        break

            else:
                continue

            history.append({
                "message_id": message.get("id"),
                "thread_id": message.get("thread_id"),
                "direction": direction,
                "sender": sender,
                "recipient": message.get("to"),
                "cc": message.get("cc"),
                "subject": message.get("subject"),
                "date": message.get("date"),
                "snippet": message.get("snippet")
            })

        if not history:
            return None

        history.sort(
            key=lambda item: item["date"] or "",
            reverse=True
        )

        total_received = sum(
            item["direction"] == "received"
            for item in history
        )

        total_sent = sum(
            item["direction"] == "sent"
            for item in history
        )

        latest = history[0]

        return {
            "email": customer_email,
            "name": customer_name,
            "last_contact_at": latest["date"],
            "total_received": total_received,
            "total_sent": total_sent,
            "latest_subject": latest["subject"],
            "latest_snippet": latest["snippet"],
            "history": history
        }


customer_service = CustomerService()