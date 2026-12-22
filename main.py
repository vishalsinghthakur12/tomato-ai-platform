
from fastapi import FastAPI

# Create our Tomato application
app = FastAPI(
    title="Tomato AI Platform",
    description="Internal AI gateway for company teams",
    version="1.0.0"
)


# First endpoint: Home page
@app.get("/")
def home():

    return {
        "project": "Tomato AI Platform",
        "status": "Running",
        "message": "Welcome to Tomato AI Gateway"
    }


# Second endpoint: Health check
@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": "gateway"
    }


# Third endpoint: Show AI providers
@app.get("/api/eval/providers")
def get_providers():

    return {
        "providers": ["gemini", "groq"]
    }
