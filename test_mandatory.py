
import os
import sys
import json
import requests

BASE_URL = os.getenv(
    "TOMATO_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

TIMEOUT = 90
PASSED = []
FAILED = []


def report(name, success, details=""):
    if success:
        PASSED.append(name)
        print(f"PASS: {name} {details}")
    else:
        FAILED.append(name)
        print(f"FAIL: {name} {details}")


def create_team(**settings):
    response = requests.post(
        f"{BASE_URL}/api/eval/team",
        json=settings or {},
        timeout=TIMEOUT
    )
    response.raise_for_status()
    data = response.json()

    if not data.get("api_key"):
        raise RuntimeError("Team registration did not return api_key")

    return data["api_key"]


def chat(
    key,
    model="auto",
    message="Explain what an API gateway does in two sentences.",
    extra_headers=None,
    **payload_options
):
    headers = {"X-API-Key": key}
    if extra_headers:
        headers.update(extra_headers)

    payload = {
        "model": model,
        "messages": [
            {"role": "user", "content": message}
        ],
        "temperature": 0,
        "max_tokens": 120
    }
    payload.update(payload_options)

    return requests.post(
        f"{BASE_URL}/v1/chat/completions",
        headers=headers,
        json=payload,
        timeout=TIMEOUT
    )


def main():
    print("\nTOMATO AI MANDATORY FEATURE TESTS")
    print("=" * 48)

    # 1. Health endpoint
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=10)
        report(
            "Health endpoint",
            r.status_code == 200,
            f"HTTP {r.status_code}"
        )
    except Exception as e:
        report("Health endpoint", False, str(e))
        print("Server is unavailable. Stop testing.")
        return

    # 2. Required provider hook
    try:
        r = requests.get(
            f"{BASE_URL}/api/eval/providers",
            timeout=10
        )
        data = r.json()
        providers = data.get("providers", [])
        ok = (
            r.status_code == 200
            and "gemini" in providers
            and "groq" in providers
        )
        report("Evaluation provider hook", ok, str(data))
    except Exception as e:
        report("Evaluation provider hook", False, str(e))

    # 3. Create a team with the required registration hook
    try:
        key = create_team(
            team_name="Mandatory Test Team",
            rpm=60,
            budget_inr=100,
            routing_policy="cheapest"
        )
        report("Team registration and API key", True)
    except Exception as e:
        report("Team registration and API key", False, str(e))
        print("Cannot run authenticated tests without a team key.")
        return

    # 4. Authentication
    try:
        r = chat(key, model="auto")
        report(
            "Team API-key authentication",
            r.status_code == 200,
            f"HTTP {r.status_code}"
        )
    except Exception as e:
        report("Team API-key authentication", False, str(e))

    # 5. Explicit provider requests
    for provider in ("gemini", "groq"):
        try:
            r = chat(key, model=provider)
            ok = r.status_code == 200
            details = f"HTTP {r.status_code}"

            if ok:
                body = r.json()
                details += f", model={body.get('model')}"

            report(f"{provider} provider request", ok, details)
        except Exception as e:
            report(f"{provider} provider request", False, str(e))

    # 6. Automatic/unknown model routing
    try:
        r = chat(key, model="auto")
        report(
            "Automatic model routing",
            r.status_code == 200,
            f"HTTP {r.status_code}"
        )
    except Exception as e:
        report("Automatic model routing", False, str(e))

    # 7. Chaos header
    try:
        r = chat(
            key,
            model="auto",
            extra_headers={
                "X-Tomato-Chaos": "fail-provider=gemini"
            }
        )
        report(
            "Chaos header request",
            r.status_code == 200,
            f"HTTP {r.status_code}"
        )
    except Exception as e:
        report("Chaos header request", False, str(e))

    # 8. Streaming response
    try:
        r = requests.post(
            f"{BASE_URL}/v1/chat/completions",
            headers={"X-API-Key": key},
            json={
                "model": "auto",
                "stream": True,
                "messages": [
                    {"role": "user", "content": "Say hello briefly."}
                ],
                "max_tokens": 80
            },
            stream=True,
            timeout=TIMEOUT
        )

        content_type = r.headers.get("content-type", "")
        first_events = []

        if r.status_code == 200:
            for line in r.iter_lines(decode_unicode=True):
                if line:
                    first_events.append(line)
                if len(first_events) >= 4:
                    break

        ok = (
            r.status_code == 200
            and "text/event-stream" in content_type
            and any("data:" in str(x) for x in first_events)
        )

        report(
            "Streaming SSE response",
            ok,
            f"HTTP {r.status_code}, content-type={content_type}"
        )
        r.close()
    except Exception as e:
        report("Streaming SSE response", False, str(e))

    # 9. JSON schema output validation
    schema_request = {
        "type": "json_schema",
        "json_schema": {
            "name": "simple_answer",
            "schema": {
                "type": "object",
                "properties": {
                    "answer": {"type": "string"}
                },
                "required": ["answer"],
                "additionalProperties": False
            }
        }
    }

    try:
        r = chat(
            key,
            model="auto",
            message='Return JSON with an "answer" string explaining APIs.',
            response_format=schema_request
        )

        ok = False
        details = f"HTTP {r.status_code}"

        if r.status_code == 200:
            content = r.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            ok = (
                isinstance(parsed, dict)
                and isinstance(parsed.get("answer"), str)
            )
            details += f", valid_schema={ok}"

        report("JSON schema output", ok, details)
    except Exception as e:
        report("JSON schema output", False, str(e))

    # 10. Blocked-topic policy on a separate team
    try:
        blocked_key = create_team(
            team_name="Guardrail Test Team",
            blocked_topics=["restrictedterm"],
            rpm=60,
            budget_inr=100
        )

        r = chat(
            blocked_key,
            message="Please explain restrictedterm."
        )

        report(
            "Blocked-topic guardrail",
            r.status_code == 403,
            f"HTTP {r.status_code}"
        )
    except Exception as e:
        report("Blocked-topic guardrail", False, str(e))

    # 11. Observability endpoints
    for endpoint in ("summary", "traces", "providers"):
        try:
            r = requests.get(
                f"{BASE_URL}/api/observability/{endpoint}",
                headers={"X-API-Key": key},
                timeout=15
            )

            report(
                f"Observability {endpoint}",
                r.status_code == 200,
                f"HTTP {r.status_code}"
            )
        except Exception as e:
            report(f"Observability {endpoint}", False, str(e))

    # Final report
    print("\n" + "=" * 48)
    print(f"PASSED: {len(PASSED)}")
    print(f"FAILED: {len(FAILED)}")

    if FAILED:
        print("\nFailures:")
        for name in FAILED:
            print("-", name)

        sys.exit(1)

    print("\nAll tests in this runner passed.")


if __name__ == "__main__":
    main()
