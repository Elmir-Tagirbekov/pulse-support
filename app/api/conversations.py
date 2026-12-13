from fastapi import APIRouter, Query, Path, HTTPException, Response, status

from app.schemas.chat import (
    ConversationListResponse,
    ConversationSummaryResponse,
    ConversationDetailResponse
)

from app.services.conversation_service import conversation_service


router = APIRouter()


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    tags=["Conversations"],
    summary="List all conversations",
    description="""
Retrieve a paginated list of stored conversations.

Results include conversation IDs, creation dates, update dates,
and total message counts.

Use `limit` and `offset` to navigate through the results.
""",
    responses={
        200: {
            "description": "Conversations retrieved successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "conversations": [
                            {
                                "id": "123e4567-e89b-12d3-a456-426614174000",
                                "created_at": "2026-12-13T10:00:00",
                                "updated_at": "2026-12-13T10:30:00",
                                "total_messages": 4
                            }
                        ],
                        "total": 1,
                        "limit": 10,
                        "offset": 0
                    }
                }
            }
        }
    }
)
def get_conversations(
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="Maximum number of conversations to return (1–100)."
    ),
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of conversations to skip."
    )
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
    response_model=ConversationDetailResponse,
    tags=["Conversations"],
    summary="Get conversation details",
    description="""
Retrieve detailed information about a specific conversation,
including all stored messages.

Returns HTTP 404 if the conversation does not exist.
""",
    responses={
        200: {
            "description": "Conversation details retrieved successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "id": "123e4567-e89b-12d3-a456-426614174000",
                        "created_at": "2026-12-13T10:00:00",
                        "updated_at": "2026-12-13T10:30:00",
                        "messages": [
                            {
                                "role": "user",
                                "content": "Hello!"
                            },
                            {
                                "role": "assistant",
                                "content": "Hello! How can I help?"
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
def get_conversation(
    conversation_id: str = Path(
        description="Unique identifier of the conversation."
    )
):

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
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Conversations"],
    summary="Delete a conversation",
    description="""
Permanently delete a conversation and all its associated messages.

Returns HTTP 204 when deletion succeeds.

Returns HTTP 404 if the conversation does not exist.
""",
    responses={
        204: {
            "description": "Conversation successfully deleted. No response body."
        },
        404: {
            "description": "Conversation not found."
        }
    }
)
def delete_conversation(
    conversation_id: str = Path(
        description="Unique identifier of the conversation to delete."
    )
):

    deleted = conversation_service.delete_conversation(
        conversation_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)