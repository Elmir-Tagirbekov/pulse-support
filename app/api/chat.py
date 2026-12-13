from uuid import uuid4

from fastapi import APIRouter, HTTPException

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    MessageResponse
)

from app.services.ai_service import (
    generate_response,
    AIServiceError
)

from app.services.conversation_service import conversation_service


router = APIRouter()


@router.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Chat"],
    summary="Send a message to the AI support agent",
    description="""
Send a message to the AI-powered customer support agent.

A new conversation is automatically created if no `conversation_id`
is provided.

If an existing `conversation_id` is provided, the AI agent
continues the conversation using its stored history.

The response includes the AI-generated answer and conversation ID.
""",
    responses={
        200: {
            "description": "AI response generated successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "answer": "Hello! How can I help you today?",
                        "status": "success",
                        "conversation_id": "123e4567-e89b-12d3-a456-426614174000"
                    }
                }
            }
        },
        429: {
            "description": "Gemini API rate limit exceeded."
        },
        502: {
            "description": "Gemini API request or authentication failed."
        },
        503: {
            "description": "AI service is unavailable or not configured."
        },
        500: {
            "description": "Unexpected internal AI service error."
        },
        422: {
            "description": "Request validation failed."
        }
    }
)
def chat(request: ChatRequest):

    conversation_id = request.conversation_id or str(uuid4())

    try:
        answer = generate_response(
            message=request.message,
            conversation_id=conversation_id
        )

        return ChatResponse(
            answer=answer,
            status="success",
            conversation_id=conversation_id
        )

    except AIServiceError as error:
        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )


@router.get(
    "/chat/{conversation_id}/history",
    response_model=ConversationHistoryResponse,
    tags=["Chat"],
    summary="Get conversation message history",
    description="""
Retrieve all messages belonging to a specific conversation.

Messages are returned in chronological order.

Returns HTTP 404 if the conversation does not exist.
""",
    responses={
        200: {
            "description": "Conversation history retrieved successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "conversation_id": "123e4567-e89b-12d3-a456-426614174000",
                        "messages": [
                            {
                                "role": "user",
                                "content": "Where is my order?"
                            },
                            {
                                "role": "assistant",
                                "content": "I can help you check your order."
                            }
                        ],
                        "total_messages": 2
                    }
                }
            }
        },
        404: {
            "description": "Conversation not found."
        }
    }
)
def get_conversation_history(conversation_id: str):

    if not conversation_service.conversation_exists(conversation_id):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    history = conversation_service.get_history(conversation_id)

    return ConversationHistoryResponse(
        conversation_id=conversation_id,
        messages=[
            MessageResponse(**message)
            for message in history
        ],
        total_messages=len(history)
    )