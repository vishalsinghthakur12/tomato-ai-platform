from sqlalchemy.orm import Session

from gateway.models import Team, UsageRecord
from gateway.billing import calculate_cost_inr


def save_usage(
    db: Session,
    team: Team,
    result: dict
) -> float:

    usage = result["usage"]

    prompt_tokens = usage["prompt_tokens"]
    completion_tokens = usage["completion_tokens"]
    total_tokens = usage["total_tokens"]

    cost = calculate_cost_inr(
        provider=result["provider"],
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens
    )

    record = UsageRecord(
        team_id=team.id,
        provider=result["provider"],
        model=result["model"],
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        cost_inr=cost
    )

    db.add(record)

    # Update the team's total spending.
    team.spent_inr += cost

    db.commit()

    return cost