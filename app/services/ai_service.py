from collections.abc import Iterator

from google.genai import errors

from app.agents.support_agent import SupportAgent
from app.services.conversation_service import conversation_service


class AIServiceError(Exception):

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


def _convert_gemini_error(error: errors.APIError) -> AIServiceError:

    if error.code == 429:
        return AIServiceError(
            "Gemini API rate limit exceeded.",
            status_code=429
        )

    if error.code in (401, 403):
        return AIServiceError(
            "Gemini API authentication failed.",
            status_code=502
        )

    if isinstance(error.code, int) and error.code >= 500:
        return AIServiceError(
            "Gemini service is temporarily unavailable.",
            status_code=503
        )

    return AIServiceError(
        "Gemini API request failed.",
        status_code=502
    )


def _validate_answer(answer: str | None) -> str:

    if not isinstance(answer, str) or not answer.strip():
        raise AIServiceError(
            "AI service returned an empty response.",
            status_code=502
        )

    return answer.strip()


def _generate_answer(message: str, history: list[dict]) -> str:

    try:
        agent = SupportAgent()

        answer = agent.get_response(
            message=message,
            history=history
        )

        return _validate_answer(answer)

    except AIServiceError:
        raise

    except errors.APIError as error:
        raise _convert_gemini_error(error) from error

    except ValueError as error:
        raise AIServiceError(
            "Gemini service is not configured.",
            status_code=503
        ) from error

    except Exception as error:
        raise AIServiceError(
            "An unexpected error occurred in the AI service.",
            status_code=500
        ) from error


def generate_response(
    message: str,
    conversation_id: str,
    user_id: str
) -> str:

    try:
        history = conversation_service.get_history(
            conversation_id,
            user_id
        )

        answer = _generate_answer(message, history)

        conversation_service.add_message(
            conversation_id,
            user_id,
            "user",
            message
        )

        conversation_service.add_message(
            conversation_id,
            user_id,
            "assistant",
            answer
        )

        return answer

    except AIServiceError:
        raise

    except PermissionError as error:
        raise AIServiceError(
            "Conversation not found.",
            status_code=404
        ) from error

    except Exception as error:
        raise AIServiceError(
            "An unexpected error occurred in the AI service.",
            status_code=500
        ) from error


def generate_response_stream(
    message: str,
    conversation_id: str,
    user_id: str
) -> Iterator[str]:

    try:
        history = conversation_service.get_history(
            conversation_id,
            user_id
        )

        agent = SupportAgent()
        answer_parts = []

        for chunk in agent.get_response_stream(
            message=message,
            history=history
        ):

            if isinstance(chunk, str) and chunk:
                answer_parts.append(chunk)
                yield chunk

        answer = _validate_answer("".join(answer_parts))

        conversation_service.add_message(
            conversation_id,
            user_id,
            "user",
            message
        )

        conversation_service.add_message(
            conversation_id,
            user_id,
            "assistant",
            answer
        )

    except AIServiceError:
        raise

    except PermissionError as error:
        raise AIServiceError(
            "Conversation not found.",
            status_code=404
        ) from error

    except errors.APIError as error:
        raise _convert_gemini_error(error) from error

    except ValueError as error:
        raise AIServiceError(
            "Gemini service is not configured.",
            status_code=503
        ) from error

    except Exception as error:
        raise AIServiceError(
            "An unexpected error occurred in the AI service.",
            status_code=500
        ) from error


def regenerate_response(
    message: str,
    conversation_id: str,
    message_id: int,
    user_id: str
) -> str:

    try:
        history = conversation_service.get_history_before_message(
            conversation_id,
            user_id,
            message_id
        )

        if history is None:
            raise AIServiceError(
                "Message not found or cannot be edited.",
                status_code=404
            )

        answer = _generate_answer(message, history)

        updated = conversation_service.replace_user_message(
            conversation_id=conversation_id,
            user_id=user_id,
            message_id=message_id,
            new_content=message,
            assistant_answer=answer
        )

        if not updated:
            raise AIServiceError(
                "Message not found or cannot be edited.",
                status_code=404
            )

        return answer

    except AIServiceError:
        raise

    except PermissionError as error:
        raise AIServiceError(
            "Conversation not found.",
            status_code=404
        ) from error

    except Exception as error:
        raise AIServiceError(
            "An unexpected error occurred in the AI service.",
            status_code=500
        ) from error