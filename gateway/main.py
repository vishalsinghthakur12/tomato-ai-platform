from fastapi import FastAPI
from fastapi.responses import RedirectResponse


from gateway.chat import router as chat_router
from gateway.teams import router as teams_router

from gateway.database import Base, engine
from gateway.prompt_registry import router as prompt_router
from gateway.evaluation import router as evaluation_router
from gateway.refund_database import seed_orders
from gateway.refund_api import router as refund_router
from gateway.refund_agent_api import router as refund_agent_router
from gateway.observability import router as observability_router
from gateway.dashboard import router as dashboard_router

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s:%(name)s: %(message)s",
)


# Create database tables if they do not exist.
import gateway.models
Base.metadata.create_all(bind=engine)

# Insert fictional orders if they do not already exist.
seed_orders()


app = FastAPI(
    title="Tomato AI Platform",
    description="OpenAI-compatible internal LLM gateway",
    version="1.0.0"
)


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/dashboard")

#async def home():
 #   return {
  #      "project": "Tomato AI Platform",
   #     "status": "running"
    #}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "tomato-gateway"
    }


app.include_router(chat_router)
app.include_router(teams_router)
app.include_router(prompt_router)
app.include_router(evaluation_router)
app.include_router(refund_router)
app.include_router(refund_agent_router)
app.include_router(observability_router)
app.include_router(dashboard_router)


@app.get("/api/eval/providers")
async def get_providers():
    return {
        "providers": ["gemini", "groq"]
    }