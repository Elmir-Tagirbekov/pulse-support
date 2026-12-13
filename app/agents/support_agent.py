from google import genai

from app.core.config import settings


class SupportAgent:

    def __init__(self):

        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is not configured")

        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )

    def get_response(self, message: str, history: list = None) -> str:

        conversation = []

        for item in history or []:

            role = "model" if item["role"] == "assistant" else "user"

            conversation.append({
                "role": role,
                "parts": [{"text": item["content"]}]
            })

        conversation.append({
            "role": "user",
            "parts": [{"text": message}]
        })

        response = self.client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=conversation,
            config={
                "system_instruction": (
                    "You are Pulse Support, a professional "
                    "and friendly customer support assistant. "
                    "Use the conversation history to understand "
                    "the user's context. "
                    "If you don't know something, be honest."
                )
            }
        )

        return response.text