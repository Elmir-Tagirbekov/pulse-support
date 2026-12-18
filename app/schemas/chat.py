from pydantic import BaseModel, Field, field_validator


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
        description="Message sent by the user to the AI support agent.",
        examples=["Hello! I need help with my order."]
    )

    conversation_id: str | None = Field(
        default=None,
        description=(
            "Unique conversation identifier. "
            "Provide an existing ID to continue a conversation. "
            "Leave empty to create a new conversation."
        ),
        examples=["123e4567-e89b-12d3-a456-426614174000"]
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty or contain only spaces.")

        return value

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "message": "Hello! I need help with my order.",
                    "conversation_id": None
                }
            ]
        }
    }


class ChatResponse(BaseModel):
    answer: str = Field(
        description="AI-generated response."
    )

    status: str = Field(
        description="Status of the request."
    )

    conversation_id: str = Field(
        description="Unique identifier of the conversation."
    )

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "answer": "Hello! How can I help you today?",
                    "status": "success",
                    "conversation_id": "123e4567-e89b-12d3-a456-426614174000"
                }
            ]
        }
    }


class MessageResponse(BaseModel):
    id: int | None = Field(
        default=None,
        description="Unique message identifier. None when not available."
    )

    role: str = Field(
        description="Message sender role: user or assistant."
    )

    content: str = Field(
        description="Text content of the message."
    )


class ConversationHistoryResponse(BaseModel):
    conversation_id: str = Field(
        description="Unique identifier of the conversation."
    )

    messages: list[MessageResponse] = Field(
        description="Messages stored in the conversation."
    )

    total_messages: int = Field(
        description="Total number of messages in the conversation."
    )


class ConversationDetailResponse(BaseModel):
    id: str = Field(
        description="Unique conversation identifier."
    )

    title: str = Field(
        description="Human-readable conversation title."
    )

    created_at: str = Field(
        description="Date and time when the conversation was created."
    )

    updated_at: str = Field(
        description="Date and time when the conversation was last updated."
    )

    messages: list[MessageResponse] = Field(
        description="Complete conversation message history."
    )

    total_messages: int = Field(
        description="Total number of messages."
    )


class ConversationSummaryResponse(BaseModel):
    id: str = Field(
        description="Unique conversation identifier."
    )

    title: str = Field(
        description="Human-readable conversation title."
    )

    created_at: str = Field(
        description="Date and time when the conversation was created."
    )

    updated_at: str = Field(
        description="Date and time when the conversation was last updated."
    )

    total_messages: int = Field(
        description="Total number of messages in the conversation."
    )


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummaryResponse] = Field(
        description="List of conversation summaries."
    )

    total: int = Field(
        description="Total number of conversations in the database."
    )

    limit: int = Field(
        description="Maximum number of conversations returned."
    )

    offset: int = Field(
        description="Number of conversations skipped."
    )


class ConversationRenameRequest(BaseModel):
    title: str = Field(
        min_length=1,
        max_length=60,
        description="New title for the conversation.",
        examples=["Order support request"]
    )

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Conversation title cannot be empty or contain only spaces."
            )

        return value