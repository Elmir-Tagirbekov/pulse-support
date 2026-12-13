import pytest
from pydantic import ValidationError

from app.schemas.chat import ChatRequest


def test_valid_message():

    request = ChatRequest(message="Hello!")

    assert request.message == "Hello!"


def test_message_trims_whitespace():

    request = ChatRequest(message="  Hello!  ")

    assert request.message == "Hello!"


def test_empty_message_rejected():

    with pytest.raises(ValidationError):
        ChatRequest(message="")


def test_whitespace_only_message_rejected():

    with pytest.raises(ValidationError):
        ChatRequest(message="     ")


def test_message_over_2000_characters_rejected():

    with pytest.raises(ValidationError):
        ChatRequest(message="a" * 2001)


def test_message_with_2000_characters_accepted():

    request = ChatRequest(message="a" * 2000)

    assert len(request.message) == 2000