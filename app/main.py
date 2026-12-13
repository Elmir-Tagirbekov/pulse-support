from fastapi import FastAPI
from app.api.chat import router as chat_router

app = FastAPI(
    title="Pulse Support API",
    description="AI-powered Customer Support Platform",
    version="0.1.0"
)


app.include_router(chat_router)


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