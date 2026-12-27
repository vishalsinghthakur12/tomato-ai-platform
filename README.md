# Tomato AI Platform

**An OpenAI-compatible AI gateway for routing, managing, and monitoring LLM requests.**

Tomato AI Platform is a Python/FastAPI project designed to provide a centralized gateway between application teams and multiple Large Language Model (LLM) providers.

Instead of connecting every application directly to an AI provider, teams can send requests through one API interface. The gateway is designed to manage provider selection, authentication, usage tracking, resilience, guardrails, caching, and AI-powered workflows.

## Project links

- **GitHub Repository:** https://github.com/vishalsinghthakur12/tomato-ai-platform
- **Live API:** [https://tomato-ai-platform-bra7.onrender.com/](https://tomato-ai-platform-bra7.onrender.com/)
- **API Documentation:** Add your verified Render URL followed by `/docs`.

## Key capabilities

The project includes modules for the following capabilities. Check each feature against the actual working implementation and tests before describing it as complete.

- OpenAI-compatible chat completion API.
- Multiple LLM provider adapters.
- Team API-key authentication.
- Provider routing policies.
- Provider fallback and retry handling.
- Rate limits and team usage budgets.
- Token and cost tracking.
- Semantic caching.
- Input guardrails and PII redaction.
- Structured JSON output validation.
- Prompt registry and version management.
- Evaluation dataset and model comparison.
- Streaming response support.
- Observability and request traces.
- Mock customer-support refund agent.

## Technology stack

- Python
- FastAPI
- SQLAlchemy
- Pydantic
- SQLite for the demonstration database
- Google Gemini API
- Groq API
- HTTPX
- NumPy
- JSON Schema

## Architecture overview

```text
Client Application
       |
       v
Tomato AI Gateway (FastAPI)
       |
       +---- API Key Authentication
       |
       +---- Rate Limits and Budgets
       |
       +---- Guardrails and Validation
       |
       +---- Semantic Cache
       |
       +---- Routing Policy
       |        |
       |        +---- Gemini Adapter
       |        |
       |        +---- Groq Adapter
       |
       +---- Fallback and Resilience
       |
       +---- Usage and Cost Tracking
       |
       +---- Observability and Traces
       |
       +---- Refund Agent and Mock Tools
```

## Local setup

### 1. Clone the repository

```bash
git clone https://github.com/vishalsinghthakur12/tomato-ai-platform.git
cd tomato-ai-platform
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and enter your own provider credentials.

Never commit `.env` or expose provider API keys.

### 5. Start the server

```bash
uvicorn main:app --reload
```

### 6. Open the API documentation

Visit:

```text
http://127.0.0.1:8000/docs
```

## Example API request

Endpoint:

```text
POST /v1/chat/completions
```

Example body:

```json
{
  "model": "auto",
  "messages": [
    {
      "role": "user",
      "content": "Explain what an AI gateway does."
    }
  ],
  "stream": false
}
```

Authenticate using the `X-API-Key` header with a team API key.

## Important API endpoints

| Endpoint | Purpose |
|---|---|
| `GET /health` | Health check |
| `GET /docs` | Interactive API documentation |
| `POST /v1/chat/completions` | Main chat completion endpoint |
| `POST /api/eval/team` | Create a demo team and API key |
| `GET /api/eval/providers` | List supported providers |
| `POST /api/refund-agent/chat` | Mock refund agent |
| `GET /api/observability/summary` | Usage summary |
| `GET /api/observability/traces` | Request traces |

Confirm each endpoint exists and works in your current build before submission.

## Testing

Run the tests from the repository root:

```bash
python -m pytest -q
```

Tests cover the modules available in the repository. Record the actual test results before claiming that the complete test suite passes.

## Deployment

The application is intended to be deployable as a Python web service using Uvicorn.

Deployment platform: Render.

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
- Health check: `/health`

Add the actual live service URL after verifying the deployment.

## Demo limitations

- Refund processing uses mock order data and does not issue real refunds.
- SQLite on a free ephemeral hosting instance is not durable storage.
- Provider availability and API usage depend on valid provider credentials and account limits.
- This project is a demonstration implementation and should not be treated as a production financial or payment system.

## Author

**Thakur Vishal Singh**

AI Engineering Project — Tomato AI Platform
