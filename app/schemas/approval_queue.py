from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


ApprovalStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "sending",
    "sent",
    "failed",
]


class ApprovalQueueCreate(BaseModel):
    gmail_message_id: str = Field(min_length=1, max_length=255)
    gmail_thread_id: str | None = Field(default=None, max_length=255)
    recipient: str = Field(min_length=3, max_length=320)
    subject: str = Field(min_length=1, max_length=998)
    draft_body: str = Field(min_length=1, max_length=100_000)


class ApprovalQueueUpdate(BaseModel):
    draft_body: str = Field(min_length=1, max_length=100_000)


class ApprovalQueueItem(BaseModel):
    id: str
    gmail_message_id: str
    gmail_thread_id: str | None
    recipient: str
    subject: str
    draft_body: str
    status: ApprovalStatus
    created_at: datetime
    updated_at: datetime


class ApprovalQueueListResponse(BaseModel):
    items: list[ApprovalQueueItem]
    total: int
    limit: int
    offset: int


class ApprovalQueueHistoryItem(BaseModel):
    id: str
    queue_item_id: str
    action: str
    details: dict
    created_at: datetime


class ApprovalQueueHistoryResponse(BaseModel):
    history: list[ApprovalQueueHistoryItem]