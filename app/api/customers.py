import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import EmailStr

from app.api.auth import get_current_user

from app.services.customer_service import (
    customer_service,
    GmailTemporarilyUnavailable
)

from app.schemas.customers import (
    CustomerListResponse,
    CustomerDetailResponse
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/customers",
    tags=["Customers"]
)


@router.get(
    "",
    response_model=CustomerListResponse,
    summary="List Gmail customers"
)
def get_customers(
    search: str | None = Query(default=None, max_length=254),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user)
):

    try:

        return customer_service.list_customers(
            user_id=current_user["id"],
            search=search,
            limit=limit,
            offset=offset
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except GmailTemporarilyUnavailable:

        logger.warning(
            "event=customers_gmail_temporarily_unavailable "
            "user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Gmail is temporarily unavailable. "
                "Please try again later."
            )
        )

    except Exception:

        logger.exception(
            "event=customers_list_failed user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve customers."
        )


@router.get(
    "/{customer_email}",
    response_model=CustomerDetailResponse,
    summary="Get customer profile and email history"
)
def get_customer(
    customer_email: EmailStr,
    current_user: dict = Depends(get_current_user)
):

    try:

        customer = customer_service.get_customer(
            user_id=current_user["id"],
            customer_email=str(customer_email)
        )

        if customer is None:

            raise HTTPException(
                status_code=404,
                detail="Customer not found."
            )

        return customer

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except GmailTemporarilyUnavailable:

        logger.warning(
            "event=customer_detail_gmail_unavailable "
            "user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Gmail is temporarily unavailable. "
                "Please try again later."
            )
        )

    except Exception:

        logger.exception(
            "event=customer_detail_failed user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=500,
            detail="Could not retrieve customer."
        )