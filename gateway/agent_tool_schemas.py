from gateway.tool_definitions import REFUND_TOOLS


def get_groq_tools():
    return REFUND_TOOLS


def get_gemini_tools():
    gemini_tools = []

    for item in REFUND_TOOLS:
        function = item["function"]

        gemini_tools.append({
            "type": "function",
            "name": function["name"],
            "description": function["description"],
            "parameters": function["parameters"]
        })

    return gemini_tools