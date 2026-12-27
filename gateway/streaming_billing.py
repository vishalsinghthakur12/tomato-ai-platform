import json
import logging
import time
import uuid

from gateway.database import SessionLocal
from gateway.models import Team
from gateway.usage import save_usage
from gateway.trace_service import record_request_trace

logger = logging.getLogger("tomato.streaming")


def stream_with_billing(
    provider_stream,
    provider_name,
    model_name,
    team_id,
    requested_model=None
):
    """
    Converts provider events into OpenAI-compatible SSE chunks
    and records usage after the provider stream finishes.
    """
    request_start = time.perf_counter()

    completion_id = "chatcmpl-" + uuid.uuid4().hex[:20]
    created = int(time.time())

    prompt_tokens = None
    completion_tokens = None
    finish_reason = "stop"
    stream_failed = False

    def make_chunk(delta, reason=None):
        return {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": model_name,
            "choices": [
                {
                    "index": 0,
                    "delta": delta,
                    "finish_reason": reason
                }
            ]
        }

    # Tell the client that the assistant response has started.
    yield (
        "data: "
        + json.dumps(make_chunk({"role": "assistant"}))
        + "\n\n"
    )

    try:
        for item in provider_stream:

            if item["type"] == "text":
                yield (
                    "data: "
                    + json.dumps(
                        make_chunk({"content": item["text"]})
                    )
                    + "\n\n"
                )

            elif item["type"] == "usage":
                # Providers may send usage more than once.
                # Keep the latest values rather than adding duplicates.
                prompt_tokens = item.get("prompt_tokens")
                completion_tokens = item.get("completion_tokens")

            elif item["type"] == "finish":
                finish_reason = item.get("reason", "stop")

    except Exception as error:
        stream_failed = True
        finish_reason = "error"

        logger.warning(
            "Streaming failed: provider=%s error_type=%s",
            provider_name,
            type(error).__name__
        )

        error_chunk = {
            "error": {
                "message": "The provider stream failed.",
                "type": "provider_stream_error"
            }
        }

        yield f"data: {json.dumps(error_chunk)}\n\n"

    finally:
        # A separate DB session is used because the original
        # FastAPI request dependency may already be closing.
        db = SessionLocal()

        try:
            team = db.query(Team).filter(
                Team.id == team_id
            ).first()

            # Only record a bill when actual provider usage is known.
            if (
                team is not None
                and prompt_tokens is not None
                and completion_tokens is not None
            ):
                result = {
                    "provider": provider_name,
                    "model": model_name,
                    "usage": {
                        "prompt_tokens": prompt_tokens,
                        "completion_tokens": completion_tokens,
                        "total_tokens": (
                            prompt_tokens + completion_tokens
                        )
                    }
                }

                save_usage(
                    db=db,
                    team=team,
                    result=result
                )

            elif not stream_failed:
                logger.warning(
                    "Provider usage unavailable; no usage record saved. "
                    "Provider=%s Team=%s",
                    provider_name,
                    team_id
                )

            elapsed_ms = (
                time.perf_counter() - request_start
            ) * 1000

            record_request_trace(
                db=db,
                team_id=team_id,
                requested_model=requested_model,
                provider=provider_name,
                actual_model=model_name,
                status_code=200 if not stream_failed else 502,
                prompt_tokens=prompt_tokens or 0,
                completion_tokens=completion_tokens or 0,
                latency_ms=elapsed_ms,
                fallback_used=False,
                error_type="provider_stream_error" if stream_failed else None
            )

        except Exception as error:
            logger.error(
                "Streaming billing failed. Error type=%s",
                type(error).__name__
            )

        finally:
            db.close()

    final_chunk = make_chunk({}, finish_reason)

    if (
        prompt_tokens is not None
        and completion_tokens is not None
    ):
        final_chunk["usage"] = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens
        }

    yield f"data: {json.dumps(final_chunk)}\n\n"
    yield "data: [DONE]\n\n"
