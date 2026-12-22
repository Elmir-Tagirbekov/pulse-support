from pydantic import BaseModel, EmailStr, Field


class GmailSendRequest(BaseModel):

    recipient: EmailStr = Field(
        description="Recipient email address."
    )

    subject: str = Field(
        min_length=1,
        max_length=998,
        description="Email subject."
    )

    body: str = Field(
        min_length=1,
        max_length=100_000,
        description="Plain text email body."
    )

    html_body: str | None = Field(
        default=None,
        max_length=100_000,
        description="Optional HTML email body."
    )


class GmailSendResponse(BaseModel):

    success: bool

    message_id: str | None = None

    thread_id: str | None = None