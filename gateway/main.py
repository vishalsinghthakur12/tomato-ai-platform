from fastapi import FastAPI

from gateway.chat import router as chat_router
from gateway.teams import router as teams_router

from gateway.database import Base, engine

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s: %(message)s",
)


# Create database tables if they do not exist.
import gateway.models
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="Tomato AI Platform",
    description="OpenAI-compatible internal LLM gateway",
    version="1.0.0"
)


@app.get("/")
async def home():
    return {
        "project": "Tomato AI Platform",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "tomato-gateway"
    }


app.include_router(chat_router)
app.include_router(teams_router)


@app.get("/api/eval/providers")
async def get_providers():
    return {
        "providers": ["gemini", "groq"]
    }