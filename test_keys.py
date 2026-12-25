import os
from dotenv import load_dotenv

load_dotenv()

gemini_key = os.getenv("GEMINI_API_KEY")
groq_key = os.getenv("GROQ_API_KEY")

print("Gemini key loaded:", bool(gemini_key))
print("Groq key loaded:", bool(groq_key))