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
    "Content-Type": "application/json"
}

payload = {
    "model": "auto",
    "messages": [
        {
            "role": "user",
            "content": (
                "Explain machine learning in simple language "
                "with three real-world examples."
            )
        }
    ],
    "stream": True,
    "temperature": 0.7,
    "max_tokens": 300
}

response = requests.post(
    URL,
    headers=headers,
    json=payload,
    stream=True,
    timeout=180
)

print("HTTP Status:", response.status_code)

if response.status_code != 200:
    print(response.text)
    raise SystemExit()

for line in response.iter_lines(decode_unicode=True):

    if not line:
        continue

    if line.startswith("data: "):
        data = line[6:]

        if data == "[DONE]":
            print("\n\nStreaming completed.")
            break

        chunk = json.loads(data)

        choices = chunk.get("choices", [])

        if choices:
            text = choices[0].get("delta", {}).get("content")

            if text:
                print(text, end="", flush=True)