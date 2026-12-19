import logging

from datetime import datetime

import requests

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google.auth.exceptions import RefreshError

from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.api.auth import get_current_user
from app.core.config import settings
from app.core.limiter import limiter
from app.services.gmail_service import gmail_service


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/gmail",
    tags=["Gmail Integration"]
)


GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

FRONTEND_URL = "http://localhost:5173"

GOOGLE_TOKEN_REVOKE_URL = (
    "https://oauth2.googleapis.com/revoke"
)


# --------------------------------------------------
# GOOGLE OAUTH CONFIGURATION
# --------------------------------------------------

def create_google_flow(state: str | None = None) -> Flow:

    if (
        not settings.GOOGLE_CLIENT_ID
        or not settings.GOOGLE_CLIENT_SECRET
        or not settings.GOOGLE_REDIRECT_URI
    ):
        raise RuntimeError(
            "Google OAuth credentials are not configured."
        )

    client_config = {
        "web": {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [
                settings.GOOGLE_REDIRECT_URI
            ]
        }
    }

    flow = Flow.from_client_config(
        client_config,
        scopes=GMAIL_SCOPES,
        state=state
    )

    flow.redirect_uri = settings.GOOGLE_REDIRECT_URI

    return flow


# --------------------------------------------------
# CREDENTIALS MANAGEMENT
# --------------------------------------------------

def credentials_to_dict(credentials) -> dict:

    return {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "scopes": list(credentials.scopes or []),
        "expiry": (
            credentials.expiry.isoformat()
            if credentials.expiry
            else None
        )
    }


def restore_credentials(credentials_data: dict) -> Credentials:

    if not isinstance(credentials_data, dict):
        raise ValueError("Invalid credentials data.")

    expiry = credentials_data.get("expiry")

    if expiry:
        expiry = datetime.fromisoformat(expiry)

    return Credentials(
        token=credentials_data.get("token"),
        refresh_token=credentials_data.get("refresh_token"),
        token_uri=credentials_data.get("token_uri"),
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=credentials_data.get("scopes"),
        expiry=expiry
    )


def get_valid_credentials(user_id: str) -> Credentials:

    connection = gmail_service.get_connection(user_id)

    if connection is None:
        raise HTTPException(
            status_code=404,
            detail="Gmail account is not connected."
        )

    try:

        credentials = restore_credentials(
            connection["credentials"]
        )

        if credentials.expired:

            if not credentials.refresh_token:
                raise HTTPException(
                    status_code=401,
                    detail="Gmail authorization has expired. Reconnect Gmail."
                )

            credentials.refresh(
                GoogleRequest()
            )

            gmail_service.save_connection(
                user_id=user_id,
                google_email=connection["google_email"],
                credentials=credentials_to_dict(credentials)
            )

        if not credentials.valid:
            raise HTTPException(
                status_code=401,
                detail="Gmail authorization is invalid. Reconnect Gmail."
            )

        return credentials

    except HTTPException:
        raise

    except (RefreshError, GoogleAuthError, ValueError, TypeError):

        logger.warning(
            "event=gmail_credentials_refresh_failed user_id=%s",
            user_id
        )

        raise HTTPException(
            status_code=401,
            detail="Could not refresh Gmail authorization. Reconnect Gmail."
        )


# --------------------------------------------------
# CONNECT GMAIL
# --------------------------------------------------

@router.get(
    "/connect",
    summary="Start Gmail OAuth connection"
)
@limiter.limit("5/minute")
def connect_gmail(
    request: Request,
    current_user: dict = Depends(get_current_user)
):

    try:

        state = gmail_service.create_oauth_state(
            current_user["id"]
        )

        flow = create_google_flow(state)

        authorization_url, _ = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )

        logger.info(
            "event=gmail_oauth_started user_id=%s",
            current_user["id"]
        )

        return RedirectResponse(
            authorization_url,
            status_code=302
        )

    except (RuntimeError, ValueError):

        logger.error(
            "event=gmail_oauth_configuration_error user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=503,
            detail="Gmail integration is not configured."
        )


# --------------------------------------------------
# GOOGLE OAUTH CALLBACK
# --------------------------------------------------

@router.get(
    "/callback",
    summary="Handle Google OAuth callback"
)
@limiter.limit("10/minute")
def gmail_callback(
    request: Request,
    state: str | None = None,
    code: str | None = None,
    error: str | None = None
):

    if not state:
        raise HTTPException(
            status_code=400,
            detail="Missing OAuth state."
        )

    user_id = gmail_service.consume_oauth_state(state)

    if user_id is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid, expired, or already used OAuth state."
        )

    if error:

        logger.warning(
            "event=gmail_oauth_denied user_id=%s",
            user_id
        )

        return RedirectResponse(
            f"{FRONTEND_URL}/?gmail=denied",
            status_code=303
        )

    if not code:
        raise HTTPException(
            status_code=400,
            detail="Missing authorization code."
        )

    try:

        flow = create_google_flow()

        flow.fetch_token(
            code=code
        )

        credentials = flow.credentials

        gmail_client = build(
            "gmail",
            "v1",
            credentials=credentials,
            cache_discovery=False
        )

        profile = gmail_client.users().getProfile(
            userId="me"
        ).execute()

        google_email = profile.get("emailAddress")

        if not google_email:
            raise RuntimeError(
                "Google did not return an email address."
            )

        gmail_service.save_connection(
            user_id=user_id,
            google_email=google_email,
            credentials=credentials_to_dict(credentials)
        )

        logger.info(
            "event=gmail_connected user_id=%s",
            user_id
        )

        return RedirectResponse(
            f"{FRONTEND_URL}/?gmail=connected",
            status_code=303
        )

    except HTTPException:
        raise

    except (
        ValueError,
        RuntimeError,
        HttpError,
        GoogleAuthError,
        requests.RequestException,
        OSError
    ):

        logger.error(
            "event=gmail_oauth_callback_failed user_id=%s",
            user_id
        )

        raise HTTPException(
            status_code=400,
            detail="Could not complete Gmail authorization."
        )


# --------------------------------------------------
# GMAIL CONNECTION STATUS
# --------------------------------------------------

@router.get(
    "/status",
    summary="Get Gmail connection status"
)
def gmail_status(
    current_user: dict = Depends(get_current_user)
):

    connection = gmail_service.get_connection(
        current_user["id"]
    )

    if connection is None:
        return {
            "connected": False,
            "email": None
        }

    return {
        "connected": True,
        "email": connection["google_email"]
    }


# --------------------------------------------------
# DISCONNECT GMAIL
# --------------------------------------------------

@router.delete(
    "/disconnect",
    summary="Disconnect Gmail account"
)
def disconnect_gmail(
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    connection = gmail_service.get_connection(user_id)

    if connection is None:
        return {
            "connected": False,
            "message": "No Gmail account was connected."
        }

    credentials_data = connection["credentials"]

    token = (
        credentials_data.get("refresh_token")
        or credentials_data.get("token")
    )

    revocation_succeeded = False

    if token:

        try:

            response = requests.post(
                GOOGLE_TOKEN_REVOKE_URL,
                params={"token": token},
                timeout=10
            )

            revocation_succeeded = response.ok

        except requests.RequestException:

            logger.warning(
                "event=gmail_token_revocation_failed user_id=%s",
                user_id
            )

    # Always remove local credentials.
    gmail_service.delete_connection(user_id)

    logger.info(
        "event=gmail_disconnected user_id=%s token_revoked=%s",
        user_id,
        revocation_succeeded
    )

    return {
        "connected": False,
        "message": "Gmail account disconnected successfully."
    }