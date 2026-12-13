from uuid import uuid4

from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai_service import (
    generate_response,
    AIServiceError
)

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
            status_code=503,
            detail=str(error)
        )