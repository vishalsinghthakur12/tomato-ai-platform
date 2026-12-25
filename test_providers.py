from gateway.providers.gemini import (
    generate_response as ask_gemini
)

from gateway.providers.groq import (
    generate_response as ask_groq
)

question = [
    {
        "role": "user",
        "content": "Explain artificial intelligence in three simple sentences.",
    }
]


print("\nTesting Gemini...")
try:
    answer = ask_gemini(question)
    print("Gemini response:", answer)
    print("Gemini connection: SUCCESS")
except Exception as error:
    print("Gemini connection: FAILED")
    print("Error:", error)

print("\nTesting Groq...")
try:
    answer = ask_groq(question)
    print("Groq response:", answer)
    print("Groq connection: SUCCESS")
except Exception as error:
    print("Groq connection: FAILED")
    print("Error:", error)