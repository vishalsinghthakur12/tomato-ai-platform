import re


# Email address pattern
EMAIL_PATTERN = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

# Indian mobile number pattern.
# Supports:
# 9876543210
# +91 9876543210
# 91-9876543210
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
)

# Aadhaar-like 12-digit pattern.
# This checks format only; it does not verify an Aadhaar number.
AADHAAR_PATTERN = re.compile(
    r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"
)

# Indian PAN format.
# This checks format only; it does not verify a PAN.
PAN_PATTERN = re.compile(
    r"\b[A-Z]{5}\d{4}[A-Z]\b",
    re.IGNORECASE
)


def redact_pii(text: str) -> str:
    """
    Replace supported PII patterns with safe placeholders.
    """

    if not isinstance(text, str):
        return text

    text = EMAIL_PATTERN.sub(
        "[EMAIL_REDACTED]",
        text
    )

    text = PHONE_PATTERN.sub(
        "[PHONE_REDACTED]",
        text
    )

    text = AADHAAR_PATTERN.sub(
        "[AADHAAR_REDACTED]",
        text
    )

    text = PAN_PATTERN.sub(
        "[PAN_REDACTED]",
        text
    )

    return text


def check_blocked_topics(
    messages: list,
    blocked_topics: list
):
    """
    Check whether the team's blocked topics appear
    in any message.
    """

    import re

    for message in messages:
        content = message.get("content", "")

        if not isinstance(content, str):
            continue

        for topic in blocked_topics:
            if not topic or not topic.strip():
                continue

            pattern = (
                r"(?<!\w)"
                + re.escape(topic.strip())
                + r"(?!\w)"
            )

            if re.search(pattern, content, re.IGNORECASE):
                return topic

    return None


def sanitize_messages(messages: list) -> list:
    """
    Return a new list with PII redacted.
    Original messages remain unchanged.
    """

    sanitized = []

    for message in messages:
        safe_message = message.copy()

        content = safe_message.get("content")

        if isinstance(content, str):
            safe_message["content"] = redact_pii(content)

        elif isinstance(content, list):
            safe_message["content"] = [
                (
                    {
                        key: redact_pii(value)
                        if isinstance(value, str)
                        else value
                        for key, value in item.items()
                    }
                    if isinstance(item, dict)
                    else redact_pii(item)
                    if isinstance(item, str)
                    else item
                )
                for item in content
            ]

        elif isinstance(content, dict):
            safe_message["content"] = {
                key: redact_pii(value)
                if isinstance(value, str)
                else value
                for key, value in content.items()
            }

        sanitized.append(safe_message)

    return sanitized