import json
import logging
from collections.abc import Iterator
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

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
    generate_response_stream,
    regenerate_response,
    AIServiceError
)
from app.services.conversation_service import conversation_service


router = APIRouter()

logger = logging.getLogger(__name__)


def _sse_event(event_name: str, data: dict) -> str:
    payload = json.dumps(
        data,
        ensure_ascii=False
    )

    return f"event: {event_name}\ndata: {payload}\n\n"


@router.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Chat"],
    summary="Send a message to the AI support agent",
    description="Send a message to the AI-powered customer support agent."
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
        ) from error


@router.post(
    "/chat/stream",
    tags=["Chat"],
    summary="Stream an AI response",
    description="Generate an AI response and stream it progressively using Server-Sent Events."
)
@limiter.limit("10/minute")
def chat_stream(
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

    def event_stream() -> Iterator[str]:

        try:

            for chunk in generate_response_stream(
                message=chat_request.message,
                conversation_id=conversation_id,
                user_id=user_id
            ):

                yield _sse_event(
                    "token",
                    {"text": chunk}
                )

            yield _sse_event(
                "done",
                {"conversation_id": conversation_id}
            )

        except AIServiceError as error:

            logger.warning(
                "AI streaming error: %s",
                error
            )

            yield _sse_event(
                "error",
                {
                    "detail": str(error),
                    "status_code": error.status_code
                }
            )

        except Exception:

            logger.exception(
                "Unexpected error during AI streaming"
            )

            yield _sse_event(
                "error",
                {
                    "detail": (
                        "An unexpected error occurred "
                        "while generating the response."
                    ),
                    "status_code": 500
                }
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive"
        }
    )


@router.post(
    "/chat/{conversation_id}/messages/{message_id}/regenerate",
    response_model=ChatResponse,
    tags=["Chat"],
    summary="Edit a user message and regenerate the AI response"
)
@limiter.limit("10/minute")
def regenerate_chat_message(
    request: Request,
    conversation_id: str,
    message_id: int,
    chat_request: ChatRequest,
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

    try:

        answer = regenerate_response(
            message=chat_request.message,
            conversation_id=conversation_id,
            message_id=message_id,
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
        ) from error


@router.get(
    "/chat/{conversation_id}/history",
    response_model=ConversationHistoryResponse,
    tags=["Chat"],
    summary="Get conversation message history"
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