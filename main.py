from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from deep_translator import GoogleTranslator
from langdetect import detect
from gtts import gTTS
import base64, os

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class TranslateRequest(BaseModel):
    text: str
    target_lang: str

@app.get("/")
def home():
    return {"status": "Translation API Running!"}

@app.post("/translate")
def translate(req: TranslateRequest):
    detected = detect(req.text)
    translated = GoogleTranslator(source="auto", target=req.target_lang).translate(req.text)
    return {"original": req.text, "detected_language": detected, "translated": translated}

@app.post("/translate-voice")
def translate_voice(req: TranslateRequest):
    translated = GoogleTranslator(source="auto", target=req.target_lang).translate(req.text)
    tts = gTTS(text=translated, lang=req.target_lang)
    tts.save("output.mp3")
    with open("output.mp3", "rb") as f:
        audio_base64 = base64.b64encode(f.read()).decode()
    return {"translated": translated, "audio_base64": audio_base64}
