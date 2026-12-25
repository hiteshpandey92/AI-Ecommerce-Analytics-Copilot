
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: API key not found in .env")
else:
    try:
        client = genai.Client(api_key=api_key)

        print("\nAvailable Gemini models:\n")

        for model in client.models.list():
            methods = model.supported_actions or []

            if "generateContent" in methods:
                print(model.name)

    except Exception as error:
        print("ERROR:")
        print(error)
