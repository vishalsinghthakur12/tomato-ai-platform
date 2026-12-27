# Tomato AI Platform — Architecture

## 1. Overview

Tomato AI Platform is a centralized LLM gateway built using FastAPI.

It provides a common API interface for client applications to access
multiple LLM providers.

## 2. Request lifecycle

1. A client sends a chat completion request.
2. The gateway authenticates the team API key.
3. Team limits and request policies are checked.
4. Input guardrails are applied.
5. The semantic cache is checked where supported.
6. The routing policy selects a provider.
7. The provider adapter executes the request.
8. Fallback and retry mechanisms handle eligible failures.
9. Usage and cost information are recorded.
10. The response is returned to the client.

## 3. Provider abstraction

Provider-specific code is separated into adapters.

This allows the gateway to expose one client-facing API while
supporting multiple LLM providers.

## 4. Security

- Team API-key authentication.
- API keys stored as hashes.
- Environment-based provider credentials.
- Input PII redaction.
- Blocked-topic checks.
- No raw provider credentials in logs.

## 5. Reliability

The project contains routing, retry, fallback, and circuit-breaker
components. Their actual integration and behavior should be verified
using the test suite.

## 6. Observability

Request traces are designed to capture provider, model, status,
token usage, cost, latency, cache, and fallback information.

## 7. Refund agent

The refund agent uses mock order data and allowlisted application tools.
LLM communication is routed through the central gateway.
It does not execute real financial transactions.

## 8. Storage

The demonstration version uses SQLAlchemy with SQLite.
For durable production deployment, use a persistent database and
appropriate database migrations.