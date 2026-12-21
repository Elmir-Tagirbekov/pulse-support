from fastapi import APIRouter, Depends, HTTPException, status

from app.api.auth import get_current_user

from app.schemas.email_automation import (
    EmailAutomationRuleCreate,
    EmailAutomationRuleResponse,
    EmailAutomationRulesResponse
)

from app.services.email_automation_service import (
    email_automation_service
)


router = APIRouter(
    prefix="/email-automation",
    tags=["Email Automation"]
)


@router.get(
    "/rules",
    response_model=EmailAutomationRulesResponse,
    summary="Get email automation rules"
)
def get_rules(
    current_user: dict = Depends(get_current_user)
):

    rules = email_automation_service.get_rules(
        current_user["id"]
    )

    return EmailAutomationRulesResponse(
        rules=rules,
        total=len(rules)
    )


@router.put(
    "/rules",
    response_model=EmailAutomationRuleResponse,
    summary="Create or update an email automation rule"
)
def save_rule(
    rule_request: EmailAutomationRuleCreate,
    current_user: dict = Depends(get_current_user)
):

    return email_automation_service.save_rule(
        user_id=current_user["id"],
        email_address=str(rule_request.email_address),
        mode=rule_request.mode
    )


@router.delete(
    "/rules/{email_address}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an email automation rule"
)
def delete_rule(
    email_address: str,
    current_user: dict = Depends(get_current_user)
):

    deleted = email_automation_service.delete_rule(
        user_id=current_user["id"],
        email_address=email_address
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Automation rule not found"
        )

    return None