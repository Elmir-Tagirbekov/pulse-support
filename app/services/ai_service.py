from google.genai import errors

from app.agents.support_agent import SupportAgent
from app.services.conversation_service import conversation_service


class AIServiceError(Exception):

    def __init__(self, message: str, status_code: int = 503):
        super().__init__(message)
        self.status_code = status_code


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

        agent = SupportAgent()

        answer = agent.get_response(
            message=message,
            history=history
        )

        if not answer:
            raise AIServiceError(
                "AI service returned an empty response.",
                status_code=502
            )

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

    except PermissionError:
        raise AIServiceError(
            "Conversation not found.",
            status_code=404
        )

    except errors.APIError as error:

        if error.code == 429:
            raise AIServiceError(
                "Gemini API rate limit exceeded.",
                status_code=429
            )

        if error.code in (401, 403):
            raise AIServiceError(
                "Gemini API authentication failed.",
                status_code=502
            )

        if isinstance(error.code, int) and error.code >= 500:
            raise AIServiceError(
                "Gemini service is temporarily unavailable.",
                status_code=503
            )

        raise AIServiceError(
            "Gemini API request failed.",
            status_code=502
        )

    except ValueError:
        raise AIServiceError(
            "Gemini service is not configured.",
            status_code=503
        )

    except Exception:
        raise AIServiceError(
            "An unexpected error occurred in the AI service.",
            status_code=500
        )