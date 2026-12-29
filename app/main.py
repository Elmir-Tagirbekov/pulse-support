import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.approval_queue import router as approval_queue_router
from app.api.email_automation import router as email_automation_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.api.gmail import router as gmail_router
from app.api.customers import router as customers_router
from app.api.documents import router as documents_router

from app.core.config import settings
from app.core.limiter import limiter
from app.core.logging_config import setup_logging
from app.core.middleware import RequestTrackingMiddleware

from app.services.conversation_service import conversation_service
from app.services.gmail_monitor_service import gmail_monitor_service


setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Pulse Support API started.")

    await gmail_monitor_service.start()

    try:
        yield

    finally:
        await gmail_monitor_service.stop()

        logger.info("Pulse Support API stopped.")


tags_metadata = [
    {
        "name": "Authentication",
        "description": (
            "User authentication and account management. "
            "Register, log in, and retrieve the current user."
        )
    },
    {
        "name": "Chat",
        "description": (
            "AI-powered customer support endpoints. "
            "Send messages and retrieve conversation history."
        )
    },
    {
        "name": "Conversations",
        "description": (
            "Manage customer conversations. "
            "Retrieve, inspect, rename, and delete conversations."
        )
    },
    {
        "name": "Gmail Integration",
        "description": (
            "Connect and manage Gmail accounts through Google OAuth. "
            "Check connection status and disconnect accounts."
        )
    },
    {
        "name": "Email Automation",
        "description": (
            "Configure email automation rules and approval modes."
        )
    },
    {
        "name": "Approval Queue",
        "description": (
            "Review, edit, approve, and reject AI-generated email drafts."
        )
    },
    {
        "name": "Customers",
        "description": (
            "View Gmail customers, customer profiles, "
            "and email communication history."
        )
    },
    {
        "name": "Documents",
        "description": (
            "Upload PDF, TXT, and DOCX documents "
            "and analyze their contents using AI."
        )
    },
    {
        "name": "System",
        "description": (
            "System endpoints for checking API availability "
            "and database connectivity."
        )
    }
]


app = FastAPI(
    title="Pulse Support API",
    description="""
# Pulse Support API

An AI-powered customer support backend built with FastAPI.

## Features

- AI-powered customer support using Google Gemini.
- User registration and JWT authentication.
- Secure password hashing with Argon2.
- Conversation history and SQLite persistence.
- Conversation management and pagination.
- Gmail integration through Google OAuth 2.0.
- Encrypted Gmail credential storage.
- AI-powered email analysis.
- Manual Gmail email sending.
- Email automation rules.
- Background Gmail inbox monitoring.
- Automatic AI draft creation for approval-mode senders.
- Approval Queue for AI-generated email drafts.
- Audit history for approval decisions.
- Customer profiles and Gmail communication history.
- Customer search and email statistics.
- Request tracking with unique Request IDs.
- Application logging and error handling.
- Database health monitoring.
- Rate limiting for sensitive API endpoints.
- CORS configuration for frontend integration.
- HTTP security headers.

## API Categories

- **Authentication:** Register, log in, and manage user identity.
- **Chat:** Send messages and retrieve chat history.
- **Conversations:** Manage stored conversations.
- **Gmail Integration:** Connect and manage Gmail accounts.
- **Email Automation:** Configure email automation rules.
- **Approval Queue:** Review and manage AI-generated drafts.
- **Customers:** View customers and their email history.
- **System:** Check API and database health.

All responses use JSON unless the endpoint returns an empty response.
""",
    version="0.1.0",
    openapi_tags=tags_metadata,
    lifespan=lifespan
)


app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.add_middleware(RequestTrackingMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS"
    ],
    allow_headers=[
        "Authorization",
        "Content-Type"
    ],
    expose_headers=["X-Request-ID"],
    max_age=600
)


app.include_router(email_automation_router)
app.include_router(auth_router)
app.include_router(chat_router)
app.include_router(conversations_router)
app.include_router(gmail_router)
app.include_router(approval_queue_router)
app.include_router(customers_router)
app.include_router(documents_router)


@app.get(
    "/",
    tags=["System"],
    summary="API welcome message",
    description="Returns a welcome message and the current API status."
)
def root():

    logger.info("Root endpoint accessed.")

    return {
        "message": "Welcome to Pulse Support!",
        "status": "running"
    }


@app.get(
    "/health",
    tags=["System"],
    summary="Check API health",
    description=(
        "Checks whether the API is running "
        "and the SQLite database is accessible."
    ),
    responses={
        200: {
            "description": "API and database are healthy."
        },
        503: {
            "description": "Database is unavailable."
        }
    }
)
def health_check():

    database_status = conversation_service.check_database_connection()

    if not database_status:

        logger.error("Health check failed: database disconnected.")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "unhealthy",
                "database": "disconnected"
            }
        )

    logger.info("Health check successful.")

    return {
        "status": "healthy",
        "database": "connected"
    }