import asyncio
import time
import edge_tts
import base64
import tempfile
import os
import re
from gtts import gTTS

VOICES = {
    "en": "en-US-GuyNeural",
    "te": "te-IN-MohanNeural",
    "hi": "hi-IN-MadhurNeural",
}

# If Edge-TTS fails with 403 (e.g. clock skew or Bing token block), skip retrying briefly
_EDGE_COOLDOWN_UNTIL = 0.0


def clean_speech_text(text: str) -> str:
    """Cleans markdown symbols, raw URLs, code blocks, and tool tags from spoken text."""
    if not text:
        return ""

    if "```" in text:
        text = text.split("```")[0].strip()
        if not text:
            text = "I have generated the code PDF for you, sir."

    for tag in [
        "[CODE]", "[VISION]", "[SEARCH]", "[WEATHER]", "[NEWS]",
        "[MAPS]", "[CURRENCY]", "[REMINDER]", "[SYSTEM]", "[WHATSAPP]",
        "[OPEN_WEBSITE]",
    ]:
        text = text.replace(tag, "")

    # Strip raw URLs so TTS never reads "https colon slash slash..."
    text = re.sub(r'https?://\S+', '', text)

    # Clean markdown formatting
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'__(.*?)__', r'\1', text)
    text = re.sub(r'_(.*?)_', r'\1', text)
    text = re.sub(r'~~(.*?)~~', r'\1', text)
    text = re.sub(r'#+\s*', '', text)
    text = re.sub(r'^\s*[-*•+]\s+', '', text, flags=re.MULTILINE)
    # Normalize Unicode hyphens/dashes for clean TTS pronunciation
    text = text.replace('\u2011', '-').replace('\u2013', '-').replace('\u2014', ', ')
    text = text.replace('*', '').replace('`', '').replace('~', '').replace('#', '')
    text = re.sub(r'[ \t]+', ' ', text).strip()
    return text


def _save_gtts_sync(text: str, lang: str, out_path: str):
    tts_lang = lang if lang in ("en", "te", "hi") else "en"
    tts = gTTS(text=text, lang=tts_lang)
    tts.save(out_path)


async def synthesize_speech_base64(text: str, lang: str = "en") -> str | None:
    """
    Synthesizes speech using Edge-TTS with automatic gTTS fallback, returning a base64 MP3 string.
    """
    global _EDGE_COOLDOWN_UNTIL
    clean_text = clean_speech_text(text)
    if not clean_text:
        return None

    voice = VOICES.get(lang, VOICES["en"])
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
            temp_path = f.name

        synthesized = False

        # 1. Try Edge-TTS first (unless cooling down after 403/block)
        if time.time() >= _EDGE_COOLDOWN_UNTIL:
            try:
                communicate = edge_tts.Communicate(clean_text, voice)
                await asyncio.wait_for(communicate.save(temp_path), timeout=10.0)
                if os.path.exists(temp_path) and os.path.getsize(temp_path) > 0:
                    synthesized = True
            except Exception as edge_err:
                err_str = str(edge_err)
                if "403" in err_str:
                    _EDGE_COOLDOWN_UNTIL = time.time() + 300.0
                print(f"[Web TTS] Edge-TTS failed ({edge_err}); falling back to gTTS...")

        # 2. Fallback to gTTS
        if not synthesized:
            await asyncio.wait_for(
                asyncio.to_thread(_save_gtts_sync, clean_text, lang, temp_path),
                timeout=22.0,
            )

        if not os.path.exists(temp_path) or os.path.getsize(temp_path) == 0:
            return None

        with open(temp_path, "rb") as f:
            audio_bytes = f.read()

        base64_audio = base64.b64encode(audio_bytes).decode("utf-8")
        return f"data:audio/mp3;base64,{base64_audio}"

    except asyncio.TimeoutError:
        print("[Web TTS] Synthesis timed out.")
        return None
    except Exception as e:
        print(f"[Web TTS] Fallback Error: {e}")
        return None
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass
