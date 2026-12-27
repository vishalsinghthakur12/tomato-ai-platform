import requests
import time

BASE_URL = "http://127.0.0.1:8000"

load_dotenv()

API_KEY = os.getenv("TOMATO_API_KEY")
if not API_KEY:
    raise RuntimeError("Missing TOMATO_API_KEY in .env")

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}


def ask_tomato(question):
    payload = {
        "model": "auto",
        "messages": [
            {
                "role": "user",
                "content": question
            }
        ]
    }

    response = requests.post(
        f"{BASE_URL}/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=120
    )

    print("Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    print("Answer:", data["choices"][0]["message"]["content"])
    print("Usage:", data["usage"])

    return data


print("\nFIRST QUESTION")
first = ask_tomato("Explain machine learning in simple words.")

time.sleep(2)

print("\nSECOND QUESTION")
second = ask_tomato("Explain machine learning in simple words.")

print("\nCompare the results:")
print("First response tokens:", first["usage"])
print("Second response tokens:", second["usage"])