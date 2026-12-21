# command_listener.py
import speech_recognition as sr
import time
from services.ui_server import update_ui_state

recognizer = sr.Recognizer()

# ================= TUNED DEFAULTS =================
# These are overridden dynamically inside listen_for_command()
recognizer.pause_threshold = 0.8
recognizer.energy_threshold = 250
recognizer.dynamic_energy_threshold = False  # We control threshold manually for precision

from utils.constants import is_stop_command, is_cancel_command, is_exit_command, match_interrupt_command, FRIDAY_PROMPTS

def listen_for_command(lang="en"):
    """
    Dual-mode listener:
      - While speaking: SHORT listen window, accepts STOP, CANCEL, and EXIT commands
      - Normal mode: Full listen window for any command
    """
    from services import tts
    from core import offline_engine
    was_speaking = tts.IS_SPEAKING
    contact_mode = bool(offline_engine.PENDING_WHATSAPP_CONTACT)
    english_slot_mode = bool(
        offline_engine.PENDING_WHATSAPP_CONTACT
        or offline_engine.PENDING_WHATSAPP_MSG
        or offline_engine.PENDING_CODE_DATA
        or getattr(offline_engine, "PENDING_WEBSITE_ACTION", None)
    )

    with sr.Microphone() as source:

        # Only update UI to 'listening' if we are NOT currently speaking
        if not was_speaking:
            update_ui_state("listening")

        # ---- DYNAMIC SENSITIVITY ----
        if was_speaking:
            # Balanced threshold so normal-volume single-word "stop" / "cancel" is caught cleanly
            # while speaker echo is filtered by match_interrupt_command()
            recognizer.energy_threshold = 240
            recognizer.pause_threshold = 0.45
            recognizer.non_speaking_duration = 0.3
        elif contact_mode:
            # Slightly more patient window so single-word names and digit chunks are not clipped
            recognizer.energy_threshold = 190
            recognizer.pause_threshold = 1.0
            recognizer.non_speaking_duration = 0.5
        else:
            # BALANCED threshold: sensitive but not picking up ambient room audio
            recognizer.energy_threshold = 200
            recognizer.pause_threshold = 0.75
            recognizer.non_speaking_duration = 0.4

        try:
            if was_speaking:
                # SHORT WINDOW — fast response for single-word interrupts ("stop", "cancel", "exit")
                audio = recognizer.listen(
                    source,
                    timeout=2.0,
                    phrase_time_limit=2.2
                )
            else:
                # NORMAL COMMAND LISTEN
                audio = recognizer.listen(
                    source,
                    timeout=6,
                    phrase_time_limit=10
                )

        except sr.WaitTimeoutError:
            return None
        except Exception:
            return None

    try:
        # ---- RECOGNITION ----
        # Use en-IN for WhatsApp contacts/dictation, Code programming language, and Website names
        # so English names, code keywords, and website names are never garbled into Telugu/Hindi script.
        if english_slot_mode:
            text = recognizer.recognize_google(audio, language="en-IN").lower()
        elif lang == "te":
            text = recognizer.recognize_google(audio, language="te-IN").lower()
        elif lang == "hi":
            text = recognizer.recognize_google(audio, language="hi-IN").lower()
        else:
            text = recognizer.recognize_google(audio, language="en-US").lower()

        # Reject noise artifacts (less than 2 chars is not a real command)
        if not text or len(text.strip()) < 2:
            return None

        # ---- INTERRUPT DETECTION (while Friday is speaking) ----
        if was_speaking:
            interrupt = match_interrupt_command(text, tts.CURRENT_TEXT)
            if interrupt:
                print(f"Interrupt command detected ({interrupt}) from: '{text}'")
                # Return canonical multi-word phrases so main.py always matches locally (never hits Groq)
                canonical_map = {
                    "stop": "stop speaking",
                    "cancel": "cancel command",
                    "exit": "friday exit",
                }
                return canonical_map.get(interrupt, interrupt)
            else:
                # Ignore Friday's own voice echo while speaking
                return None

        # ---- SELF-VOICE FILTER (while not speaking) ----
        if text:
            if any(prompt in text for prompt in FRIDAY_PROMPTS):
                print(f"Filtering self-voice echo: '{text}'")
                return None

        return text

    except sr.UnknownValueError:
        return None
    except sr.RequestError:
        print("STT Request Error - check internet connection")
        return None
    except Exception:
        return None
