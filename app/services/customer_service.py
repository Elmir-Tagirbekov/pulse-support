import logging

from email.utils import parseaddr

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
                        "Subject",
                        "Date"
                    ]
                )
                .execute()
            )

            messages.append(
                format_email_metadata(message)
            )

        return connection["google_email"], messages

    @staticmethod
    def _normalize_email(value: str | None) -> str:
        if not value:
            return ""

        return parseaddr(value)[1].strip().lower()

    @staticmethod
    def _get_display_name(value: str | None) -> str | None:
        if not value:
            return None

        name, _ = parseaddr(value)

        return name.strip() or None

    def list_customers(
        self,
        user_id: str,
        search: str | None = None,
        limit: int = 20,
        offset: int = 0
    ) -> dict:

        own_email, messages = self._get_gmail_data(user_id)

        own_email = own_email.lower()

        customers = {}

        for message in messages:

            sender = message.get("from", "")
            recipient = message.get("to", "")

            sender_email = self._normalize_email(sender)
            recipient_email = self._normalize_email(recipient)

            if (
                not sender_email
                or sender_email == own_email
            ):
                customer_email = recipient_email
                customer_name = self._get_display_name(recipient)
                direction = "sent"

            else:
                customer_email = sender_email
                customer_name = self._get_display_name(sender)
                direction = "received"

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

        own_email = own_email.lower()
        customer_email = customer_email.strip().lower()

        if not customer_email or customer_email == own_email:
            return None

        history = []
        customer_name = None

        for message in messages:

            sender = message.get("from", "")
            recipient = message.get("to", "")

            sender_email = self._normalize_email(sender)
            recipient_email = self._normalize_email(recipient)

            if sender_email == customer_email:
                direction = "received"
                customer_name = (
                    customer_name
                    or self._get_display_name(sender)
                )

            elif recipient_email == customer_email:
                direction = "sent"
                customer_name = (
                    customer_name
                    or self._get_display_name(recipient)
                )

            else:
                continue

            history.append({
                "message_id": message.get("id"),
                "thread_id": message.get("thread_id"),
                "direction": direction,
                "sender": sender,
                "recipient": recipient,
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