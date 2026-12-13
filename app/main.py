from fastapi import FastAPI, HTTPException, status

from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router
from app.services.conversation_service import conversation_service


app = FastAPI(
    title="Pulse Support API",
    description="AI-powered Customer Support Platform",
    version="0.1.0"
)


app.include_router(chat_router)
app.include_router(conversations_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Pulse Support!",
        "status": "running"
    }


@app.get("/health")
def health_check():

    database_status = conversation_service.check_database_connection()

    if not database_status:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "status": "unhealthy",
                "database": "disconnected"
            }
        )

    return {
        "status": "healthy",
        "database": "connected"
    }