from openai import OpenAI

from app.core.config import settings


class SupportAgent:

    def __init__(self):
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not configured")

        self.client = OpenAI(
            api_key=settings.OPENAI_API_KEY
        )

    def get_response(self, message: str) -> str:

        response = self.client.responses.create(
            model=settings.OPENAI_MODEL,
            instructions=(
                "You are Pulse Support, a professional "
                "and friendly customer support assistant. "
                "Help users solve their problems clearly. "
                "If you don't know something, be honest."
            ),
            input=message
        )

        return response.output_text