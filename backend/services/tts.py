import threading
import tempfile
import os
import time
import pygame
import asyncio
import audioop
import edge_tts
import re
from gtts import gTTS
from services.ui_server import update_ui_state, broadcast_amplitude

IS_SPEAKING = False
STOP_REQUESTED = False
CURRENT_TEXT = ""
_lock = threading.Lock()

# ================= VOICE MAPPING =================
VOICES = {
    "en": "en-US-GuyNeural",
    "te": "te-IN-MohanNeural",
    "hi": "hi-IN-MadhurNeural"
}

pygame.mixer.init()

# ================= AUDIO ENVELOPE HELPER (REAL LIP-SYNC) =================
def _extract_audio_envelope(audio_path: str, step_ms: int = 50) -> list[float]:
    """
    Decodes the generated MP3 via pygame.mixer.Sound and computes normalized RMS
    loudness values every `step_ms` milliseconds for real audio-driven 3D lip-sync.
    Zero extra packages required.
    """
    try:
        mixer_info = pygame.mixer.get_init()
        if not mixer_info:
            return []
        freq, fmt, channels = mixer_info
        sample_width = abs(fmt) // 8
        bytes_per_sec = freq * channels * sample_width
        chunk_bytes = max(sample_width * channels, int(bytes_per_sec * (step_ms / 1000.0)))

        snd = pygame.mixer.Sound(audio_path)
        raw = snd.get_raw()
        if not raw:
            return []

        rms_values = []
        peak = 1
        for i in range(0, len(raw), chunk_bytes):
            chunk = raw[i:i + chunk_bytes]
            if len(chunk) < sample_width * channels:
                break
            rms = audioop.rms(chunk, sample_width)
            rms_values.append(rms)
            if rms > peak:
                peak = rms

        # Normalize against peak loudness with mild noise gate so mouth closes in pauses
        env = []
        for rms in rms_values:
            norm = rms / float(peak)
            env.append(0.0 if norm < 0.08 else min(1.0, norm * 1.15))
        return env
    except Exception as e:
        print(f"[TTS] Lip-sync envelope fallback: {e}")
        return []


# ================= STOP SPEAKING =================
def stop_speaking():
    global STOP_REQUESTED, IS_SPEAKING, CURRENT_TEXT
    STOP_REQUESTED = True
    CURRENT_TEXT = ""
    try:
        pygame.mixer.music.stop()
        pygame.mixer.music.unload() # Force unload on Windows to clear buffer
    except Exception:
        pass
    IS_SPEAKING = False # Reset immediately to allow new commands
    broadcast_amplitude(0.0)
    update_ui_state("idle")

# ================= ASYNC EDGE-TTS HELPER =================
async def _generate_edge_tts(text, voice, output_path):
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)

