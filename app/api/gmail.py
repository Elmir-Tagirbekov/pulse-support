import base64
import logging
import requests

from app.services.email_analysis_service import (
    email_analysis_service
)
from app.agents.email_analyzer import EmailAnalyzerError

from datetime import datetime
from html.parser import HTMLParser

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse

from google.auth.exceptions import GoogleAuthError, RefreshError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials

from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from app.api.auth import get_current_user
from app.core.config import settings
from app.core.limiter import limiter
from app.services.gmail_service import gmail_service

from app.schemas.gmail import (
    GmailSendRequest,
    GmailSendResponse
)

from app.services.gmail_send_service import (
    gmail_send_service,
    GmailSendError
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/gmail",
    tags=["Gmail Integration"]
)


GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

FRONTEND_URL = "http://localhost:5173"

GOOGLE_TOKEN_REVOKE_URL = (
    "https://oauth2.googleapis.com/revoke"
)


# --------------------------------------------------
# HTML TEXT EXTRACTION
# --------------------------------------------------

class EmailHTMLParser(HTMLParser):

    BLOCKED_TAGS = {
        "script",
        "style",
        "head",
        "iframe",
        "object"
    }

    def __init__(self):
        super().__init__()

        self.text_parts = []
        self.blocked_depth = 0

    def handle_starttag(self, tag, attrs):

        if tag in self.BLOCKED_TAGS:
            self.blocked_depth += 1

        elif tag in {"p", "div", "br", "tr"}:
            self.text_parts.append("\n")

    def handle_endtag(self, tag):

        if tag in self.BLOCKED_TAGS:
            self.blocked_depth = max(
                0,
                self.blocked_depth - 1
            )

        elif tag in {"p", "div", "br", "tr"}:
            self.text_parts.append("\n")

    def handle_data(self, data):

        if not self.blocked_depth:
            self.text_parts.append(data)

    def get_text(self):

        return "\n".join(
            line.strip()
            for line in "".join(
                self.text_parts
            ).splitlines()
            if line.strip()
        )


# --------------------------------------------------
# GOOGLE OAUTH CONFIGURATION
# --------------------------------------------------

def create_google_flow(
    state: str | None = None,
    code_verifier: str | None = None
) -> Flow:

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
        state=state,
        code_verifier=code_verifier,
        autogenerate_code_verifier=code_verifier is None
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


def restore_credentials(
    credentials_data: dict
) -> Credentials:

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


def get_valid_credentials(
    user_id: str
) -> Credentials:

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
                    detail=(
                        "Gmail authorization has expired. "
                        "Reconnect Gmail."
                    )
                )

            credentials.refresh(
                GoogleRequest()
            )

            gmail_service.save_connection(
                user_id=user_id,
                google_email=connection["google_email"],
                credentials=credentials_to_dict(
                    credentials
                )
            )

        if not credentials.valid:
            raise HTTPException(
                status_code=401,
                detail=(
                    "Gmail authorization is invalid. "
                    "Reconnect Gmail."
                )
            )

        return credentials

    except HTTPException:
        raise

    except (
        RefreshError,
        GoogleAuthError,
        ValueError,
        TypeError
    ):

        logger.warning(
            "event=gmail_credentials_refresh_failed user_id=%s",
            user_id
        )

        raise HTTPException(
            status_code=401,
            detail=(
                "Could not refresh Gmail authorization. "
                "Reconnect Gmail."
            )
        )


# --------------------------------------------------
# GMAIL CLIENT
# --------------------------------------------------

def get_gmail_client(user_id: str):

    credentials = get_valid_credentials(user_id)

    try:

        return build(
            "gmail",
            "v1",
            credentials=credentials,
            cache_discovery=False
        )

    except GoogleAuthError:

        logger.exception(
            "event=gmail_client_creation_failed user_id=%s",
            user_id
        )

        raise HTTPException(
            status_code=502,
            detail="Could not initialize Gmail API."
        )


# --------------------------------------------------
# GMAIL API ERROR HANDLING
# --------------------------------------------------

def handle_gmail_error(
    error: HttpError
):

    status_code = getattr(
        error.resp,
        "status",
        500
    )

    logger.error(
        "event=gmail_api_error status=%s",
        status_code
    )

    if status_code == 401:

        raise HTTPException(
            status_code=401,
            detail="Gmail authorization expired. Reconnect Gmail."
        )

    if status_code == 403:

        raise HTTPException(
            status_code=403,
            detail="Gmail API access was denied."
        )

    if status_code == 404:

        raise HTTPException(
            status_code=404,
            detail="Email not found."
        )

    if status_code == 429:

        raise HTTPException(
            status_code=429,
            detail="Gmail API rate limit exceeded."
        )

    raise HTTPException(
        status_code=502,
        detail="Gmail API request failed."
    )


# --------------------------------------------------
# EMAIL DATA HELPERS
# --------------------------------------------------

def decode_email_body(
    encoded_body: str
) -> str:

    try:

        decoded = base64.urlsafe_b64decode(
            encoded_body + "=" * (
                (4 - len(encoded_body) % 4) % 4
            )
        )

        return decoded.decode(
            "utf-8",
            errors="replace"
        )

    except (ValueError, TypeError):

        return ""


