import json
import os

from dotenv import load_dotenv
from google import genai

from gateway.agent_tool_schemas import get_gemini_tools
from gateway.tool_execution import execute_tool

load_dotenv()

MODEL = os.getenv(
    "GEMINI_AGENT_MODEL",
    "gemini-3.8-flash"
)


def run_gemini_agent(
    user_message: str,
    customer_confirmed: bool = False
):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    client = genai.Client(
        api_key=api_key,
        http_options={"timeout": 60000},
    )


    system_instruction = (
        "You are Tomato's customer support refund assistant. "
        "Use lookup_order to check order information. "
        "Never invent order information. "
        "Only request a refund after the application confirms "
        "that the customer has explicitly approved it. "
        "Explain that all refunds in this environment are simulated."
    )

    current_input = user_message
    previous_interaction_id = None

    total_input_tokens = 0
    total_output_tokens = 0

    for iteration in range(5):

        interaction = client.interactions.create(
            model=MODEL,
            system_instruction=system_instruction,
            input=current_input,
            tools=get_gemini_tools(),
            previous_interaction_id=previous_interaction_id,
            generation_config={
                "max_output_tokens": 500,
                "thinking_level": "low",
            },
            timeout=60,
        )


        usage = getattr(interaction, "usage", None)

        if usage:
            total_input_tokens += (
                getattr(usage, "total_input_tokens", 0) or 0
            )

            total_output_tokens += (
                getattr(usage, "total_output_tokens", 0) or 0
            )

        function_results = []

        for step in interaction.steps:

            if step.type != "function_call":
                continue

            tool_result = execute_tool(
                tool_name=step.name,
                arguments=step.arguments,
                customer_confirmed=customer_confirmed
            )

            function_results.append({
                "type": "function_result",
                "name": step.name,
                "call_id": step.id,
                "result": [
                    {
                        "type": "text",
                        "text": json.dumps(tool_result)
                    }
                ]
            })

        if not function_results:
            return {
                "provider": "gemini",
                "model": MODEL,
                "content": interaction.output_text or "",
                "usage": {
                    "prompt_tokens": total_input_tokens,
                    "completion_tokens": total_output_tokens,
                    "total_tokens": (
                        total_input_tokens + total_output_tokens
                    )
                }
            }

        current_input = function_results
        previous_interaction_id = interaction.id

    raise RuntimeError(
        "Gemini agent exceeded the maximum number of tool iterations."
    )