import os
import time
import logging

logger = logging.getLogger("tomato.routing")

PROVIDERS = ["gemini", "groq"]

# In-memory latency measurements.
# These reset whenever the application restarts.
provider_latency = {
    "gemini": 5.0,
    "groq": 5.0
}

provider_latency_samples = {
    "gemini": 0,
    "groq": 0
}


def get_provider_cost(provider):
    input_rate = float(
        os.getenv(f"{provider.upper()}_INPUT_INR_PER_MILLION", "0")
    )

    output_rate = float(
        os.getenv(f"{provider.upper()}_OUTPUT_INR_PER_MILLION", "0")
    )

    return input_rate + output_rate


def record_provider_latency(provider, elapsed_seconds):
    if provider not in provider_latency:
        return

    old_value = provider_latency[provider]

    # Exponential moving average.
    # New measurements influence the average without erasing history.
    provider_latency[provider] = (
        0.7 * old_value + 0.3 * elapsed_seconds
    )

    provider_latency_samples[provider] += 1


def get_provider_order(routing_policy="cheapest"):

    policy = (routing_policy or "cheapest").lower()

    if policy == "cheapest":
        return sorted(
            PROVIDERS,
            key=lambda name: get_provider_cost(name)
        )

    if policy == "fastest":
        return sorted(
            PROVIDERS,
            key=lambda name: provider_latency[name]
        )

    if policy == "best_quality":
        configured = os.getenv(
            "QUALITY_PROVIDER_ORDER",
            "gemini,groq"
        )

        preferred = [
            name.strip().lower()
            for name in configured.split(",")
            if name.strip().lower() in PROVIDERS
        ]

        return preferred + [
            name for name in PROVIDERS
            if name not in preferred
        ]

    logger.warning(
        "Unknown routing policy '%s'; using cheapest.",
        policy
    )

    return get_provider_order("cheapest")

def resolve_provider_order(model, routing_policy):
    requested = (model or "auto").lower()

    # Explicit provider selection takes priority.
    if requested in PROVIDERS:
        return [requested] + [
            name for name in PROVIDERS
            if name != requested
        ]

    # "auto" and unknown model names follow the team's policy.
    return get_provider_order(routing_policy)