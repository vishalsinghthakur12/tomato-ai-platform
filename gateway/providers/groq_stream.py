import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()


def stream_groq(messages, max_tokens=500, temperature=0.7):
    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing.")

    client = Groq(api_key=api_key)

    stream = client.chat.completions.create(
        model=model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
        stream=True,
        stream_options={"include_usage": True}
    )

    for chunk in stream:
        if not chunk.choices:
            # The final usage chunk can have no choices.
            usage = getattr(chunk, "x_groq", None)
            usage = getattr(usage, "usage", None)

            if usage:
                yield {
                    "type": "usage",
                    "prompt_tokens": usage.prompt_tokens or 0,
                    "completion_tokens": usage.completion_tokens or 0
                }

            continue

        choice = chunk.choices[0]
        text = choice.delta.content

        if text:
            yield {
                "type": "text",
                "text": text
            }

        if choice.finish_reason:
            yield {
                "type": "finish",
                "reason": choice.finish_reason
            }