from app.services.customer_service import CustomerService


def make_message(
    message_id,
    sender,
    recipient,
    date,
    subject="Test",
    cc="",
):
    return {
        "id": message_id,
        "thread_id": f"thread-{message_id}",
        "from": sender,
        "to": recipient,
        "cc": cc,
        "subject": subject,
        "date": date,
        "snippet": "Test email",
    }


def make_service(messages):
    service = CustomerService()
    service._get_gmail_data = lambda user_id: (
        "me@example.com",
        messages,
    )
    return service


def test_received_email_is_counted_for_sender():
    service = make_service([
        make_message(
            "1",
            "Customer <customer@example.com>",
            "me@example.com",
            "2026-12-25T10:00:00",
        )
    ])

    result = service.list_customers("user")

    assert result["total"] == 1
    assert result["customers"][0]["email"] == "customer@example.com"
    assert result["customers"][0]["total_received"] == 1
    assert result["customers"][0]["total_sent"] == 0


def test_sent_email_is_counted_for_recipient():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "customer@example.com",
            "2026-12-25T10:00:00",
        )
    ])

    result = service.list_customers("user")

    assert result["total"] == 1
    assert result["customers"][0]["email"] == "customer@example.com"
    assert result["customers"][0]["total_sent"] == 1
    assert result["customers"][0]["total_received"] == 0


def test_multiple_recipients_are_counted_separately():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "Alice <alice@example.com>, Bob <bob@example.com>",
            "2026-12-25T10:00:00",
        )
    ])

    result = service.list_customers("user")

    assert result["total"] == 2

    customers = {
        customer["email"]: customer
        for customer in result["customers"]
    }

    assert customers["alice@example.com"]["total_sent"] == 1
    assert customers["bob@example.com"]["total_sent"] == 1


def test_customer_profile_includes_sent_email():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "customer@example.com",
            "2026-12-25T10:00:00",
        )
    ])

    result = service.get_customer("user", "customer@example.com")

    assert result["email"] == "customer@example.com"
    assert result["total_sent"] == 1
    assert len(result["history"]) == 1
    assert result["history"][0]["direction"] == "sent"


def test_customer_profile_includes_received_email():
    service = make_service([
        make_message(
            "1",
            "customer@example.com",
            "me@example.com",
            "2026-12-25T10:00:00",
        )
    ])

    result = service.get_customer("user", "customer@example.com")

    assert result["email"] == "customer@example.com"
    assert result["total_received"] == 1
    assert len(result["history"]) == 1
    assert result["history"][0]["direction"] == "received"


def test_cc_recipient_is_counted_as_customer():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "alice@example.com",
            "2026-12-25T10:00:00",
            cc="Bob <bob@example.com>",
        )
    ])

    result = service.list_customers("user")

    customers = {
        customer["email"]: customer
        for customer in result["customers"]
    }

    assert result["total"] == 2
    assert customers["alice@example.com"]["total_sent"] == 1
    assert customers["bob@example.com"]["total_sent"] == 1


def test_cc_recipient_has_email_in_customer_history():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "alice@example.com",
            "2026-12-25T10:00:00",
            cc="Bob <bob@example.com>",
        )
    ])

    result = service.get_customer("user", "bob@example.com")

    assert result is not None
    assert result["total_sent"] == 1
    assert len(result["history"]) == 1
    assert result["history"][0]["direction"] == "sent"


def test_duplicate_recipient_in_to_and_cc_is_counted_once():
    service = make_service([
        make_message(
            "1",
            "me@example.com",
            "bob@example.com",
            "2026-12-25T10:00:00",
            cc="Bob <bob@example.com>",
        )
    ])

    result = service.list_customers("user")

    assert result["total"] == 1
    assert result["customers"][0]["total_sent"] == 1