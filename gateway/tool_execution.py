import json

from gateway.refund_tools import (
    lookup_order,
    request_refund
)


# Strict allowlist: only these functions can be executed.
AVAILABLE_TOOLS = {
    "lookup_order": lookup_order,
    "request_refund": request_refund
}


def execute_tool(
    tool_name: str,
    arguments,
    customer_confirmed: bool = False
):
    if tool_name not in AVAILABLE_TOOLS:
        return {
            "success": False,
            "error": "Tool is not permitted."
        }

    if isinstance(arguments, str):
        try:
            arguments = json.loads(arguments)
        except json.JSONDecodeError:
            return {
                "success": False,
                "error": "Invalid tool arguments."
            }

    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "Tool arguments must be an object."
        }

    try:
        if tool_name == "lookup_order":
            order_number = arguments.get("order_number")

            if not isinstance(order_number, str) or not order_number.strip():
                return {
                    "success": False,
                    "error": "A valid order number is required."
                }

            return lookup_order(order_number.strip())

        if tool_name == "request_refund":
            order_number = arguments.get("order_number")

            if not isinstance(order_number, str) or not order_number.strip():
                return {
                    "success": False,
                    "error": "A valid order number is required."
                }

            # Never trust the model's confirmed argument.
            # Confirmation comes from the application request.
            return request_refund(
                order_number=order_number.strip(),
                confirmed=customer_confirmed
            )

    except Exception as error:
        return {
            "success": False,
            "error": f"Tool execution failed: {type(error).__name__}"
        }