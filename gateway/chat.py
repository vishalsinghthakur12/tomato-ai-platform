import uuid
import logging
from gateway.semantic_cache import (
    find_cached_answer,
    save_cached_answer,
    record_cache_metric
)

from gateway.output_validation import validate_and_repair_output

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session

from gateway.auth import get_current_team
from gateway.database import get_db
from gateway.limits import check_team_limits
from gateway.models import Team
from gateway.usage import save_usage

from gateway.schemas import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatMessage,
    ChatChoice
)
from gateway.guardrails import (
    check_blocked_topics,
    sanitize_messages,
    redact_pii
)

from gateway.providers.gemini import (
    generate_response as ask_gemini
)

from gateway.providers.groq import (
    generate_response as ask_groq
)

from gateway.resilience import (
    is_provider_available,
    call_with_retry
)


router = APIRouter()
logger = logging.getLogger("tomato.gateway")


PROVIDERS = {
    "gemini": ask_gemini,
    "groq": ask_groq
}


def get_provider_order(model: str):
    """
    Temporary default routing policy.

    Later, this will read the policy assigned to each team:
    cheapest, fastest, or best_quality.
    """

    model = model.lower()

    if model == "gemini" or model.startswith("gemini-"):
        return ["gemini", "groq"]

    if model == "groq" or model.startswith("openai/"):
        return ["groq", "gemini"]

    # Unknown models and auto use the temporary default policy.
    return ["gemini", "groq"]


