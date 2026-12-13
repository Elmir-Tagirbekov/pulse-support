from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai_service import (
    generate_response,
    AIServiceError
)

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):

    try:
        answer = generate_response(request.message)

        return ChatResponse(
            answer=answer,
            status="success"
        )

    except AIServiceError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )