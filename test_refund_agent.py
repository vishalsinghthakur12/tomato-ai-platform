import requests
import json

BASE_URL = "http://127.0.0.1:8000"

load_dotenv()

API_KEY = os.getenv("TOMATO_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing TOMATO_API_KEY in .env")

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}


def test_agent(provider, message, confirmed=False):

    payload = {
        "provider": provider,
        "message": message,
        "customer_confirmed": confirmed
    }

    response = requests.post(
        f"{BASE_URL}/api/agent/refund",
        headers=headers,
        json=payload,
        timeout=180
    )

    print("\nProvider:", provider)
    print("HTTP Status:", response.status_code)
    print(json.dumps(response.json(), indent=4))

    return response


# Test 1: Groq checks an order.
test_agent(
    "groq",
    "Look up order ORD1004 and tell me its delivery and payment status."
)

# Test 2: Gemini checks an order.
test_agent(
    "gemini",
    "Look up order ORD1004 and tell me its delivery and payment status."
)

# Test 3: Ask about a refund, without approval.
test_agent(
    "groq",
    "I want a refund for order ORD1004. Please check whether it is eligible.",
    confirmed=False
)

# Test 4: Explicitly approve a simulated refund.
test_agent(
    "groq",
    "I confirm that I want to request a simulated refund for order ORD1004.",
    confirmed=True
)