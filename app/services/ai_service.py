from openai import APIError, APIConnectionError, AuthenticationError, RateLimitError

from app.agents.support_agent import SupportAgent


class AIServiceError(Exception):
    pass


def generate_response(message: str) -> str:

    try:
        agent = SupportAgent()
        return agent.get_response(message)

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