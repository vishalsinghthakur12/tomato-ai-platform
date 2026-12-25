import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")
EMBEDDING_MODEL = "gemini-embedding-001"


def create_embedding(text: str) -> list[float]:
    if not API_KEY:
        raise ValueError("GEMINI_API_KEY is missing.")

    if not text or not text.strip():
        raise ValueError("Cannot create an embedding from empty text.")

    client = genai.Client(api_key=API_KEY)

    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=text.strip()
    )

    return response.embeddings[0].values