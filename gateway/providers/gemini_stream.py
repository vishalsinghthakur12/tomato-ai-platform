import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()


def stream_gemini(messages, max_tokens=500, temperature=0.7):
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    client = genai.Client(api_key=api_key)

    system_parts = []
    conversation_parts = []

    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")

        if not isinstance(content, str):
            content = str(content)

        if role == "system":
            system_parts.append(content)
        else:
            conversation_parts.append(
                f"{role.upper()}: {content}"
            )

    contents = "\n".join(conversation_parts)

    config = types.GenerateContentConfig(
        temperature=temperature,
        max_output_tokens=max_tokens,
        system_instruction="\n".join(system_parts) or None
    )

    stream = client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=config
    )

    for chunk in stream:
        if chunk.text:
            yield {
                "type": "text",
                "text": chunk.text
            }

        usage = getattr(chunk, "usage_metadata", None)

        if usage:
            yield {
                "type": "usage",
                "prompt_tokens": (
                    getattr(usage, "prompt_token_count", 0) or 0
                ),
                "completion_tokens": (
                    getattr(usage, "candidates_token_count", 0) or 0
                )
            }

    yield {
        "type": "finish",
        "reason": "stop"
    }