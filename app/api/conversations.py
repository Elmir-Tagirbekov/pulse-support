from fastapi import APIRouter, Query, HTTPException, Response, status

from app.schemas.chat import (
    ConversationListResponse,
    ConversationSummaryResponse,
    ConversationDetailResponse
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


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse
)
def get_conversation(conversation_id: str):

    conversation = conversation_service.get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return ConversationDetailResponse(**conversation)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_conversation(conversation_id: str):

    deleted = conversation_service.delete_conversation(
        conversation_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)