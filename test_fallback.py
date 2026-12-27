import requests
import json

URL = "http://127.0.0.1:8000/v1/chat/completions"

load_dotenv()

API_KEY = os.getenv("TOMATO_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing TOMATO_API_KEY in .env")

headers = {
    "Authorization": f"Bearer {API_KEY}",
    "X-API-Key": API_KEY,
    "Content-Type": "application/json",
    "X-Tomato-Chaos": "fail-provider=groq"
}

payload = {
    "model": "groq",
    "messages": [
        {
            "role": "user",
            "content": "Explain what an API gateway does in simple words."
        }
    ],
    "stream": False,
    "max_tokens": 200
}

response = requests.post(
    URL,
    headers=headers,
    json=payload,
    timeout=120
)

print("Status:", response.status_code)

try:
    print(json.dumps(response.json(), indent=4))
except ValueError:
    print(response.text)