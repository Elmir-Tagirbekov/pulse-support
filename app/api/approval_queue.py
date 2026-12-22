import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth import get_current_user
from app.schemas.approval_queue import (
    ApprovalQueueCreate,
    ApprovalQueueHistoryResponse,
    ApprovalQueueItem,
    ApprovalQueueListResponse,
    ApprovalQueueUpdate,
)
from app.services.approval_queue_service import approval_queue_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/approval-queue",
    tags=["Approval Queue"],
)


@router.post(
    "",
    response_model=ApprovalQueueItem,
    status_code=status.HTTP_201_CREATED,
    summary="Add an AI reply draft to the approval queue",
)
def create_approval_draft(
    payload: ApprovalQueueCreate,
    current_user=Depends(get_current_user),
):
    try:
        return approval_queue_service.create_draft(
            user_id=current_user.id,
            gmail_message_id=payload.gmail_message_id,
            gmail_thread_id=payload.gmail_thread_id,
            recipient=payload.recipient,
            subject=payload.subject,
            draft_body=payload.draft_body,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Failed to create approval queue draft.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create approval queue draft.",
        ) from exc


@router.get(
    "",
    response_model=ApprovalQueueListResponse,
    summary="List approval queue items",
)
def list_approval_queue(
    queue_status: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
):
    allowed_statuses = {
        "pending",
        "approved",
        "rejected",
        "sending",
        "sent",
        "failed",
    }

    if queue_status is not None and queue_status not in allowed_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid approval queue status.",
        )

    items = approval_queue_service.get_items(
        user_id=current_user.id,
        status=queue_status,
        limit=limit,
        offset=offset,
    )

    total = approval_queue_service.get_items_count(
        user_id=current_user.id,
        status=queue_status,
    )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get(
    "/{item_id}",
    response_model=ApprovalQueueItem,
    summary="Get an approval queue item",
)
def get_approval_queue_item(
    item_id: int,
    current_user=Depends(get_current_user),
):
    item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=current_user.id,
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    return item


@router.patch(
    "/{item_id}",
    response_model=ApprovalQueueItem,
    summary="Update an approval queue draft",
)
def update_approval_queue_item(
    item_id: int,
    payload: ApprovalQueueUpdate,
    current_user=Depends(get_current_user),
):
    try:
        item = approval_queue_service.update_draft(
            item_id=item_id,
            user_id=current_user.id,
            draft_body=payload.draft_body,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    return item


@router.post(
    "/{item_id}/approve",
    response_model=ApprovalQueueItem,
    summary="Approve an email reply draft",
)
def approve_approval_queue_item(
    item_id: int,
    current_user=Depends(get_current_user),
):
    try:
        item = approval_queue_service.approve_item(
            item_id=item_id,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    return item


@router.post(
    "/{item_id}/reject",
    response_model=ApprovalQueueItem,
    summary="Reject an email reply draft",
)
def reject_approval_queue_item(
    item_id: int,
    current_user=Depends(get_current_user),
):
    try:
        item = approval_queue_service.reject_item(
            item_id=item_id,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    return item


@router.get(
    "/{item_id}/history",
    response_model=ApprovalQueueHistoryResponse,
    summary="Get approval queue item history",
)
def get_approval_queue_history(
    item_id: int,
    current_user=Depends(get_current_user),
):
    history = approval_queue_service.get_history(
        item_id=item_id,
        user_id=current_user.id,
    )

    if history is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    return {"history": history}