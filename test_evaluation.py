import requests
import json
import os

BASE_URL = "http://127.0.0.1:8000"

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TOMATO_API_KEY")
if not API_KEY:
    raise RuntimeError("Set TOMATO_API_KEY in .env before running test_evaluation.py")

PROMPT_ID = 2  # Replace with your actual prompt ID.

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}

payload = {
    "prompt_id": PROMPT_ID,
    "versions": [1, 2],
    "providers": ["gemini", "groq"],
    "max_tokens": 300
}

response = requests.post(
    f"{BASE_URL}/api/eval/run",
    headers=headers,
    json=payload,
    timeout=600
)

print("HTTP Status:", response.status_code)
print("HTTP Status:", response.status_code)
print("Response:", response.text)

response.raise_for_status()

results = response.json()

print(json.dumps(results, indent=4))