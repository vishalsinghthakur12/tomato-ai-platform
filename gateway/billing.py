import os
from dotenv import load_dotenv

load_dotenv()


def calculate_cost_inr(
    provider: str,
    prompt_tokens: int,
    completion_tokens: int
) -> float:

    provider = provider.lower()

    if provider == "gemini":
        input_rate = float(
            os.getenv("GEMINI_INPUT_INR_PER_MILLION", "0")
        )

        output_rate = float(
            os.getenv("GEMINI_OUTPUT_INR_PER_MILLION", "0")
        )

    elif provider == "groq":
        input_rate = float(
            os.getenv("GROQ_INPUT_INR_PER_MILLION", "0")
        )

        output_rate = float(
            os.getenv("GROQ_OUTPUT_INR_PER_MILLION", "0")
        )

    else:
        raise ValueError("Unknown provider")

    input_cost = (
        prompt_tokens / 1_000_000
    ) * input_rate

    output_cost = (
        completion_tokens / 1_000_000
    ) * output_rate

    return round(input_cost + output_cost, 8)