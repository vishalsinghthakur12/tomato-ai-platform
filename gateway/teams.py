import hashlib
import secrets

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from sqlalchemy.orm import Session

from gateway.database import get_db
from gateway.models import Team


router = APIRouter(
    prefix="/api/eval",
    tags=["Team Registration"]
)


class TeamCreateRequest(BaseModel):
    team_name: str | None = None

    rpm: int = Field(default=60, gt=0, le=10000)

    budget_inr: float = Field(
        default=100.0,
        gt=0
    )

    blocked_topics: list[str] = Field(
        default_factory=list
    )

    routing_policy: Literal[
        "cheapest",
        "fastest",
        "best_quality"
    ] = "cheapest"


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()


@router.post("/team")
def create_team(
    payload: TeamCreateRequest | None = None,
    db: Session = Depends(get_db)
):

    payload = payload or TeamCreateRequest()

    # Generate a new secret API key.
    raw_api_key = "tomato_" + secrets.token_urlsafe(32)

    # Store only its SHA-256 hash.
    hashed_key = hash_api_key(raw_api_key)

    team_name = payload.team_name or "Evaluation Team"

    existing_team = (
        db.query(Team)
        .filter(Team.api_key_hash == hashed_key)
        .first()
    )

    if existing_team:
        raise HTTPException(
            status_code=500,
            detail="Could not generate a unique API key"
        )

    new_team = Team(
        name=team_name,
        api_key_hash=hashed_key,
        rpm=payload.rpm,
        budget_inr=payload.budget_inr,
        blocked_topics=payload.blocked_topics,
        routing_policy=payload.routing_policy,
        spent_inr=0.0
    )

    db.add(new_team)
    db.commit()
    db.refresh(new_team)

    # Return the original key only once.
    return {
        "team_id": new_team.id,
        "team_name": new_team.name,
        "api_key": raw_api_key,
        "rpm": new_team.rpm,
        "budget_inr": new_team.budget_inr,
        "routing_policy": new_team.routing_policy,
        "message": "Save this API key securely. It will not be shown again."
    }