@router.post("/v1/chat/completions")
def chat_completions(
    request: ChatCompletionRequest,
    team: Team = Depends(get_current_team),
    db: Session = Depends(get_db),
    x_tomato_chaos: str | None = Header(
        default=None,
        alias="X-Tomato-Chaos"
    )
):
    # Enforce team RPM and spending limits.
    check_team_limits(db, team)

    logger.info(
        "Request received from team_id=%s team_name=%s",
        team.id,
        team.name
    )

    if request.stream:
        raise HTTPException(
            status_code=501,
            detail="Real provider streaming is not implemented yet."
        )

    if request.tools:
        raise HTTPException(
            status_code=501,
            detail="Tool calling is not implemented yet."
        )

    messages = [
        message.model_dump(exclude_none=True)
        for message in request.messages
    ]
    # 1. Check the team's blocked topics.
    blocked_topic = check_blocked_topics(
        messages,
        team.blocked_topics or []
)

    if blocked_topic:
        logger.warning(
            "Request blocked for team_id=%s due to team policy",
            team.id
        )

        raise HTTPException(
            status_code=403,
            detail="This request contains a topic restricted by your team policy."
        )


    # 2. Redact PII before sending messages to a provider.
    messages = sanitize_messages(messages)

    # Only cache simple, single-message requests.
    cache_eligible = (
        len(messages) == 1
        and messages[0].get("role") == "user"
        and not request.stream
        and not request.tools
        and not request.response_format
    )

    question = (
        messages[0].get("content", "")
        if cache_eligible
        else ""
    )

    # Avoid caching messages that contained detected PII.
    if any(
        marker in question
        for marker in [
            "[EMAIL_REDACTED]",
            "[PHONE_REDACTED]",
            "[AADHAAR_REDACTED]",
            "[PAN_REDACTED]"
        ]
    ):
        cache_eligible = False

    if cache_eligible:
        try:
            cached = find_cached_answer(
                db=db,
                team_id=team.id,
                question=question
            )

            record_cache_metric(
                db=db,
                team_id=team.id,
                cache_hit=cached is not None
            )

            if cached:
                logger.info(
                    "Semantic cache hit for team_id=%s",
                    team.id
                )

                return ChatCompletionResponse(
                    id=f"chatcmpl-cache-{uuid.uuid4().hex[:12]}",
                    model=cached["model"],
                    choices=[
                        ChatChoice(
                            index=0,
                            message=ChatMessage(
                                role="assistant",
                                content=cached["answer"]
                            ),
                            finish_reason="stop"
                        )
                    ],
                    usage={
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "total_tokens": 0
                    }
                )

        except Exception as error:
            logger.warning(
                "Semantic cache lookup failed. Error type: %s",
                type(error).__name__
            )
            # Cache failure must not stop the AI request.

    provider_order = get_provider_order(request.model)

    # Read the required chaos-testing header.
    forced_failure = None

    if x_tomato_chaos:
        prefix = "fail-provider="

        if x_tomato_chaos.startswith(prefix):
            forced_failure = x_tomato_chaos[len(prefix):].strip().lower()

            if forced_failure not in PROVIDERS:
                raise HTTPException(
                    status_code=400,
                    detail="Unknown chaos provider"
                )

    errors = []

    for provider in provider_order:

        if not is_provider_available(provider):
            logger.warning(
                "Skipping %s because its circuit is open",
                provider
            )
            errors.append(f"{provider}: circuit open")
            continue

        # Chaos test: intentionally fail the selected provider
        # for this request without contacting its real API.
        if provider == forced_failure:
            logger.warning(
                "Chaos test: intentionally failing %s",
                provider
            )
            errors.append(f"{provider}: simulated failure")
            continue

        try:
            result = call_with_retry(
                provider=provider,
                provider_function=PROVIDERS[provider],
                messages=messages,
                max_tokens=request.max_tokens or 500
            )
            # Validate structured JSON output when requested.
            if request.response_format:
                # MISSING: format_type and json_schema were not read from request.response_format
                format_type = request.response_format.get("type")

                if format_type == "json_schema":
                    json_schema = request.response_format.get("json_schema", {}).get("schema")

                    try:
                        result = validate_and_repair_output(
                            provider_function=PROVIDERS[provider],
                            messages=messages,
                            result=result,
                            schema=json_schema,
                            max_tokens=request.max_tokens or 500
                        )

                    except ValueError:
                        logger.warning(
                            "JSON output validation failed after one repair attempt."
                        )
                        raise HTTPException(
                            status_code=502,
                            detail="The AI provider could not produce valid JSON after one repair attempt."
                        )

                elif format_type != "json_object":
                    raise HTTPException(
                        status_code=400,
                        detail="Unsupported response_format type."
                    )
            # Prevent supported PII patterns from being returned to the client.
            result["content"] = redact_pii(result["content"])
            if cache_eligible:
                try:
                    save_cached_answer(
                        db=db,
                        team_id=team.id,
                        question=question,
                        answer=result["content"],
                        provider=result["provider"],
                        model=result["model"]
                    )

                except Exception as error:
                    logger.warning(
                        "Could not save semantic cache. Error type: %s",
                        type(error).__name__
                    )


            logger.info(
                "Request completed using provider=%s model=%s",
                provider,
                result["model"]
            )

            # Record provider token usage and calculate cost.
            cost = save_usage(
                db=db,
                team=team,
                result=result
            )

            logger.info(
                "Team %s used %s tokens. Cost: ₹%.8f",
                team.id,
                result["usage"]["total_tokens"],
                cost
            )

            request_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"

            return ChatCompletionResponse(
                id=request_id,
                model=result["model"],
                choices=[
                    ChatChoice(
                        index=0,
                        message=ChatMessage(
                            role="assistant",
                            content=result["content"]
                        ),
                        finish_reason="stop"
                    )
                ],
                usage=result["usage"]
            )

        # <-- PASTE HERE (8 spaces in, right above `except Exception as error:`)
        except HTTPException:
            raise

        except Exception as error:
            logger.error(
                "Provider %s failed. Error type: %s",
                provider,
                type(error).__name__
            )
            errors.append(f"{provider}: failed")

    raise HTTPException(
        status_code=502,
        detail={
            "message": "All available AI providers failed",
            "attempted_providers": errors
        }
    )
