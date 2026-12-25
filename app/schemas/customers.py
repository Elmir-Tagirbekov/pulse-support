from pydantic import BaseModel, EmailStr


class CustomerSummary(BaseModel):
    email: EmailStr
    name: str | None = None
    last_contact_at: str | None = None
    total_received: int = 0
    total_sent: int = 0
    latest_subject: str | None = None
    latest_snippet: str | None = None


class CustomerListResponse(BaseModel):
    customers: list[CustomerSummary]
    total: int


class CustomerHistoryItem(BaseModel):
    message_id: str
    thread_id: str | None = None
    direction: str
    sender: str | None = None
    recipient: str | None = None
    subject: str | None = None
    date: str | None = None
    snippet: str | None = None


class CustomerDetailResponse(CustomerSummary):
    history: list[CustomerHistoryItem] = []