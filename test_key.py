import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

key = os.getenv("GOOGLE_API_KEY")

print(f"🔑 Checking Key...")

if not key:
    print("❌ Error: GOOGLE_API_KEY is missing from .env file!")
else:
    print(f"✅ Key found: {key[:5]}... (hidden)")

    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel('models/gemini-flash-latest')
        print("🧠 Pinging Google Brain...")
        response = model.generate_content("Say 'System Online' if you can hear me.")
        print(f"🤖 Response: {response.text}")
        print("✅ CONNECTION SUCCESSFUL!")
    except Exception as e:
        print(f"❌ Connection Failed: {e}")