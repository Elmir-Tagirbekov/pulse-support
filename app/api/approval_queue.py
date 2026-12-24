import logging
from email.utils import parseaddr

from fastapi import APIRouter, Depends, HTTPException, Query, status
from googleapiclient.errors import HttpError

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

    approved_item = approval_queue_service.approve_item(
        item_id=item_id,
        user_id=user_id,
    )

    if approved_item is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email has already been approved, rejected, or processed.",
        )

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
        # Import locally to avoid circular imports.
        from app.api.gmail import get_gmail_client

        # Retrieve the original Gmail message.
        gmail_client = get_gmail_client(user_id)

        original_message = (
            gmail_client.users()
            .messages()
            .get(
                userId="me",
                id=sending_item["gmail_message_id"],
                format="full",
            )
            .execute()
        )

        original_headers = {
            header["name"].lower(): header["value"]
            for header in original_message.get("payload", {}).get("headers", [])
        }

        original_message_id = original_headers.get("message-id")

        if not original_message_id:
            raise GmailSendError(
                "The original email does not contain a Message-ID header. "
                "A threaded reply cannot be sent.",
                status_code=422,
            )

        thread_id = sending_item.get("gmail_thread_id")

        if not thread_id:
            raise GmailSendError(
                "The original Gmail thread ID is missing. "
                "A threaded reply cannot be sent.",
                status_code=422,
            )

        # Reply to the original sender.
        original_sender = parseaddr(
            original_headers.get("from", "")
        )[1]

        if not original_sender:
            raise GmailSendError(
                "Could not determine the original email sender.",
                status_code=422,
            )

        # Build the References header according to the original conversation.
        references_parts = []

        existing_references = original_headers.get("references", "").strip()
        original_in_reply_to = original_headers.get(
            "in-reply-to", ""
        ).strip()

        if existing_references:
            references_parts.append(existing_references)
        elif original_in_reply_to:
            references_parts.append(original_in_reply_to)

        if original_message_id not in " ".join(references_parts):
            references_parts.append(original_message_id)

        references = " ".join(references_parts)

        # Use the original subject so Gmail can identify the conversation.
        original_subject = original_headers.get(
            "subject",
            sending_item["subject"],
        )

        reply_subject = original_subject

        if not reply_subject.lower().startswith("re:"):
            reply_subject = f"Re: {reply_subject}"

        # Send the response inside the original Gmail thread.
        send_result = gmail_send_service.send_reply(
            user_id=user_id,
            recipient=original_sender,
            subject=reply_subject,
            body=sending_item["draft_body"],
            thread_id=thread_id,
            in_reply_to=original_message_id,
            references=references,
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
                    "Gmail sent the reply, but the approval queue "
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

    except HttpError as exc:
        approval_queue_service.mark_failed(
            item_id=item_id,
            user_id=user_id,
            error_message="Could not retrieve the original Gmail message.",
        )

        error_status = getattr(exc.resp, "status", 502)

        logger.exception(
            "Could not retrieve original Gmail message. user_id=%s item_id=%s",
            user_id,
            item_id,
        )

        raise HTTPException(
            status_code=error_status,
            detail="Could not retrieve the original Gmail message.",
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