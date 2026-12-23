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
from app.services.approval_queue_service import (
    ApprovalQueueError,
    approval_queue_service,
)
from app.services.gmail_send_service import (
    GmailSendError,
    gmail_send_service,
)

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
    current_user: dict = Depends(get_current_user),
):
    try:
        return approval_queue_service.create_draft(
            user_id=current_user["id"],
            gmail_message_id=payload.gmail_message_id,
            gmail_thread_id=payload.gmail_thread_id,
            recipient=str(payload.recipient),
            subject=payload.subject,
            draft_body=payload.draft_body,
        )
    except ApprovalQueueError as exc:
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
    current_user: dict = Depends(get_current_user),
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

    user_id = current_user["id"]

    items = approval_queue_service.get_items(
        user_id=user_id,
        status=queue_status,
        limit=limit,
        offset=offset,
    )

    total = approval_queue_service.get_items_count(
        user_id=user_id,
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
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=current_user["id"],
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
    item_id: str,
    payload: ApprovalQueueUpdate,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    existing_item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=user_id,
    )

    if existing_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    try:
        item = approval_queue_service.update_draft(
            item_id=item_id,
            user_id=user_id,
            draft_body=payload.draft_body,
        )
    except ApprovalQueueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approval queue item cannot be edited in its current state.",
        )

    return item


@router.post(
    "/{item_id}/approve",
    response_model=ApprovalQueueItem,
    summary="Approve and send an email reply",
)
def approve_approval_queue_item(
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    existing_item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=user_id,
    )

    if existing_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    # Only pending drafts can be approved.
    approved_item = approval_queue_service.approve_item(
        item_id=item_id,
        user_id=user_id,
    )

    if approved_item is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email has already been approved, rejected, or processed.",
        )

    # Atomically claim the approved item for sending.
    sending_item = approval_queue_service.mark_sending(
        item_id=item_id,
        user_id=user_id,
    )

    if sending_item is None:
        logger.error(
            "Could not transition approved email to sending. user_id=%s item_id=%s",
            user_id,
            item_id,
        )

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The email could not be prepared for sending.",
        )

    try:
        # Gmail credentials are loaded for this authenticated user.
        send_result = gmail_send_service.send_email(
            user_id=user_id,
            recipient=sending_item["recipient"],
            subject=sending_item["subject"],
            body=sending_item["draft_body"],
        )

        sent_item = approval_queue_service.mark_sent(
            item_id=item_id,
            user_id=user_id,
            gmail_sent_message_id=send_result.get("message_id"),
        )

        if sent_item is None:
            logger.error(
                "Email was sent but queue status could not be updated. "
                "user_id=%s item_id=%s",
                user_id,
                item_id,
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "Gmail sent the email, but the approval queue "
                    "could not update its status."
                ),
            )

        return sent_item

    except GmailSendError as exc:
        approval_queue_service.mark_failed(
            item_id=item_id,
            user_id=user_id,
            error_message=str(exc),
        )

        logger.warning(
            "Approval queue email sending failed. user_id=%s item_id=%s status=%s",
            user_id,
            item_id,
            exc.status_code,
        )

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc

    except HTTPException:
        raise

    except Exception as exc:
        logger.exception(
            "Unexpected approval queue sending error. user_id=%s item_id=%s",
            user_id,
            item_id,
        )

        approval_queue_service.mark_failed(
            item_id=item_id,
            user_id=user_id,
            error_message="Unexpected error while sending email.",
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while sending the email.",
        ) from exc


@router.post(
    "/{item_id}/reject",
    response_model=ApprovalQueueItem,
    summary="Reject an email reply draft",
)
def reject_approval_queue_item(
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    existing_item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=user_id,
    )

    if existing_item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    item = approval_queue_service.reject_item(
        item_id=item_id,
        user_id=user_id,
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Approval queue item cannot be rejected in its current state.",
        )

    return item


@router.get(
    "/{item_id}/history",
    response_model=ApprovalQueueHistoryResponse,
    summary="Get approval queue item history",
)
def get_approval_queue_history(
    item_id: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    item = approval_queue_service.get_item(
        item_id=item_id,
        user_id=user_id,
    )

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval queue item not found.",
        )

    history = approval_queue_service.get_history(
        item_id=item_id,
        user_id=user_id,
    )

    return {"history": history}