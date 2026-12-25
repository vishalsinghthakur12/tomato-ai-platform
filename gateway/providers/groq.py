import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def generate_response(messages: list, max_tokens: int = 500) -> dict:
    
    if not API_KEY:
        raise ValueError("GROQ_API_KEY is missing")

    client = Groq(api_key=API_KEY)

    formatted_messages = []

    for message in messages:
        formatted_messages.append({
            "role": message.get("role", "user"),
            "content": message.get("content", "")
        })

    response = client.chat.completions.create(
        model=MODEL,
        messages=formatted_messages,
        max_tokens=max_tokens,
        temperature=0.7
    )

    answer = response.choices[0].message.content or ""
    usage = response.usage

    return {
        "provider": "groq",
        "model": MODEL,
        "content": answer,
        "usage": {
            "prompt_tokens": usage.prompt_tokens if usage else 0,
            "completion_tokens": (
                usage.completion_tokens if usage else 0
            ),
            "total_tokens": usage.total_tokens if usage else 0
        }
    }