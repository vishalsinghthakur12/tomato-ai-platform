import requests

BASE_URL = "http://127.0.0.1:8000"

# Replace this with a real API key returned by POST /api/eval/team.
load_dotenv()

API_KEY = os.getenv("TOMATO_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing TOMATO_API_KEY in .env")

schema = {
    "type": "object",
    "properties": {
        "customer_name": {"type": "string"},
        "age": {"type": "integer"},
        "city": {"type": "string"}
    },
    "required": [
        "customer_name",
        "age",
        "city"
    ],
    "additionalProperties": False
}

payload = {
    "model": "auto",
    "messages": [
        {
            "role": "user",
            "content": (
                "Create a fictional customer profile. "
                "Return the customer's name, age and city."
            )
        }
    ],
    "response_format": {
        "type": "json_schema",
        "json_schema": {
            "name": "customer_profile",
            "schema": schema
        }
    }
}

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

response = requests.post(
    f"{BASE_URL}/v1/chat/completions",
    headers=headers,
    json=payload,
    timeout=120
)

print("HTTP status:", response.status_code)
print(response.text)