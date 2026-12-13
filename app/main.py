import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, status

from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.core.logging_config import setup_logging
from app.core.middleware import RequestTrackingMiddleware
from app.services.conversation_service import conversation_service


setup_logging()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Pulse Support API started.")

    yield

    logger.info("Pulse Support API stopped.")


app = FastAPI(
    title="Pulse Support API",
    description="AI-powered Customer Support Platform",
    version="0.1.0",
    lifespan=lifespan
)


app.add_middleware(RequestTrackingMiddleware)

app.include_router(chat_router)
app.include_router(conversations_router)


@app.get("/")
def root():

    logger.info("Root endpoint accessed.")

    return {
        "message": "Welcome to Pulse Support!",
        "status": "running"
    }


@app.get("/health")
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