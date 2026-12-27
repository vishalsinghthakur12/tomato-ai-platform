import requests
import json

BASE_URL = "http://127.0.0.1:8000"

API_KEY = "tomato_C3igdMbBdUT9hRrpr51pcNKAf1AiixQ6qQpGgJfG_xQ"

headers = {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
}


def test_endpoint(path):

    response = requests.get(
        BASE_URL + path,
        headers=headers,
        timeout=30
    )

    print("\nEndpoint:", path)
    print("Status:", response.status_code)

    try:
        print(json.dumps(response.json(), indent=4))
    except ValueError:
        print(response.text)


test_endpoint("/api/observability/summary")

test_endpoint("/api/observability/traces")

test_endpoint("/api/observability/providers")