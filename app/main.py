from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.api.conversations import router as conversations_router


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
    return {
        "status": "healthy"
    }