from fastapi import FastAPI

app = FastAPI(
    title="Pulse Support API",
    description="AI-powered Customer Support Platform",
    version="0.1.0"
)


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