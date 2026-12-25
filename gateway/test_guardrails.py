from gateway.guardrails import (
    redact_pii,
    check_blocked_topics,
    sanitize_messages
)


print("\nTEST 1: Email redaction")

text = "Contact me at rahul@example.com"

print("Original:", text)
print("Sanitized:", redact_pii(text))


print("\nTEST 2: Phone redaction")

text = "My phone number is 9876543210"

print("Original:", text)
print("Sanitized:", redact_pii(text))


print("\nTEST 3: Aadhaar-like redaction")

text = "My number is 2345 6789 0123"

print("Original:", text)
print("Sanitized:", redact_pii(text))


print("\nTEST 4: PAN-like redaction")

text = "My PAN is ABCDE1234F"

print("Original:", text)
print("Sanitized:", redact_pii(text))


print("\nTEST 5: Blocked topic")

messages = [
    {
        "role": "user",
        "content": "Tell me about politics in India"
    }
]

blocked = check_blocked_topics(
    messages,
    ["politics"]
)

print("Blocked topic found:", blocked)


print("\nTEST 6: Combined message")

messages = [
    {
        "role": "user",
        "content": (
            "My email is rahul@example.com "
            "and my phone number is 9876543210"
        )
    }
]

safe_messages = sanitize_messages(messages)

print("Sanitized message:", safe_messages)