
from gateway.guardrails import (
    sanitize_messages,
    redact_pii,
    check_blocked_topics
)

messages = [
    {
        "role": "user",
        "content": (
            "Contact me at vishal@example.com "
            "or call 9876543210."
        )
    }
]

sanitized = sanitize_messages(messages)

print("Original:", messages)
print("Sanitized:", sanitized)

assert "vishal@example.com" not in str(sanitized)
assert "9876543210" not in str(sanitized)

print("PASS: Email and phone redaction")

text = "My PAN is ABCDE1234F"

redacted = redact_pii(text)

assert "ABCDE1234F" not in redacted

print("PASS: PAN redaction")

blocked = check_blocked_topics(
    [{"role": "user", "content": "This contains restrictedterm"}],
    ["restrictedterm"]
)

assert blocked

print("PASS: Blocked-topic detection")
