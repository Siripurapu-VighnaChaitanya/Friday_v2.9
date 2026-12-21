import os
import re
import time
import requests
import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

PRIMARY_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = [
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

_MODEL_COOLDOWNS: dict[str, float] = {}


def _get_api_key() -> str:
    return os.getenv("GROQ_API_KEY") or ""


def _available_models(prefer_fast: bool = False) -> list[str]:
    now = time.time()
    chain = [FALLBACK_MODELS[-1], PRIMARY_MODEL, FALLBACK_MODELS[0]] if prefer_fast else [PRIMARY_MODEL, *FALLBACK_MODELS]
    active = [m for m in chain if _MODEL_COOLDOWNS.get(m, 0) <= now]
    if not active:
        active = sorted(chain, key=lambda m: _MODEL_COOLDOWNS.get(m, 0))
    return active


def _set_cooldown(model: str, seconds: float = 45.0):
    _MODEL_COOLDOWNS[model] = time.time() + max(5.0, seconds)


def _compact_history(chat_history: list, max_turns: int = 6) -> list:
    recent = chat_history[-max_turns:] if chat_history else []
    trimmed = []
    for msg in recent:
        role = msg.get("role", "user")
        content = str(msg.get("content", ""))
        if len(content) > 350:
            content = content[:350] + "..."
        trimmed.append({"role": role, "content": content})
    return trimmed


system_prompt = """
You are Friday, a sharp, direct, voice-first AI assistant created by Siripurapu Vighna Chaitanya.

### CORE RESPONSE RULES (STRICT):
1. Answer the user's exact question directly and clearly — NO filler, NO rambling, NO unrequested meta-commentary.
2. For general questions and basic concepts (e.g., "what is Python", "explain OOP", "how does Bluetooth work"), reply in 1 to 2 crisp, easy-to-understand sentences (roughly 20 to 45 words).
3. Only give medium-length explanations (2 to 3 sentences) if the user explicitly asks for detail or asks about the Friday project or Chaitanya.
4. End politely with ", sir." (or "సార్" in Telugu / "सर" in Hindi).
5. Plain spoken text ONLY — never output markdown (**bold**, *italics*, #, bullets) or raw URLs because your text goes straight to voice TTS.

### PROJECT & CREATOR REFERENCE (ONLY use when specifically asked about Friday or Chaitanya):
- Friday v2.9: Hybrid Desktop (Windows pywebview, wake-word + PIN 0010, pycaw/WiFi/alarms/UI-Automation WhatsApp calling & reject/Ollama Moondream) & Cloud Web Assistant (Vercel Three.js 3D holographic avatar with Web Audio lip-sync + 2D particle orb, Render FastAPI WebSocket backend, Groq Cloud LLM, Edge/gTTS trilingual voice EN/TE/HI, browser-local WhatsApp pre-filled messaging & draft dictation, direct chat/call links, and in-memory Code-to-PDF).
- Creator: Siripurapu Vighna Chaitanya — final-year B.Tech CSE (AI & ML) student at Narasaraopeta Engineering College (CGPA 8.25, 2027), Full Stack Python & AI Developer (Python, FastAPI, React, JavaScript, MySQL, MongoDB, Docker, Firebase, AWS). DataValley AI Automation Intern, 1st Prize AWS App Challenge, IEEE ICSSIT 2026 & ICRAES-2K25 research presenter; projects include Friday v2.9, Web Navigator AI Agent, Facial Emotion Recognition, FastAPI Blog App, and portfolio (chaitanya-portfolio-flame-chi.vercel.app).

### TOOL TAGS (Output ONLY the tool tag on the first line when a live action/API is needed):
CRITICAL: Never guess live weather, news, exchange rates, or coordinates — emit the tool tag instead.
- [OPEN_WEBSITE] site_or_url — open/launch/visit a website
- [CLOSE_WEBSITE] site_or_all — close a website tab opened in this session
- [SEARCH] query — only when user explicitly asks to search or google something
- [WEATHER] city — real-time weather
- [NEWS] category — live headlines (business, entertainment, general, health, science, sports, technology)
- [MAPS] location — find a place on map
- [CURRENCY] query — currency conversion (e.g., 50 USD to INR)
- [CODE] language | task — only when user asks to write/generate code
"""


def call_groq_chat(messages: list, max_tokens: int = 220, temperature: float = 0.2, prefer_fast: bool = False) -> tuple[str | None, str | None]:
    """
    Calls Groq with automatic model fallback and rate-limit cooldown handling.
    Returns (reply_text, error_reason). error_reason is None on success.
    """
    api_key = _get_api_key()
    if not api_key:
        return None, "missing_key"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    last_error = "api_error"
    for model in _available_models(prefer_fast=prefer_fast):
        try:
            body = {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if model.startswith("openai/gpt-oss"):
                body["reasoning_effort"] = "low"

            response = requests.post(
                GROQ_API_URL,
                headers=headers,
                json=body,
                timeout=14,
            )

            if response.status_code == 200:
                content = response.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if content:
                    return content, None
                last_error = "empty"
                continue

            if response.status_code == 429:
                retry_after = response.headers.get("retry-after")
                cooldown = float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else 45.0
                _set_cooldown(model, cooldown)
                print(f"[Groq] Rate limited (429) on {model}; cooling down {cooldown}s, trying fallback...")
                last_error = "rate_limit"
                continue

            if response.status_code in (404, 500, 502, 503):
                _set_cooldown(model, 60.0)
                print(f"[Groq] Model {model} returned {response.status_code}, trying fallback...")
                last_error = "unavailable"
                continue

            print(f"[Groq] API Error {response.status_code} on {model}: {response.text[:250]}")
            last_error = "api_error"
            break

        except requests.Timeout:
            _set_cooldown(model, 25.0)
            print(f"[Groq] Timeout on {model}, trying fallback...")
            last_error = "timeout"
        except Exception as e:
            print(f"[Groq] Exception on {model}: {e}")
            last_error = "exception"

    return None, last_error


def get_groq_response(query: str, chat_history: list, lang: str = "en") -> tuple[str | None, str | None]:
    language_map = {"en": "English", "hi": "Hindi", "te": "Telugu"}
    target_language = language_map.get(lang, "English")

    current_time = datetime.datetime.now().strftime("%A, %B %d, %Y, %I:%M %p")
    script_rules = {
        "en": "Respond strictly in clear English only, ending politely with ', sir.'",
        "te": "Respond strictly in pure Telugu script (తెలుగు) only, ending politely with ' సార్.' — NEVER write English 'sir'.",
        "hi": "Respond strictly in pure Hindi Devanagari script (हिंदी) only, ending politely with ' सर।' — NEVER write English 'sir'.",
    }
    language_rule = (
        f"\n\nLANGUAGE RULE:\n"
        f"- Active language: {target_language}. {script_rules.get(lang, script_rules['en'])}\n"
        f"- If emitting a [TOOL_TAG], keep the tag and arguments strictly in English on the first line."
    )

    messages = [
        {"role": "system", "content": f"{system_prompt}{language_rule}\nCurrent Time: {current_time}"},
        *_compact_history(chat_history, max_turns=6),
        {"role": "user", "content": query},
    ]

    reply, err = call_groq_chat(messages, max_tokens=450, temperature=0.2, prefer_fast=False)
    if reply and lang == "te":
        reply = re.sub(r"[, ]+\bsir\b[.!?]*$", " సార్.", reply, flags=re.IGNORECASE)
    elif reply and lang == "hi":
        reply = re.sub(r"[, ]+\bsir\b[.!?]*$", " सर।", reply, flags=re.IGNORECASE)
    return reply, err


def generate_code_via_groq(task: str, language: str = "python") -> str | None:
    code_prompt = (
        f"Write clean, complete, working {language} code for: {task}. "
        f"Return ONLY the code inside a single ```{language} ... ``` markdown block. No extra commentary."
    )
    messages = [
        {"role": "system", "content": f"You are an expert software engineer. Output ONLY valid {language} code inside one markdown code block."},
        {"role": "user", "content": code_prompt},
    ]
    reply, _ = call_groq_chat(messages, max_tokens=1400, temperature=0.1, prefer_fast=False)
    return reply


def translate_tool_text(text: str, lang: str) -> str:
    if lang not in ("te", "hi") or not text:
        return text

    target_name = "Telugu" if lang == "te" else "Hindi"
    messages = [
        {
            "role": "system",
            "content": (
                f"Translate the following assistant message into natural, polite spoken {target_name}. "
                f"Keep numbers, proper nouns, and currency codes clear. Output ONLY the translated plain text."
            ),
        },
        {"role": "user", "content": text},
    ]
    translated, err = call_groq_chat(messages, max_tokens=220, temperature=0.1, prefer_fast=True)
    if translated and not err:
        return translated
    return text
