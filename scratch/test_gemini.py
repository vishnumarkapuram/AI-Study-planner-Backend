import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"Testing API Key: {api_key[:10]}...")

try:
    genai.configure(api_key=api_key)
    print("Configured client.")
    print("Listing models:")
    for m in genai.list_models():
        print(f" - {m.name} supports {m.supported_generation_methods}")
except Exception as e:
    print(f"Error occurred: {e}")
