import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def generate_response(messages: list, max_tokens: int = 500) -> dict:
    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing")

    client = genai.Client(
        api_key=API_KEY,
        http_options={"timeout": 60000},
    )

    # Convert the conversation into a readable prompt.
    # We preserve each speaker's role in the prompt.
    conversation = []

    for message in messages:
        role = message.get("role", "user")
        content = message.get("content", "")

        if not isinstance(content, str):
            content = str(content)

        conversation.append(f"{role.upper()}: {content}")

    prompt = "\n".join(conversation)

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config={
            "max_output_tokens": max_tokens,
            "thinking_config": {"thinking_level": "LOW"},
        },
    )

    usage = response.usage_metadata

    return {
        "provider": "gemini",
        "model": MODEL,
        "content": response.text or "",
        "usage": {
            "prompt_tokens": (
                usage.prompt_token_count if usage else 0
            ),
            "completion_tokens": (
                usage.candidates_token_count if usage else 0
            ),
            "total_tokens": (
                usage.total_token_count if usage else 0
            ),
        },
    }