def extract_headers(
    payload: dict
) -> dict:

    headers = {}

    for header in payload.get("headers", []):

        name = header.get("name", "").lower()

        if name in {
            "from",
            "to",
            "cc",
            "subject",
            "date",
            "auto-submitted",
            "precedence",
            "list-unsubscribe",
            "x-auto-response-suppress"
        }:

            headers[name] = header.get("value", "")

    return headers


def extract_email_body(
    payload: dict
) -> str:

    plain_text_parts = []
    html_parts = []

    def walk(part):

        mime_type = part.get("mimeType", "")

        body = part.get("body", {})
        data = body.get("data")

        if data:

            decoded = decode_email_body(data)

            if mime_type == "text/plain":
                plain_text_parts.append(decoded)

            elif mime_type == "text/html":
                html_parts.append(decoded)

        for child in part.get("parts", []):
            walk(child)

    walk(payload)

    if plain_text_parts:

        return "\n".join(plain_text_parts).strip()

    if html_parts:

        parser = EmailHTMLParser()

        for html in html_parts:
            parser.feed(html)

        return parser.get_text()

    return ""


def format_email_metadata(
    message: dict
) -> dict:

    payload = message.get("payload", {})

    headers = extract_headers(payload)

    return {
        "id": message.get("id"),
        "thread_id": message.get("threadId"),
        "from": headers.get("from"),
        "to": headers.get("to"),
        "cc": headers.get("cc"),
        "subject": headers.get("subject"),
        "date": headers.get("date"),
        "auto_submitted": headers.get("auto-submitted"),
        "precedence": headers.get("precedence"),
        "list_unsubscribe": headers.get("list-unsubscribe"),
        "x_auto_response_suppress": headers.get("x-auto-response-suppress"),
        "snippet": message.get("snippet", ""),
        "labels": message.get("labelIds", []),
        "internal_date": message.get("internalDate")
    }


# --------------------------------------------------
# CONNECT GMAIL
# --------------------------------------------------

