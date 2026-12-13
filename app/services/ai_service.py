from google.genai import errors

from app.agents.support_agent import SupportAgent
from app.services.conversation_service import conversation_service


class AIServiceError(Exception):
    pass


def generate_response(message: str, conversation_id: str) -> str:

    try:
        history = conversation_service.get_history(conversation_id)

        agent = SupportAgent()

        answer = agent.get_response(
            message=message,
            history=history
        )

        if not answer:
            raise AIServiceError(
                "AI service returned an empty response."
            )

        conversation_service.add_message(
            conversation_id, "user", message
        )

        conversation_service.add_message(
            conversation_id, "assistant", answer
        )

        return answer

    except errors.APIError as error:

        if error.code == 429:
            raise AIServiceError(
                "Gemini API rate limit exceeded."
            )

        if error.code in (401, 403):
            raise AIServiceError(
                "Gemini API authentication failed."
            )

        if error.code >= 500:
            raise AIServiceError(
                "Gemini service is temporarily unavailable."
            )

        raise AIServiceError(
            "Gemini API request failed."
        )

    except ValueError:
        raise AIServiceError(
            "Gemini service is not configured."
        )