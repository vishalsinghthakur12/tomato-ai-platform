from datetime import datetime, timezone, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from gateway.models import Team, RateLimitEvent


def check_team_limits(
    db: Session,
    team: Team
):
    now = datetime.now(timezone.utc)
    one_minute_ago = now - timedelta(minutes=1)

    # Check the team's remaining budget.
    if team.spent_inr >= team.budget_inr:
        raise HTTPException(
            status_code=429,
            detail="Team spending budget exhausted"
        )

    # Count requests made during the last 60 seconds.
    recent_requests = (
        db.query(RateLimitEvent)
        .filter(
            RateLimitEvent.team_id == team.id,
            RateLimitEvent.created_at >= one_minute_ago
        )
        .count()
    )

    if recent_requests >= team.rpm:
        raise HTTPException(
            status_code=429,
            detail={
                "message": "Team request limit exceeded",
                "rpm_limit": team.rpm,
                "requests_in_last_minute": recent_requests
            }
        )

    # Record this request before contacting the provider.
    event = RateLimitEvent(
        team_id=team.id,
        created_at=now
    )

    db.add(event)
    db.commit()


def check_budget_before_request(team: Team):
    remaining_budget = team.budget_inr - team.spent_inr

    if remaining_budget <= 0:
        raise HTTPException(
            status_code=429,
            detail="Team has no remaining AI budget"
        )

    return remaining_budget