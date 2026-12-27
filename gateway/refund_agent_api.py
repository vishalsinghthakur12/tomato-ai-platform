
import json
import os
import re

import httpx

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from gateway.auth import get_current_team
from gateway.database import get_db
from gateway.models import Team
from gateway.refund_tools import lookup_order, request_refund


router = APIRouter(
    prefix="/api/refund-agent",
    tags=["Refund Agent"]
)

GATEWAY_URL = (
    os.getenv("TOMATO_GATEWAY_INTERNAL_URL")
    or f"http://127.0.0.1:{os.getenv('PORT', '8000')}"
).rstrip("/")



class RefundAgentRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)
    customer_confirmed: bool = False
    model: str = "auto"


def extract_json(text: str) -> dict:
    text = text.strip()

    # Remove optional Markdown code fences.
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    try:
        result = json.loads(text)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=502,
            detail="The gateway returned an invalid agent action."
        ) from exc

    if not isinstance(result, dict):
        raise HTTPException(
            status_code=502,
            detail="The agent action must be a JSON object."
        )

    return result


async def ask_gateway(
    api_key: str,
    model: str,
    messages: list[dict]
) -> str:

    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0,
        "max_tokens": 350
    }

    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{GATEWAY_URL}/v1/chat/completions",
                headers={"X-API-Key": api_key},
                json=payload
            )

        if response.status_code != 200:
            raise HTTPException(
                status_code=response.status_code,
                detail="The central gateway could not complete the agent request."
            )

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to the central gateway."
        ) from exc

    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Unexpected response format from the central gateway."
        ) from exc


@router.post("/chat")
async def refund_agent_chat(
    request: RefundAgentRequest,
    team: Team = Depends(get_current_team),
    db: Session = Depends(get_db),
    x_api_key: str | None = Header(
        default=None,
        alias="X-API-Key"
    )
):
    if not x_api_key:
        raise HTTPException(
            status_code=401,
            detail="Team API key required."
        )

    # All LLM communication goes through the central gateway.
    system_prompt = """
You are Tomato AI's customer refund assistant.

You can propose only these actions:

1. lookup_order
   Arguments: {"order_number": "ORD1001"}

2. request_refund
   Arguments: {"order_number": "ORD1001"}

Return ONLY valid JSON.

For a tool action:
{
  "action": "lookup_order",
  "arguments": {
    "order_number": "ORD1001"
  },
  "message": "I will check your order."
}

For a refund request:
{
  "action": "request_refund",
  "arguments": {
    "order_number": "ORD1001"
  },
  "message": "A refund request needs customer confirmation."
}

For ordinary conversation:
{
  "action": "none",
  "arguments": {},
  "message": "Your response here."
}

Never invent an order status or claim that a refund has been completed.
A refund request is not the same as a completed payment reversal.
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": request.message}
    ]

    # Stage 1: ask the model to select an action.
    model_response = await ask_gateway(
        x_api_key,
        request.model,
        messages
    )

    action_data = extract_json(model_response)

    action = action_data.get("action")
    arguments = action_data.get("arguments", {})

    if not isinstance(arguments, dict):
        raise HTTPException(
            status_code=400,
            detail="Invalid tool arguments."
        )

    tool_result = None

    # Stage 2: execute only approved application tools.
    if action == "lookup_order":
        order_number = arguments.get("order_number")

        if not isinstance(order_number, str):
            raise HTTPException(
                status_code=400,
                detail="A valid order number is required."
            )

        tool_result = lookup_order(order_number)

    elif action == "request_refund":
        order_number = arguments.get("order_number")

        if not isinstance(order_number, str):
            raise HTTPException(
                status_code=400,
                detail="A valid order number is required."
            )

        if not request.customer_confirmed:
            return {
                "status": "confirmation_required",
                "message": (
                    "Please explicitly confirm that you want to "
                    "submit a refund request."
                ),
                "order_number": order_number,
                "refund_executed": False
            }

        tool_result = request_refund(
            order_number,
            confirmed=True
        )

    elif action == "none":
        return {
            "status": "success",
            "message": action_data.get(
                "message",
                "How can I help you?"
            ),
            "tool_executed": False
        }

    else:
        raise HTTPException(
            status_code=400,
            detail="The requested tool is not allowed."
        )

    # Stage 3: send the real tool result back through the gateway.
    follow_up_messages = messages + [
        {
            "role": "assistant",
            "content": json.dumps(action_data)
        },
        {
            "role": "user",
            "content": (
                "Here is the actual result from the application tool. "
                "Explain it accurately to the customer. "
                "Do not claim a refund has been paid unless the "
                "tool result explicitly proves it.\n\n"
                + json.dumps(tool_result, default=str)
            )
        }
    ]

    final_answer = await ask_gateway(
        x_api_key,
        request.model,
        follow_up_messages
    )

    return {
        "status": "success",
        "provider_model": request.model,
        "message": final_answer,
        "tool_executed": True,
        "tool_name": action,
        "tool_result": tool_result
    }
