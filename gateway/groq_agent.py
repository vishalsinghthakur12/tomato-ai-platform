import json
import os

from dotenv import load_dotenv
from groq import Groq

from gateway.agent_tool_schemas import get_groq_tools
from gateway.tool_execution import execute_tool

load_dotenv()

MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


def run_groq_agent(
    user_message: str,
    customer_confirmed: bool = False
):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError("GROQ_API_KEY is missing.")

    client = Groq(api_key=api_key)

    messages = [
        {
            "role": "system",
            "content": (
                "You are Tomato's customer support refund assistant. "
                "Use lookup_order to check order information. "
                "Never invent order information. "
                "Only request a refund after the application confirms "
                "that the customer has explicitly approved it. "
                "Explain that all refunds in this environment are simulated."
            )
        },
        {
            "role": "user",
            "content": user_message
        }
    ]

    total_prompt_tokens = 0
    total_completion_tokens = 0

    # Maximum five model interactions to prevent endless loops.
    for iteration in range(5):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=get_groq_tools(),
            tool_choice="auto",
            max_tokens=500
        )

        usage = response.usage

        if usage:
            total_prompt_tokens += usage.prompt_tokens or 0
            total_completion_tokens += usage.completion_tokens or 0

        assistant_message = response.choices[0].message

        if not assistant_message.tool_calls:
            return {
                "provider": "groq",
                "model": MODEL,
                "content": assistant_message.content or "",
                "usage": {
                    "prompt_tokens": total_prompt_tokens,
                    "completion_tokens": total_completion_tokens,
                    "total_tokens": (
                        total_prompt_tokens + total_completion_tokens
                    )
                }
            }

        messages.append(
            assistant_message.model_dump(exclude_none=True)
        )

        for tool_call in assistant_message.tool_calls:

            tool_name = tool_call.function.name

            tool_result = execute_tool(
                tool_name=tool_name,
                arguments=tool_call.function.arguments,
                customer_confirmed=customer_confirmed
            )

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_name,
                "content": json.dumps(tool_result)
            })

    raise RuntimeError(
        "Groq agent exceeded the maximum number of tool iterations."
    )