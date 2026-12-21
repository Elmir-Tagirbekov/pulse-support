from typing import Literal

from pydantic import BaseModel, EmailStr, Field


AutomationMode = Literal["manual", "approval", "automatic"]


class EmailAutomationRuleCreate(BaseModel):

    email_address: EmailStr = Field(
        description="Email address of the sender."
    )

    mode: AutomationMode = Field(
        description="Automation mode for this sender."
    )


class EmailAutomationRuleResponse(BaseModel):

    id: str

    email_address: EmailStr

    mode: AutomationMode

    created_at: str

    updated_at: str


class EmailAutomationRulesResponse(BaseModel):

    rules: list[EmailAutomationRuleResponse]

    total: int