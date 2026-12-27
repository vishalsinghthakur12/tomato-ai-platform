REFUND_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order",
            "description": (
                "Look up an order using its order number. "
                "Use this when a customer asks about an order."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {
                        "type": "string",
                        "description": "The customer's order number."
                    }
                },
                "required": ["order_number"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_refund",
            "description": (
                "Request a simulated refund for an eligible order. "
                "Only call this after the customer explicitly confirms "
                "that they want to proceed with the refund."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {
                        "type": "string",
                        "description": "The order number."
                    },
                    "confirmed": {
                        "type": "boolean",
                        "description": (
                            "True only when the customer has explicitly "
                            "confirmed the refund request."
                        )
                    }
                },
                "required": ["order_number", "confirmed"],
                "additionalProperties": False
            }
        }
    }
]