# ================= SPEAK =================
def speak(text, lang="en"):
    global IS_SPEAKING, STOP_REQUESTED

    if not text:
        return

    # 🛡️ CODE & MARKDOWN SAFETY GUARDS
    # Automatically strip anything starting from triple backticks to the end
    if "```" in text:
        text = text.split("```")[0].strip()
        if not text:
            text = "I have saved the code to your desktop, sir."
    
    # Strip any dangling tool tags
    for tag in [
        "[CODE]", "[VISION]", "[SEARCH]", "[WEATHER]", "[NEWS]", "[MAPS]",
        "[CURRENCY]", "[REMINDER]", "[SYSTEM]", "[WHATSAPP]", "[WHATSAPP_DRAFT]",
        "[WHATSAPP_CHAT]", "[WHATSAPP_CALL]", "[WHATSAPP_VIDEO]", "[WHATSAPP_ADD]",
        "[WHATSAPP_REJECT]",
    ]:
        text = text.replace(tag, "")

    # Clean markdown formatting so TTS does not read "asterisk asterisk", "hash", etc.
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)       # **bold** -> bold
    text = re.sub(r'\*(.*?)\*', r'\1', text)           # *italic* -> italic
    text = re.sub(r'__(.*?)__', r'\1', text)           # __bold__ -> bold
    text = re.sub(r'_(.*?)_', r'\1', text)             # _italic_ -> italic
    text = re.sub(r'~~(.*?)~~', r'\1', text)           # ~~strike~~ -> strike
    text = re.sub(r'#+\s*', '', text)                  # ### Header -> Header
    text = re.sub(r'^\s*[-*•+]\s+', '', text, flags=re.MULTILINE) # Bullets
    text = text.replace('*', '').replace('`', '').replace('~', '').replace('#', '')

    # Heuristic for naked code (missing backticks)
    lines = text.split("\n")
    clean_lines = []
    for line in lines:
        code_indicators = sum(1 for char in line if char in "{}();[]")
        # If a line looks like code, we cut the speech there
        if code_indicators > 3 and len(line) < 100:
            break
        clean_lines.append(line)
    
    text = "\n".join(clean_lines).strip()
    text = re.sub(r'[ \t]+', ' ', text).strip()
    
    if not text:
        text = "I have saved the code to your desktop, sir."

    print("Friday:", text)

    global CURRENT_TEXT
    CURRENT_TEXT = text.lower()
    IS_SPEAKING = True
    STOP_REQUESTED = False
    update_ui_state("thinking")  # Show "thinking" while audio is being generated

    def _run():
        global IS_SPEAKING, STOP_REQUESTED, CURRENT_TEXT
        
        with _lock:
            audio_path = None
            try:
                if STOP_REQUESTED:
                    return

                # 1️⃣ CREATE TEMP FILE
                with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as f:
                    audio_path = f.name

                # 2️⃣ TRY EDGE-TTS (PREMIUM)
                success = False
                try:
                    voice = VOICES.get(lang, VOICES["en"])
                    asyncio.run(_generate_edge_tts(text, voice, audio_path))
                    success = True
                except Exception as e:
                    print(f"⚠️ Edge-TTS failed, falling back to gTTS: {e}")
                    success = False

                if STOP_REQUESTED:
                    return

                # 3️⃣ FALLBACK TO gTTS (STANDARD)
                if not success:
                    tts = gTTS(text=text, lang=lang)
                    tts.save(audio_path)

                if STOP_REQUESTED:
                    return

                # 4. PLAYBACK - Extract real RMS envelope & broadcast 'speaking' synced to audio
                step_ms = 50
                envelope = _extract_audio_envelope(audio_path, step_ms=step_ms)
                pygame.mixer.music.load(audio_path)
                if STOP_REQUESTED:
                    return
                update_ui_state("speaking", message=text)
                pygame.mixer.music.play()
                last_idx = -1

                while pygame.mixer.music.get_busy():
                    if STOP_REQUESTED:
                        pygame.mixer.music.stop()
                        break
                    if envelope:
                        pos_ms = pygame.mixer.music.get_pos()
                        if pos_ms >= 0:
                            idx = min(len(envelope) - 1, pos_ms // step_ms)
                            if idx != last_idx:
                                last_idx = idx
                                broadcast_amplitude(envelope[idx])
                    time.sleep(0.03)

                broadcast_amplitude(0.0)

                # Clear speaking flag right after audio ends so next single-word command works fast
                IS_SPEAKING = False
                CURRENT_TEXT = ""

                # Short interruptible echo-settle pause
                settle_end = time.time() + 0.6
                while not STOP_REQUESTED and time.time() < settle_end:
                    time.sleep(0.05)

            except Exception as e:
                print("❌ TTS Error:", e)

            finally:
                if audio_path and os.path.exists(audio_path):
                    try:
                        pygame.mixer.music.unload()
                        os.remove(audio_path)
                    except:
                        pass
                IS_SPEAKING = False
                CURRENT_TEXT = ""
                update_ui_state("idle")

    threading.Thread(target=_run, daemon=True).start()

def wait_for_speech():
    """
    Blocks until Friday finishes speaking and adds a significant settlement delay.
    """
    while IS_SPEAKING:
        time.sleep(0.1)
    time.sleep(1.2) # Stronger buffer for Windows/Mic echo to prevent self-hearing
