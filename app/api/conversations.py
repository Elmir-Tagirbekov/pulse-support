from fastapi import APIRouter

from app.schemas.chat import (
    ConversationListResponse,
    ConversationSummaryResponse
)

from app.services.conversation_service import conversation_service


router = APIRouter()


@router.get(
    "/conversations",
    response_model=ConversationListResponse
)
def get_conversations():

    conversations = conversation_service.get_conversations()

    return ConversationListResponse(
        conversations=[
            ConversationSummaryResponse(**conversation)
            for conversation in conversations
        ],
        total=len(conversations)
    )