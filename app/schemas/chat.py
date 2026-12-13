from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
        description="User message"
    )

    conversation_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    status: str
    conversation_id: str


class MessageResponse(BaseModel):
    role: str
    content: str


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    messages: list[MessageResponse]
    total_messages: int