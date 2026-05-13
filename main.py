# main.py - Updated with language selection
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from google import genai
from google.genai import types
import json
import uvicorn
import os
import re
from dotenv import load_dotenv
from enum import Enum

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://localhost:3001","https://code-tutor-ai.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

GEMINI_API_KEY = os.getenv("GeminiApi")
if not GEMINI_API_KEY:
    raise RuntimeError("Missing environment variable: GeminiApi")

print(" API Key loaded successfully")

client = genai.Client(api_key=GEMINI_API_KEY)
print(" Gemini client created successfully")

# Language options
class LanguageMode(str, Enum):
    ENGLISH = "english"
    BANGLA = "bangla"
    BANGLA_ENGLISH = "bangla_english"

class CodeRequest(BaseModel):
    code: str
    language_mode: LanguageMode = LanguageMode.BANGLA_ENGLISH  # Default hybrid

def get_prompt(code: str, mode: LanguageMode) -> str:
    """Generate prompt based on selected language mode"""
    
    if mode == LanguageMode.ENGLISH:
        return f"""You are a friendly code tutor who explains in **Pure English**.

Rules:
1. Explain each line in simple, clear English
2. Be friendly and encouraging like a teacher
3. Give real-life examples when possible
4. Use simple language that beginners can understand

Example format:
{{"line_by_line": [
    {{"line": "print('Hello')", "explanation": "This prints 'Hello' to the console"}},
    {{"line": "x = 10", "explanation": "Creates a variable named x and stores the value 10 in it"}},
    {{"line": "for i in range(3):", "explanation": "This loop will run 3 times, each time with i having a different value (0, 1, 2)"}}
]}}

Now explain this code in English:
{code}

Return ONLY valid JSON. No markdown. No extra text."""

    elif mode == LanguageMode.BANGLA:
        return f"""You are a friendly code tutor who explains in **Pure Bangla (Bengali)**.

Rules:
1. Explain each line in simple Bangla using Bengali script
2. Be friendly and encouraging like a teacher
3. Give real-life examples when possible
4. Use proper Bengali grammar and vocabulary

Example format:
{{"line_by_line": [
    {{"line": "print('Hello')", "explanation": "এটি 'Hello' কনসোলে প্রদর্শন করে"}},
    {{"line": "x = 10", "explanation": "x নামে একটি চলক তৈরি করে এবং তাতে 10 মান সংরক্ষণ করে"}},
    {{"line": "for i in range(3):", "explanation": "এই লুপটি ৩ বার চলবে, প্রতিবার i ভিন্ন মান (0, 1, 2) নিবে"}}
]}}

Now explain this code in Bangla:
{code}

Return ONLY valid JSON. No markdown. No extra text."""

    else:  # BANGLA_ENGLISH (Hybrid)
        return f"""You are a friendly code tutor who explains in **Bangla + English (Banglish)**.

Rules:
1. Explain each line in simple Bangla (using Bengali script)
2. Keep technical terms in English (like 'function', 'loop', 'variable', 'array')
3. Write Bangla in Bengali script (e.g., "এটি একটি ফাংশন")
4. Be friendly and encouraging like a teacher
5. Give real-life examples when possible

Example format:
{{"line_by_line": [
    {{"line": "print('Hello')", "explanation": "এটি 'Hello' আউটপুট দেখায় - eta console e 'Hello' print korbe"}},
    {{"line": "x = 10", "explanation": "x নামে একটি ভেরিয়েবল তৈরি করে যার মান 10 - x namer ekta variable banano hoye jar value 10"}},
    {{"line": "for i in range(3):", "explanation": "এই লুপটি 3 বার চলবে - ei loop ti 3 bar cholbe"}}
]}}

Now explain this code in Bangla+English (Banglish):
{code}

Return ONLY valid JSON. No markdown. No extra text."""

@app.post("/explain")
async def explain_code(request: CodeRequest):
    print(f"\n📥 Received code: {request.code[:100]}...")
    print(f"🌐 Language mode: {request.language_mode}")
    
    try:
        # Get the appropriate prompt based on language selection
        prompt = get_prompt(request.code, request.language_mode)
        
        print(f"🤖 Calling Gemini API with {request.language_mode} prompt...")
        
        response = client.models.generate_content(
            model="models/gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
            )
        )
        
        print("📨 Received response from Gemini")
        
        # Clean the response
        text = response.text.strip()
        text = text.replace('```json', '').replace('```', '').strip()
        
        # Extract JSON
        json_match = re.search(r'\{.*\}', text, re.DOTALL)
        if json_match:
            text = json_match.group()
        
        result = json.loads(text)
        print("✅ Successfully parsed JSON response")
        
        # Add language mode to response
        result["language_mode"] = request.language_mode
        
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def root():
    return {"message": "Code Tutor AI API - Multi-language Support!", "available_languages": ["english", "bangla", "bangla_english"]}

@app.get("/health")
def health():
    return {"status": "ok", "model": "models/gemini-2.5-flash", "languages": ["english", "bangla", "bangla_english"]}

if __name__ == "__main__":
    print("🚀 Starting Code Tutor AI Backend with MULTI-LANGUAGE support...")
    print("📍 Server running at: http://127.0.0.1:8000")
    print("📖 API docs: http://127.0.0.1:8000/docs")
    print("🤖 Using model: models/gemini-2.5-flash")
    print("🌐 Available languages: English, Bangla, Bangla+English Hybrid")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)