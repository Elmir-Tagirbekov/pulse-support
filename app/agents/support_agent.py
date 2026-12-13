from openai import OpenAI

from app.core.config import settings


class SupportAgent:

    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not configured")

        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY
        )

    def get_response(self, message: str, history: list = None) -> str:

        conversation = list(history or [])

        conversation.append({
            "role": "user",
            "content": message
        })

        response = self.client.responses.create(
            model=settings.OPENAI_MODEL,
            instructions=(
                "You are Pulse Support, a professional "
                "and friendly customer support assistant. "
                "Use the conversation history to understand "
                "the user's context. "
                "If you don't know something, be honest."
            ),
            input=conversation
        )

        return response.output_text