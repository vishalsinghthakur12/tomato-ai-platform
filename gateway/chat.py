import uuid
import os
import logging

from fastapi import APIRouter, Depends, HTTPException, Header, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import time

from gateway.trace_service import record_request_trace
from gateway.routing_policy import resolve_provider_order
from gateway.provider_fallback import call_provider_with_fallback
from gateway.semantic_cache import (
    find_cached_answer,
    save_cached_answer,
    record_cache_metric
)
from gateway.providers.groq_stream import stream_groq
from gateway.providers.gemini_stream import stream_gemini
from gateway.streaming import stream_openai_format
from gateway.streaming_billing import stream_with_billing
from gateway.output_validation import validate_and_repair_output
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
    request_start = time.perf_counter()

    if model == "gemini" or model.startswith("gemini-"):
        return ["gemini", "groq"]

    if model == "groq" or model.startswith("openai/"):
        return ["groq", "gemini"]

    # Unknown models and auto use the temporary default policy.
    return ["gemini", "groq"]


@router.post("/v1/chat/completions")
def chat_completions(
    request: ChatCompletionRequest,
    http_request: Request,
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
        # Convert Pydantic messages into ordinary dictionaries.
        stream_messages = [
            message.model_dump(exclude_none=True)
            for message in request.messages
        ]

        # Select the first provider from your existing routing logic.
        provider_order = get_provider_order(request.model)

        if not provider_order:
            raise HTTPException(
                status_code=503,
                detail="No provider is available."
            )

        provider_name = provider_order[0]

        if provider_name == "groq":
            provider_stream = stream_groq(
                messages=stream_messages,
                max_tokens=request.max_tokens or 500,
                temperature=request.temperature
            )

            model_name = os.getenv(
                "GROQ_MODEL",
                "openai/gpt-oss-20b"
            )

        elif provider_name == "gemini":
            provider_stream = stream_gemini(
                messages=stream_messages,
                max_tokens=request.max_tokens or 500,
                temperature=request.temperature
            )

            model_name = os.getenv(
                "GEMINI_MODEL",
                "gemini-3.8-flash"
            )

        else:
            raise HTTPException(
                status_code=400,
                detail="Unsupported streaming provider."
            )

        return StreamingResponse(
            stream_with_billing(
                provider_stream=provider_stream,
                provider_name=provider_name,
                model_name=model_name,
                team_id=team.id,
                requested_model=request.model
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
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

    provider_functions = {
        "gemini": ask_gemini,
        "groq": ask_groq
    }

    provider_order = resolve_provider_order(
        model=request.model,
        routing_policy=team.routing_policy
    )

    chaos_header = http_request.headers.get(
        "X-Tomato-Chaos",
        ""
    )

    chaos_provider = None

    if chaos_header.startswith("fail-provider="):
        chaos_provider = chaos_header.split("=", 1)[1].strip().lower()

    if chaos_provider not in provider_functions:
        chaos_provider = None

    try:
        result = call_provider_with_fallback(
            provider_order=provider_order,
            provider_functions=provider_functions,
            messages=messages,
            max_tokens=request.max_tokens or 500,
            chaos_provider=chaos_provider
        )

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="All configured providers failed."
        )

    provider = result["provider"]

    # Validate structured JSON output when requested.
    if request.response_format:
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

    elapsed_ms = (
    time.perf_counter() - request_start
    ) * 1000

    record_request_trace(
        db=db,
        team_id=team.id,
        requested_model=request.model,
        provider=result.get("provider"),
        actual_model=result.get("model"),
        status_code=200,
        prompt_tokens=result["usage"].get("prompt_tokens", 0),
        completion_tokens=result["usage"].get("completion_tokens", 0),
        cost_inr=cost,
        latency_ms=elapsed_ms,
        cache_hit=False,
        fallback_used=result.get("fallback_used", False)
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