@router.get(
    "/connect/url",
    summary="Get Gmail OAuth authorization URL"
)
@limiter.limit("5/minute")
def get_gmail_authorization_url(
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

        if not gmail_service.save_oauth_code_verifier(
            state,
            flow.code_verifier
        ):
            raise RuntimeError(
                "Could not save Gmail OAuth code verifier."
            )

        logger.info(
            "event=gmail_oauth_url_created user_id=%s",
            current_user["id"]
        )

        return {
            "authorization_url": authorization_url
        }

    except (RuntimeError, ValueError):

        logger.exception(
            "event=gmail_oauth_configuration_error user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=503,
            detail="Gmail integration is not configured."
        )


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

        if not gmail_service.save_oauth_code_verifier(
            state,
            flow.code_verifier
        ):
            raise RuntimeError(
                "Could not save Gmail OAuth code verifier."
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

        logger.exception(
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

    oauth_data = gmail_service.consume_oauth_state_with_verifier(
        state
    )

    if oauth_data is None:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid, expired, or already used OAuth state."
            )
        )

    user_id, code_verifier = oauth_data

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

        flow = create_google_flow(
            state=state,
            code_verifier=code_verifier
        )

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
            credentials=credentials_to_dict(
                credentials
            )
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

        logger.exception(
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
# LIST GMAIL EMAILS
# --------------------------------------------------

@router.get(
    "/emails",
    summary="Get Gmail messages"
)
@limiter.limit("30/minute")
def get_gmail_emails(
    request: Request,
    q: str | None = Query(
        default=None,
        max_length=500,
        description="Gmail search query."
    ),
    max_results: int = Query(
        default=20,
        ge=1,
        le=50
    ),
    page_token: str | None = Query(
        default=None,
        max_length=2000
    ),
    current_user: dict = Depends(get_current_user)
):

    gmail_client = get_gmail_client(
        current_user["id"]
    )

    try:

        list_response = gmail_client.users().messages().list(
            userId="me",
            q=q,
            maxResults=max_results,
            pageToken=page_token
        ).execute()

        messages = []

        for message in list_response.get("messages", []):

            email = gmail_client.users().messages().get(
                userId="me",
                id=message["id"],
                format="metadata",
                metadataHeaders=[
                    "From",
                    "To",
                    "Cc",
                    "Subject",
                    "Date"
                ]
            ).execute()

            messages.append(
                format_email_metadata(email)
            )

        return {
            "emails": messages,
            "next_page_token": list_response.get(
                "nextPageToken"
            ),
            "result_size_estimate": list_response.get(
                "resultSizeEstimate",
                0
            )
        }

    except HttpError as error:

        handle_gmail_error(error)

    except requests.RequestException:

        logger.exception(
            "event=gmail_email_list_network_error user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=502,
            detail="Could not connect to Gmail."
        )


# --------------------------------------------------
# GET SINGLE GMAIL EMAIL
# --------------------------------------------------

@router.get(
    "/emails/{message_id}",
    summary="Get Gmail message details"
)
@limiter.limit("60/minute")
def get_gmail_email(
    request: Request,
    message_id: str,
    current_user: dict = Depends(get_current_user)
):

    if not message_id or len(message_id) > 200:
        raise HTTPException(
            status_code=400,
            detail="Invalid email ID."
        )

    gmail_client = get_gmail_client(
        current_user["id"]
    )

    try:

        message = gmail_client.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        email_data = format_email_metadata(message)

        email_data["body"] = extract_email_body(
            message.get("payload", {})
        )

        email_data["size_estimate"] = message.get(
            "sizeEstimate"
        )

        return email_data

    except HttpError as error:

        handle_gmail_error(error)

    except requests.RequestException:

        logger.exception(
            "event=gmail_email_detail_network_error user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=502,
            detail="Could not connect to Gmail."
        )


# --------------------------------------------------
# AI EMAIL ANALYSIS
# --------------------------------------------------

@router.post(
    "/emails/{message_id}/analyze",
    summary="Analyze Gmail email with AI"
)
@limiter.limit("20/minute")
def analyze_gmail_email(
    request: Request,
    message_id: str,
    current_user: dict = Depends(get_current_user)
):

    if not message_id or len(message_id) > 200:
        raise HTTPException(
            status_code=400,
            detail="Invalid email ID."
        )

    gmail_client = get_gmail_client(
        current_user["id"]
    )

    try:

        message = gmail_client.users().messages().get(
            userId="me",
            id=message_id,
            format="full"
        ).execute()

        email_data = format_email_metadata(message)

        subject = email_data.get("subject") or "(No subject)"

        body = extract_email_body(
            message.get("payload", {})
        )

        if not body.strip():
            raise HTTPException(
                status_code=422,
                detail="Email does not contain readable text."
            )

        analysis = email_analysis_service.analyze_email(
            subject=subject,
            body=body
        )

        logger.info(
            "event=gmail_email_analyzed user_id=%s",
            current_user["id"]
        )

        return {
            "email_id": message_id,
            "subject": subject,
            "analysis": analysis
        }

    except EmailAnalyzerError as error:

        logger.exception(
            "event=gmail_email_analysis_failed user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )

    except HttpError as error:

        handle_gmail_error(error)

    except requests.RequestException:

        logger.exception(
            "event=gmail_email_analysis_network_error user_id=%s",
            current_user["id"]
        )

        raise HTTPException(
            status_code=502,
            detail="Could not connect to Gmail."
        )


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
                data={"token": token},
                timeout=10
            )

            revocation_succeeded = response.ok

        except requests.RequestException:

            logger.warning(
                "event=gmail_token_revocation_failed user_id=%s",
                user_id
            )

    gmail_service.delete_connection(user_id)

    logger.info(
        "event=gmail_disconnected user_id=%s token_revoked=%s",
        user_id,
        revocation_succeeded
    )

    return {
        "connected": False,
        "token_revoked": revocation_succeeded,
        "message": (
            "Gmail disconnected. "
            "Local credentials have been deleted."
        )
    }


# --------------------------------------------------
# GMAIL PERMISSIONS
# --------------------------------------------------

@router.get(
    "/permissions",
    summary="Check Gmail OAuth permissions"
)
def gmail_permissions(
    current_user=Depends(get_current_user),
):
    """Check whether Gmail read and send permissions were granted."""

    credentials = get_valid_credentials(current_user["id"])

    if credentials is None:
        raise HTTPException(
            status_code=404,
            detail="Gmail account is not connected."
        )

    try:
        response = requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"access_token": credentials.token},
            timeout=10,
        )
        response.raise_for_status()

        granted_scopes = set(
            response.json().get("scope", "").split()
        )

    except requests.RequestException:
        logger.exception("Failed to verify Gmail OAuth permissions.")
        raise HTTPException(
            status_code=502,
            detail="Could not verify Gmail permissions with Google."
        )

    return {
        "connected": True,
        "can_read_email": (
            "https://www.googleapis.com/auth/gmail.readonly"
            in granted_scopes
        ),
        "can_send_email": (
            "https://www.googleapis.com/auth/gmail.send"
            in granted_scopes
        ),
    }


# --------------------------------------------------
# SEND GMAIL EMAIL
# --------------------------------------------------

@router.post(
    "/send",
    response_model=GmailSendResponse,
    summary="Send an email through Gmail"
)
@limiter.limit("10/minute")
def send_gmail_email(
    request: Request,
    email_data: GmailSendRequest,
    current_user: dict = Depends(get_current_user)
):
    try:
        result = gmail_send_service.send_email(
            user_id=current_user["id"],
            recipient=str(email_data.recipient),
            subject=email_data.subject,
            body=email_data.body,
            html_body=email_data.html_body
        )

        logger.info(
            "event=gmail_send_endpoint_success user_id=%s",
            current_user["id"]
        )

        return result

    except GmailSendError as error:
        logger.warning(
            "event=gmail_send_endpoint_failed user_id=%s status=%s",
            current_user["id"],
            error.status_code
        )

        raise HTTPException(
            status_code=error.status_code,
            detail=str(error)
        )