from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from slowapi import Limiter

from app.core.limiter import limiter

from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    MessageResponse
)

from app.api.auth import get_current_user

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

JWT authentication is required.

A new conversation is automatically created if no
conversation_id is provided.

Existing conversations can only be accessed by their owners.
""",
    responses={
        200: {
            "description": "AI response generated successfully."
        },
        401: {
            "description": "Authentication required or token is invalid."
        },
        404: {
            "description": "Conversation not found."
        },
        429: {
            "description": "Rate limit exceeded or Gemini API rate limit exceeded."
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
@limiter.limit("10/minute")
def chat(
    request: Request,
    chat_request: ChatRequest,
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    conversation_id = (
        chat_request.conversation_id or str(uuid4())
    )

    if chat_request.conversation_id:

        if not conversation_service.conversation_exists(
            conversation_id,
            user_id
        ):
            raise HTTPException(
                status_code=404,
                detail="Conversation not found"
            )

    try:

        answer = generate_response(
            message=chat_request.message,
            conversation_id=conversation_id,
            user_id=user_id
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
Retrieve messages belonging to a specific conversation.

JWT authentication is required.

Users can only retrieve their own conversations.

Returns HTTP 404 if the conversation does not exist
or does not belong to the authenticated user.
""",
    responses={
        200: {
            "description": "Conversation history retrieved successfully."
        },
        401: {
            "description": "Authentication required or token is invalid."
        },
        404: {
            "description": "Conversation not found."
        }
    }
)
def get_conversation_history(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    if not conversation_service.conversation_exists(
        conversation_id,
        user_id
    ):
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    history = conversation_service.get_history(
        conversation_id,
        user_id
    )

    return ConversationHistoryResponse(
        conversation_id=conversation_id,
        messages=[
            MessageResponse(**message)
            for message in history
        ],
        total_messages=len(history)
    )