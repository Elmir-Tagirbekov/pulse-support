from datetime import timedelta

import pytest

from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


def test_password_hashing():

    password = "TestPassword123!"

    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)


def test_wrong_password():

    password = "TestPassword123!"

    hashed = hash_password(password)

    assert not verify_password(
        "WrongPassword123!",
        hashed
    )


def test_create_access_token():

    token = create_access_token("user-123")

    assert isinstance(token, str)

    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "user-123"


def test_expired_access_token():

    token = create_access_token(
        "user-123",
        expires_delta=timedelta(seconds=-1)
    )

    assert decode_access_token(token) is None


def test_invalid_access_token():

    assert decode_access_token("invalid-token") is None


def test_empty_user_id():

    with pytest.raises(ValueError):

        create_access_token("")


def test_missing_jwt_secret(monkeypatch):

    monkeypatch.setattr(
        settings,
        "JWT_SECRET_KEY",
        ""
    )

    with pytest.raises(RuntimeError):

        create_access_token("user-123")