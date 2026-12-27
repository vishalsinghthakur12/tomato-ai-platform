import json
import time
import uuid


def create_chunk(
    completion_id,
    model,
    delta,
    finish_reason=None
):
    return {
        "id": completion_id,
        "object": "chat.completion.chunk",
        "created": int(time.time()),
        "model": model,
        "choices": [
            {
                "index": 0,
                "delta": delta,
                "finish_reason": finish_reason
            }
        ]
    }


def stream_openai_format(provider_stream, model):
    completion_id = "chatcmpl-" + uuid.uuid4().hex[:20]

    # First chunk announces the assistant role.
    first_chunk = create_chunk(
        completion_id,
        model,
        {"role": "assistant"}
    )

    yield f"data: {json.dumps(first_chunk)}\n\n"

    final_usage = None
    finish_reason = "stop"

    for item in provider_stream:

        if item["type"] == "text":
            chunk = create_chunk(
                completion_id,
                model,
                {"content": item["text"]}
            )

            yield f"data: {json.dumps(chunk)}\n\n"

        elif item["type"] == "usage":
            final_usage = {
                "prompt_tokens": item["prompt_tokens"],
                "completion_tokens": item["completion_tokens"],
                "total_tokens": (
                    item["prompt_tokens"] + item["completion_tokens"]
                )
            }

        elif item["type"] == "finish":
            finish_reason = item.get("reason", "stop")

    final_chunk = create_chunk(
        completion_id,
        model,
        {},
        finish_reason
    )

    if final_usage:
        final_chunk["usage"] = final_usage

    yield f"data: {json.dumps(final_chunk)}\n\n"

    # Standard OpenAI-compatible stream termination marker.
    yield "data: [DONE]\n\n"