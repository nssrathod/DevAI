import os
import time
from dotenv import load_dotenv
from google import genai

load_dotenv()
print("API KEY =", os.getenv("GEMINI_API_KEY"))

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def ask_gemini(prompt: str, model="gemini-3.6-flash"):
    retries = 3

    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt
            )
            return response.text

        except Exception as e:
            print(f"\nAttempt {attempt + 1} failed:")
            print(type(e).__name__)
            print(e)

            if attempt < retries - 1:
                print("Retrying in 2 seconds...\n")
                time.sleep(2)
            else:
                raise