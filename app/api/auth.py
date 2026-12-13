import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from slowapi import Limiter

from app.core.limiter import limiter
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from app.services.user_service import user_service
from app.core.security import (
    verify_password,
    create_access_token,
    decode_access_token
)


logger = logging.getLogger("audit")

router = APIRouter(prefix="/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
):

    if credentials is None:
        raise HTTPException(
            401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(credentials.credentials)

    if payload is None:
        raise HTTPException(
            401,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = user_service.get_user_by_id(payload["sub"])

    if user is None:
        raise HTTPException(
            401,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=201,
    summary="Register a new user"
)
@limiter.limit("5/minute")
def register(request: Request, user_request: UserRegister):

    user = user_service.create_user(
        email=user_request.email,
        password=user_request.password
    )

    if user is None:

        logger.warning(
            "event=registration_failed reason=account_exists ip=%s",
            request.client.host if request.client else "unknown"
        )

        raise HTTPException(
            409,
            detail="An account with this email already exists"
        )

    logger.info(
        "event=registration_success user_id=%s",
        user["id"]
    )

    access_token = create_access_token(user["id"])

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"]
        )
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate a user"
)
@limiter.limit("5/minute")
def login(request: Request, user_request: UserLogin):

    user = user_service.get_user_by_email(user_request.email)

    if (
        user is None
        or not verify_password(
            user_request.password,
            user["password_hash"]
        )
    ):

        logger.warning(
            "event=login_failed ip=%s",
            request.client.host if request.client else "unknown"
        )

        raise HTTPException(
            401,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    logger.info(
        "event=login_success user_id=%s",
        user["id"]
    )

    access_token = create_access_token(user["id"])

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"]
        )
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user"
)
def get_me(
    current_user: dict = Depends(get_current_user)
):

    return UserResponse(
        id=current_user["id"],
        email=current_user["email"]
    )