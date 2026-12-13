from openai import (
    APIError,
    APIConnectionError,
    AuthenticationError,
    RateLimitError
)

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

        conversation_service.add_message(
            conversation_id, "user", message
        )

        conversation_service.add_message(
            conversation_id, "assistant", answer
        )

        return answer

    except AuthenticationError:
        raise AIServiceError("AI authentication failed.")

    except RateLimitError:
        raise AIServiceError("AI service rate limit exceeded.")

    except APIConnectionError:
        raise AIServiceError("Unable to connect to AI service.")

    except APIError:
        raise AIServiceError("AI service is temporarily unavailable.")

    except ValueError:
        raise AIServiceError("AI service is not configured.")