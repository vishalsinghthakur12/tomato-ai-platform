
from fastapi import FastAPI

from gateway.chat import router as chat_router


app = FastAPI(
    title="Tomato AI Platform",
    description="OpenAI-compatible internal LLM gateway",
    version="1.0.0"
)


# Home endpoint
@app.get("/")
async def home():

    return {
        "project": "Tomato AI Platform",
        "status": "running"
    }


# Gateway health endpoint
@app.get("/health")
async def health():

    return {
        "status": "healthy",
        "service": "tomato-gateway"
    }


# Register the chat API
app.include_router(chat_router)


# Temporary development provider list
@app.get("/api/eval/providers")
async def get_providers():

    return {
        "providers": ["development-mock"]
    }
