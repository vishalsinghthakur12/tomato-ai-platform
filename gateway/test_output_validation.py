from gateway.output_validation import validate_json_output


customer_schema = {
    "type": "object",
    "properties": {
        "customer_name": {
            "type": "string"
        },
        "age": {
            "type": "integer"
        },
        "city": {
            "type": "string"
        }
    },
    "required": [
        "customer_name",
        "age",
        "city"
    ],
    "additionalProperties": False
}


valid_output = """
{
    "customer_name": "Rahul",
    "age": 28,
    "city": "Hyderabad"
}
"""


invalid_output = """
{
    "customer_name": "Rahul",
    "age": "twenty-eight",
    "city": "Hyderabad"
}
"""


print("TEST 1: Valid output")

try:
    result = validate_json_output(
        valid_output,
        customer_schema
    )
    print("VALID:", result)

except Exception as error:
    print("INVALID:", type(error).__name__)


print("\nTEST 2: Invalid output")

try:
    result = validate_json_output(
        invalid_output,
        customer_schema
    )
    print("VALID:", result)

except Exception as error:
    print("INVALID:", type(error).__name__)