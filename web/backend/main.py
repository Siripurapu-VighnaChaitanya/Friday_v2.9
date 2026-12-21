import json
import time
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from core.web_mode_manager import handle_web_query
from services.web_tts import synthesize_speech_base64
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

app = FastAPI(title="Friday AI Web Backend", version="2.9")

# Enable Cross-Origin Resource Sharing for Vercel and local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Per-session anti-spam / quota guard
MIN_QUERY_INTERVAL_SEC = 0.7
MAX_QUERIES_PER_MIN = 25


@app.get("/")
def read_root():
    return {
        "status": "online",
        "system": "Friday AI Cloud Backend v2.9",
        "creator": "Siripurapu Vighna Chaitanya",
        "endpoints": {
            "health": "/health",
            "websocket": "/ws",
        },
    }


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "friday-backend", "version": "2.9"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    chat_history: list[dict] = []
    session_state: dict = {
        "pending_whatsapp_msg": None,
        "pending_whatsapp_contact": None,
    }
    request_timestamps: list[float] = []
    last_query_time = 0.0

    # Send initial connected greeting
    await websocket.send_json({
        "type": "state",
        "state": "idle",
        "text": "Friday Web Assistant is online, sir. Tap the microphone, click a quick prompt, or type below.",
    })

    try:
        while True:
            data_raw = await websocket.receive_text()
            try:
                data = json.loads(data_raw)
            except json.JSONDecodeError:
                continue

            msg_type = data.get("type", "query")

            # Keepalive heartbeat for cloud hosting (Render idle timeout protection)
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
                continue

            user_text = str(data.get("text", "")).strip()
            user_lang = data.get("lang", "en")
            if user_lang not in ("en", "te", "hi"):
                user_lang = "en"
            open_tabs_raw = data.get("open_tabs")
            open_tabs = open_tabs_raw if isinstance(open_tabs_raw, list) else []
            contacts_raw = data.get("contacts")
            contacts = contacts_raw if isinstance(contacts_raw, list) else []

            if not user_text:
                continue

            # Guard against overly long inputs
            if len(user_text) > 1000:
                user_text = user_text[:1000]

            # Per-session soft rate limit to protect Groq quota
            now = time.time()
            request_timestamps = [ts for ts in request_timestamps if now - ts < 60.0]
            if (now - last_query_time) < MIN_QUERY_INTERVAL_SEC or len(request_timestamps) >= MAX_QUERIES_PER_MIN:
                await websocket.send_json({
                    "type": "response",
                    "state": "idle",
                    "text": "Please slow down slightly so I can keep responses reliable for everyone, sir.",
                    "audio": None,
                })
                continue

            last_query_time = now
            request_timestamps.append(now)

            # 1. Broadcast "thinking" state
            await websocket.send_json({
                "type": "state",
                "state": "thinking",
                "text": user_text,
            })

            # 2. Process query off the event loop so sync HTTP calls don't block other clients
            try:
                result = await asyncio.to_thread(
                    handle_web_query,
                    user_text,
                    chat_history,
                    user_lang,
                    open_tabs,
                    contacts,
                    session_state,
                )
            except Exception as e:
                print(f"[WebSocket] Query handler error: {e}")
                result = {"text": "Sorry sir, I encountered an unexpected issue processing that request.", "skip_history": True}

            spoken_text = result.get("text", "I am ready, sir.")
            pdf_data = result.get("pdf")
            code_data = result.get("code")
            action_data = result.get("action")

            # Update rolling memory buffer (skip errors/rate-limit notices)
            if not result.get("skip_history"):
                chat_history.append({"role": "user", "content": user_text})
                chat_history.append({"role": "assistant", "content": spoken_text})
                if len(chat_history) > 8:
                    chat_history = chat_history[-8:]

            # 3. Generate neural speech
            audio_base64 = await synthesize_speech_base64(spoken_text, lang=user_lang)

            # 4. Broadcast "speaking" with speech audio, optional PDF, code preview, and browser action
            payload = {
                "type": "response",
                "state": "speaking" if audio_base64 else "idle",
                "text": spoken_text,
                "audio": audio_base64,
                "pdf": pdf_data,
                "code": code_data,
                "action": action_data,
            }
            await websocket.send_json(payload)

    except WebSocketDisconnect:
        print("[WebSocket] Client disconnected cleanly.")
    except Exception as e:
        print(f"[WebSocket] Error: {e}")
