import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from gateway.database import get_db
from gateway.auth import get_current_team
from gateway.models import Team

from gateway.groq_agent import run_groq_agent
from gateway.gemini_agent import run_gemini_agent

from gateway.guardrails import (
    check_blocked_topics,
    sanitize_messages,
    redact_pii
)

from gateway.limits import check_team_limits
from gateway.usage import save_usage


router = APIRouter(
    prefix="/api/agent",
    tags=["AI Agents"]
)

logger = logging.getLogger("tomato.agent")


class RefundAgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)

    provider: str = "groq"

    customer_confirmed: bool = False


@router.post("/refund")
def refund_agent(
    request: RefundAgentRequest,
    db: Session = Depends(get_db),
    team: Team = Depends(get_current_team)
):

    # Check team request limits.
    check_team_limits(db, team)

    messages = [
        {
            "role": "user",
            "content": request.message
        }
    ]

    blocked_topic = check_blocked_topics(
        messages,
        team.blocked_topics or []
    )

    if blocked_topic:
        raise HTTPException(
            status_code=403,
            detail="This request contains a restricted topic."
        )

    safe_messages = sanitize_messages(messages)
    safe_message = safe_messages[0]["content"]

    providers = {
        "groq": run_groq_agent,
        "gemini": run_gemini_agent
    }

    provider = request.provider.lower()

    if provider not in providers:
        raise HTTPException(
            status_code=400,
            detail="Provider must be gemini or groq."
        )

    try:
        result = providers[provider](
            user_message=safe_message,
            customer_confirmed=request.customer_confirmed
        )

        result["content"] = redact_pii(result["content"])

        cost = save_usage(
            db=db,
            team=team,
            result=result
        )

        logger.info(
            "Refund agent completed: team_id=%s provider=%s tokens=%s cost_inr=%s",
            team.id,
            provider,
            result["usage"]["total_tokens"],
            cost
        )

        return {
            "id": f"tomato-agent-{uuid.uuid4().hex[:12]}",
            "object": "tomato.agent.response",
            "provider": result["provider"],
            "model": result["model"],
            "answer": result["content"],
            "usage": result["usage"],
            "cost_inr": cost,
            "customer_confirmed": request.customer_confirmed
        }

    except HTTPException:
        raise

    except Exception as error:
        logger.error(
            "Refund agent failed. Provider=%s Error=%s",
            provider,
            type(error).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Refund agent provider failed."
        )