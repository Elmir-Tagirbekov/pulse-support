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


class ConversationDetailResponse(BaseModel):
    id: str
    created_at: str
    updated_at: str
    messages: list[MessageResponse]
    total_messages: int


class ConversationSummaryResponse(BaseModel):
    id: str
    created_at: str
    updated_at: str
    total_messages: int


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummaryResponse]
    total: int
    limit: int
    offset: int