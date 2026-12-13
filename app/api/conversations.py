from fastapi import APIRouter, Query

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
def get_conversations(
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0)
):

    conversations = conversation_service.get_conversations(
        limit=limit,
        offset=offset
    )

    total = conversation_service.get_conversations_count()

    return ConversationListResponse(
        conversations=[
            ConversationSummaryResponse(**conversation)
            for conversation in conversations
        ],
        total=total,
        limit=limit,
        offset=offset
    )