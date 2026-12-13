import pytest

from fastapi.testclient import TestClient

from app.main import app
from app.core.limiter import limiter


client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_rate_limits():

    limiter.reset()

    yield

    limiter.reset()


def test_login_rate_limit():

    payload = {
        "email": "rate-limit@example.com",
        "password": "wrong-password"
    }

    for _ in range(5):

        response = client.post(
            "/auth/login",
            json=payload
        )

        assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json=payload
    )

    assert response.status_code == 429
    assert response.json()["error"] == "Rate limit exceeded: 5 per 1 minute"