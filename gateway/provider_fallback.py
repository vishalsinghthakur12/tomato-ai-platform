import logging
import time

from gateway.routing_policy import record_provider_latency

logger = logging.getLogger("tomato.fallback")

MAX_ATTEMPTS_PER_PROVIDER = 2


def call_provider_with_fallback(
    provider_order,
    provider_functions,
    messages,
    max_tokens=500,
    chaos_provider=None
):
    failures = []

    for provider in provider_order:

        if provider not in provider_functions:
            continue

        # Chaos mode: deliberately fail the selected provider.
        if chaos_provider == provider:
            logger.warning(
                "Chaos test: deliberately failing provider=%s",
                provider
            )

            failures.append({
                "provider": provider,
                "reason": "chaos_test"
            })

            continue

        for attempt in range(MAX_ATTEMPTS_PER_PROVIDER):

            start = time.perf_counter()

            try:
                result = provider_functions[provider](
                    messages=messages,
                    max_tokens=max_tokens
                )

                elapsed = time.perf_counter() - start

                record_provider_latency(
                    provider,
                    elapsed
                )

                result["fallback_used"] = len(failures) > 0
                result["failed_providers"] = failures

                return result

            except Exception as error:

                elapsed = time.perf_counter() - start

                record_provider_latency(
                    provider,
                    elapsed
                )

                logger.warning(
                    "Provider failed: provider=%s attempt=%s error=%s",
                    provider,
                    attempt + 1,
                    type(error).__name__
                )

                failures.append({
                    "provider": provider,
                    "reason": type(error).__name__
                })

    raise RuntimeError(
        "All configured providers failed."
    )