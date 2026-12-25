import json
from jsonschema import validate, ValidationError


def extract_json(text):
    if not isinstance(text, str):
        raise ValueError("AI response must be text.")

    # First, try parsing the complete response.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # If the AI added explanatory text, try extracting the JSON object.
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON object found in AI response.")

    return json.loads(text[start:end + 1])


def validate_json_output(model_output, schema):
    data = extract_json(model_output)
    validate(instance=data, schema=schema)
    return data


def validate_and_repair_output(
    provider_function,
    messages,
    result,
    schema,
    max_tokens=500
):
    """
    Validate the first AI response.
    If invalid, request one correction from the same provider.
    Validate the corrected response once.
    """

    first_usage = result.get("usage", {})

    try:
        valid_data = validate_json_output(result["content"], schema)

        result["content"] = json.dumps(valid_data)
        return result

    except (ValueError, ValidationError, json.JSONDecodeError) as first_error:

        print("JSON validation failed. Attempting one repair.")

        repair_messages = messages + [
            {
                "role": "assistant",
                "content": result.get("content", "")
            },
            {
                "role": "user",
                "content": (
                    "Your previous response did not follow the required JSON schema. "
                    "Correct it. Return only valid JSON, without Markdown or explanations. "
                    f"Validation error: {str(first_error)}"
                )
            }
        ]

        # Exactly one repair attempt.
        repaired_result = provider_function(
            messages=repair_messages,
            max_tokens=max_tokens
        )

        try:
            valid_data = validate_json_output(
                repaired_result["content"],
                schema
            )

        except (ValueError, ValidationError, json.JSONDecodeError) as repair_error:
            raise ValueError(
                "AI response remained invalid after one repair attempt."
            ) from repair_error

        # Include both calls in token accounting.
        repaired_usage = repaired_result.get("usage", {})

        combined_usage = {
            "prompt_tokens": (
                first_usage.get("prompt_tokens", 0)
                + repaired_usage.get("prompt_tokens", 0)
            ),
            "completion_tokens": (
                first_usage.get("completion_tokens", 0)
                + repaired_usage.get("completion_tokens", 0)
            ),
            "total_tokens": (
                first_usage.get("total_tokens", 0)
                + repaired_usage.get("total_tokens", 0)
            )
        }

        repaired_result["usage"] = combined_usage
        repaired_result["content"] = json.dumps(valid_data)

        return repaired_result