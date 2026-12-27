
import logging
import uuid

from gateway.models import RequestTrace

logger = logging.getLogger(__name__)


def record_request_trace(
    db,
    team_id,
    requested_model,
    provider=None,
    actual_model=None,
    status_code=200,
    prompt_tokens=0,
    completion_tokens=0,
    cost_inr=0.0,
    latency_ms=0.0,
    cache_hit=False,
    fallback_used=False,
    error_type=None
):
    """
    Save one request trace.

    This function deliberately does not store raw prompts,
    customer messages, API keys, or model response text.
    """

    try:
        prompt_tokens = int(prompt_tokens or 0)
        completion_tokens = int(completion_tokens or 0)

        trace = RequestTrace(
            request_id=f"tomato-{uuid.uuid4().hex}",
            team_id=team_id,
            requested_model=requested_model,
            provider=provider,
            actual_model=actual_model,
            status_code=status_code,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost_inr=float(cost_inr or 0),
            latency_ms=float(latency_ms or 0),
            cache_hit=bool(cache_hit),
            fallback_used=bool(fallback_used),
            error_type=error_type
        )

        db.add(trace)
        db.commit()

        return trace

    except Exception:
        db.rollback()
        logger.exception("Unable to save request trace")
        return None
