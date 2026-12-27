
from fastapi import FastAPI

# Import database models before creating database tables.
from gateway.database import Base, engine
import gateway.models
import gateway.refund_database

# Import API routers.
from gateway.chat import router as chat_router
from gateway.teams import router as teams_router
from gateway.prompt_registry import router as prompts_router
from gateway.evaluation import router as evaluation_router
from gateway.refund_api import router as refunds_router
from gateway.refund_agent_api import router as refund_agent_router
from gateway.observability import router as observability_router
from gateway.dashboard import router as dashboard_router
from gateway.main import app


app = FastAPI(
    title="Tomato AI Platform",
    description="OpenAI-compatible multi-provider LLM gateway",
    version="1.0.0"
)

# Create all registered database tables.
Base.metadata.create_all(bind=engine)

# Register application routes.
app.include_router(chat_router)
app.include_router(teams_router)
app.include_router(prompts_router)
app.include_router(evaluation_router)
app.include_router(refunds_router)
app.include_router(refund_agent_router)
app.include_router(observability_router)
app.include_router(dashboard_router)


@app.get("/")
def home():
    return {
        "project": "Tomato AI Platform",
        "status": "running",
        "message": "Welcome to Tomato AI Gateway"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "tomato-ai-gateway"
    }


@app.get("/api/eval/providers")
def get_providers():
    return {
        "providers": ["gemini", "groq"]
    }
