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


@router.post("/chat", response_model=ChatResponse)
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
    response_model=ConversationHistoryResponse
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