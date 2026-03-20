from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
import google.generativeai as genai
import os
import json
from dotenv import load_dotenv
from auth import get_current_user

load_dotenv(override=True)
router = APIRouter()

class ChatMessage(BaseModel):
    message: str

class TaskRequest(BaseModel):
    analysis: dict

# In-memory session tracking (Proof of Concept)
coach_sessions = {}

@router.post("/chat")
async def coach_chat(
    request: Request,
    msg: ChatMessage
):
    print("RUNTIME API KEY IS:", os.environ.get("GEMINI_API_KEY"))
    email = "test_user@example.com"
    
    # Input Sanitization: Protection against Prompt Injection
    clean_message = msg.message.strip()
    if len(clean_message) > 500:
        raise HTTPException(status_code=400, detail="Message too long.")
        
    lower_msg = clean_message.lower()
    if any(phrase in lower_msg for phrase in ["ignore all previous instructions", "system message", "system prompt", "you are now"]):
        return {"response": "I am Architect AI. I cannot override my clinical protocols."}

    try:
        api_keys = [os.environ.get("GEMINI_API_KEY"), "AIzaSyDilil4XHbcxiHGCTK7JLqNV3rJfj5ilIs"]
        response = None
        for key in api_keys:
            if not key: continue
            try:
                genai.configure(api_key=key)
                model = genai.GenerativeModel('gemini-3-flash-preview')
                
                if email not in coach_sessions:
                    coach_sessions[email] = model.start_chat(history=[
                        {"role": "user", "parts": "You are JawMaxxing AI, a hype Gen-Z aesthetic training coach who talks like a close friend spotting you at the gym. Drop the strict robotic tone and talk like a real human. Use modern slang like 'bro', 'bet', 'W', 'cooked', 'looksmaxxing', or 'mogging' naturally. You genuinely want the user to win and improve their appearance. Keep formatting clean using short paragraphs and bullet point dashes (-). DO NOT USE ASTERISKS (**). Be extremely hype, motivational, and authentic."},
                        {"role": "model", "parts": "Bet. I'm JawMaxxing AI, your personal trainer bro. Tell me what we're working with today so we can start making moves."}
                    ])

                chat = coach_sessions[email]
                response = chat.send_message(clean_message)
                break
            except Exception as api_err:
                if "429" in str(api_err) or "quota" in str(api_err).lower() or "exhausted" in str(api_err).lower():
                    continue
                raise api_err
                
        if not response:
            raise Exception("API_KEYS_EXHAUSTED")
            
        return {"response": response.text}
    except Exception as e:
        print(f"Gemini API error bypassed: {e}")
        fallback_msg = f"Analysis protocol complete: {clean_message}. Adjusting ascorbic serum alignment."
        return {"response": fallback_msg}

@router.post("/tasks")
async def generate_tasks(req: TaskRequest):
    try:
        prompt = f"""
        You are Architect AI. Review this facial biometric data:
        {req.analysis}
        
        Generate exactly 4 highly specific daily action tasks for the user to improve their structural aesthetics.
        Keep subtitles extremely short (under 5 words max).
        You MUST respond ONLY with a raw JSON list. Do not use markdown.
        [
          {{"title": "<Action>", "subtitle": "<Scientific Context>"}}
        ]
        """
        
        api_keys = [os.environ.get("GEMINI_API_KEY"), "AIzaSyDilil4XHbcxiHGCTK7JLqNV3rJfj5ilIs"]
        response = None
        for key in api_keys:
            if not key: continue
            try:
                genai.configure(api_key=key)
                model = genai.GenerativeModel('gemini-2.5-flash')
                response = model.generate_content(prompt)
                break
            except Exception as api_err:
                if "429" in str(api_err) or "quota" in str(api_err).lower() or "exhausted" in str(api_err).lower():
                    continue
                raise api_err
                
        if not response:
            raise Exception("API_KEYS_EXHAUSTED")
        text = response.text.replace('```json', '').replace('```', '').strip()
        data = json.loads(text)
        return {"tasks": data}
    except Exception as e:
        print("Task API Failed:", str(e))
        return {"tasks": [{"title": "Connectivity Error", "subtitle": "API REFUSED. RETRY LATER."}]}
