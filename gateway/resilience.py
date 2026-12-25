import time
import logging

logger = logging.getLogger("tomato.resilience")

# These values are temporary development settings.
MAX_RETRIES = 2
FAILURE_THRESHOLD = 3
COOLDOWN_SECONDS = 30

# In-memory health information.
provider_health = {
    "gemini": {
        "failures": 0,
        "open_until": 0
    },
    "groq": {
        "failures": 0,
        "open_until": 0
    }
}


def is_provider_available(provider: str) -> bool:
    """Check whether a provider's circuit breaker is open."""

    health = provider_health[provider]

    if time.time() < health["open_until"]:
        return False

    return True


def record_success(provider: str):
    """Reset the failure count after a successful request."""

    provider_health[provider]["failures"] = 0
    provider_health[provider]["open_until"] = 0


def record_failure(provider: str):
    """Record a failure and open the circuit if necessary."""

    health = provider_health[provider]
    health["failures"] += 1

    logger.warning(
        "%s failed. Consecutive failures: %s",
        provider,
        health["failures"]
    )

    if health["failures"] >= FAILURE_THRESHOLD:
        health["open_until"] = time.time() + COOLDOWN_SECONDS

        logger.error(
            "Circuit opened for %s for %s seconds",
            provider,
            COOLDOWN_SECONDS
        )


def call_with_retry(provider: str, provider_function, messages, max_tokens):
    """Try a provider more than once before giving up."""

    last_error = None

    for attempt in range(MAX_RETRIES):
        try:
            result = provider_function(
                messages=messages,
                max_tokens=max_tokens
            )

            record_success(provider)
            return result

        except Exception as error:
            last_error = error
            record_failure(provider)

    logger.warning(
        "%s attempt %s failed. Error type: %s",
        provider,
        attempt + 1,
        type(error).__name__
    )
    if attempt < MAX_RETRIES - 1:
            time.sleep(0.5 * (2 ** attempt))

    raise RuntimeError(
        f"{provider} failed after {MAX_RETRIES} attempts"
    ) from last_error