from app.services.ai_service import generate_response


def test_generate_response():
    message = "I need help with my order"

    response = generate_response(message)

    assert isinstance(response, str)
    assert message in response
    assert len(response) > 0