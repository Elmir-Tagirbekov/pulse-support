from typing import Literal

from fastapi import (
    APIRouter,
    Query,
    Path,
    HTTPException,
    Response,
    status,
    Depends
)

from app.schemas.chat import (
    ConversationListResponse,
    ConversationSummaryResponse,
    ConversationDetailResponse,
    ConversationRenameRequest
)

from app.api.auth import get_current_user

from app.services.conversation_service import conversation_service


router = APIRouter()


@router.get(
    "/conversations",
    response_model=ConversationListResponse,
    tags=["Conversations"],
    summary="List user's conversations",
    description="""
Retrieve a paginated list of conversations belonging
to the authenticated user.

Supports searching by conversation title,
conversation ID, and message content.

JWT authentication is required.
""",
    responses={
        200: {
            "description": "Conversations retrieved successfully."
        },
        401: {
            "description": "Authentication required or token is invalid."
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
    ),
    search: str | None = Query(
        default=None,
        max_length=200,
        description=(
            "Search by conversation title, ID, or message content."
        )
    ),
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    search = search.strip() if search else None

    conversations = conversation_service.get_conversations(
        user_id=user_id,
        limit=limit,
        offset=offset,
        search=search
    )

    total = conversation_service.get_conversations_count(
        user_id=user_id,
        search=search
    )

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
    "/conversations/stats",
    tags=["Conversations"],
    summary="Get dashboard statistics",
    description="""
Retrieve dashboard statistics for the authenticated user.

Includes total conversations, total messages,
conversations created today, active conversations,
and activity over the last seven days.

JWT authentication is required.
""",
    responses={
        200: {
            "description": "Dashboard statistics retrieved successfully."
        },
        401: {
            "description": "Authentication required or token is invalid."
        }
    }
)
def get_conversation_stats(
    period: int = Query(
        default=7,
        description="Analytics period in days: 7, 30, or 90."
    ),
    current_user: dict = Depends(get_current_user)
):
    if period not in (7, 30, 90):
        raise HTTPException(
            status_code=422,
            detail="Period must be 7, 30, or 90."
        )

    return conversation_service.get_dashboard_stats(
        user_id=current_user["id"],
        period_days=period
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationDetailResponse,
    tags=["Conversations"],
    summary="Get conversation details",
    description="""
Retrieve detailed information about a conversation,
including its title and all stored messages.

Users can only access their own conversations.

JWT authentication is required.
""",
    responses={
        200: {
            "description": "Conversation details retrieved successfully."
        },
        401: {
            "description": "Authentication required or token is invalid."
        },
        404: {
            "description": "Conversation not found."
        }
    }
)
def get_conversation(
    conversation_id: str = Path(
        description="Unique identifier of the conversation."
    ),
    current_user: dict = Depends(get_current_user)
):

    conversation = conversation_service.get_conversation(
        conversation_id=conversation_id,
        user_id=current_user["id"]
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return ConversationDetailResponse(**conversation)


@router.patch(
    "/conversations/{conversation_id}",
    tags=["Conversations"],
    summary="Rename a conversation",
    description="""
Update the title of an existing conversation.

Users can only rename their own conversations.

The title must contain between 1 and 60 characters.

JWT authentication is required.
""",
    responses={
        200: {
            "description": "Conversation successfully renamed."
        },
        401: {
            "description": "Authentication required or token is invalid."
        },
        404: {
            "description": "Conversation not found."
        },
        422: {
            "description": "Invalid conversation title."
        }
    }
)
def rename_conversation(
    request: ConversationRenameRequest,
    conversation_id: str = Path(
        description="Unique identifier of the conversation to rename."
    ),
    current_user: dict = Depends(get_current_user)
):

    title = " ".join(request.title.split())

    renamed = conversation_service.rename_conversation(
        conversation_id=conversation_id,
        user_id=current_user["id"],
        title=title
    )

    if not renamed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    return {
        "id": conversation_id,
        "title": title
    }


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Conversations"],
    summary="Delete a conversation",
    description="""
Permanently delete a conversation and all its associated messages.

Users can only delete their own conversations.

JWT authentication is required.
""",
    responses={
        204: {
            "description": "Conversation successfully deleted."
        },
        401: {
            "description": "Authentication required or token is invalid."
        },
        404: {
            "description": "Conversation not found."
        }
    }
)
def delete_conversation(
    conversation_id: str = Path(
        description="Unique identifier of the conversation to delete."
    ),
    current_user: dict = Depends(get_current_user)
):

    deleted = conversation_service.delete_conversation(
        conversation_id=conversation_id,
        user_id=current_user["id"]
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )