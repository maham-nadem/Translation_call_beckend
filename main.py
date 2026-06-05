from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from deep_translator import GoogleTranslator
from langdetect import detect
from gtts import gTTS
import base64, os, json, random, string
from typing import Dict, List

app = FastAPI()

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Room system
rooms: Dict[str, List[WebSocket]] = {}

class TranslateRequest(BaseModel):
    text: str
    target_lang: str

def generate_code():
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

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

@app.get("/create-room")
def create_room():
    code = generate_code()
    rooms[code] = []
    return {"room_code": code}

@app.websocket("/ws/{room_code}/{lang}")
async def websocket_endpoint(websocket: WebSocket, room_code: str, lang: str):
    await websocket.accept()
    if room_code not in rooms:
        rooms[room_code] = []
    rooms[room_code].append({"ws": websocket, "lang": lang})
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            for member in rooms[room_code]:
                if member["ws"] != websocket:
                    translated = GoogleTranslator(source="auto", target=member["lang"]).translate(msg["text"])
                    tts = gTTS(text=translated, lang=member["lang"])
                    tts.save("room_output.mp3")
                    with open("room_output.mp3", "rb") as f:
                        audio_b64 = base64.b64encode(f.read()).decode()
                    await member["ws"].send_text(json.dumps({"translated": translated, "audio": audio_b64}))
    except WebSocketDisconnect:
        rooms[room_code] = [m for m in rooms[room_code] if m["ws"] != websocket]
