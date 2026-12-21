# main.py
import time

from core.wake_word import listen_for_wake_word, reset_wake_lock
from core.command_listener import listen_for_command
from services.language_manager import choose_language
from core.mode_manager import handle_query
from services.tts import speak, stop_speaking, wait_for_speech   # ✅ stop control
from utils.constants import is_stop_command, is_cancel_command, is_exit_command
from services.ui_server import start_ui_server, update_ui_state, is_ui_connected
import webview
import threading

# ------------------ STATE ------------------
ACTIVE = False
LANGUAGE = None

# ------------------ BOOT ------------------
# Start the UI server immediately so the frontend can connect
start_ui_server()

def main_loop():
    global ACTIVE, LANGUAGE
    
    # Wait for the UI window to actually open and connect
    print("Waiting for UI to connect...")
    while not is_ui_connected():
        time.sleep(0.5)
        
    # Give the 3D model an extra second to render smoothly before speaking
    time.sleep(1.5)

    speak("Friday is running. Say hello friday to wake me up.")
    wait_for_speech()

    while True:

        # ============== IDLE MODE ==============
        if not ACTIVE:
            print("Listening for wake word...")
            wake_detected = listen_for_wake_word()

            if not wake_detected:
                time.sleep(0.5) # Stability pause
                continue
            print("Wake word detected")

            speak("Hello Chaitanya")
            
            # 🛡️ SECURITY CHECK
            authenticated = False
            attempts = 3
            
            speak("Please say the secret code.") # Initial prompt
 
            while attempts > 0:
                wait_for_speech()
                secret_code = listen_for_command("en") 
                
                if not secret_code:
                    # If silent or echo-filtered, keep listening WITHOUT speaking.
                    # This breaks the "echo feedback loop".
                    continue
                    
                print(f"Code received: {secret_code}")
                
                # Clean the code: remove spaces and leading/trailing noise
                clean_code = secret_code.replace(" ", "").strip()
                
                # Logic to handle "0010" variations strictly
                valid_patterns = [
                    "0010", "zerozeroonezero", "doublezeroonezero", 
                    "zerozeroten", "00ten", "oo10", "doublezeroone", 
                    "zerozeroone", "001", "ooone", "oooneten"
                ]
                
                # Use exact matching to ensure "00011" or "001023" doesn't pass
                if clean_code in valid_patterns:
                    authenticated = True
                    break
                else:
                    attempts -= 1
                    if attempts > 0:
                        speak(f"Wrong code. {attempts} attempts left. Please try again.")
            
            if not authenticated:
                speak("Access denied. Going back to sleep.")
                ACTIVE = False
                reset_wake_lock()
                continue
                
            speak("Access granted, sir.")
            # Added a small delay after "Access granted" to clear audio buffer
            time.sleep(0.4)

            LANGUAGE = choose_language()
            ACTIVE = True
            ready_msg = {
                "en": "I am ready, sir. You can speak now.",
                "te": "నేను సిద్ధంగా ఉన్నాను సార్. మీరు ఇప్పుడు మాట్లాడవచ్చు.",
                "hi": "मैं तैयार हूँ सर। आप अभी बोल सकते हैं।"
            }
            speak(ready_msg.get(LANGUAGE, ready_msg["en"]), LANGUAGE)
            continue

        # ============== ACTIVE MODE ==============
        print("Listening for command...")
        # bridge.state("LISTENING", LANGUAGE)  # <-- Removed: tts.py now handles state transitions reliably
        query = listen_for_command(LANGUAGE)

        if not query:
            continue

        query = query.lower()
        print("User:", query)

        # -------- 🛑 IMMEDIATE INTERRUPT & CONTROL CHECKS --------

        if is_cancel_command(query):
            stop_speaking()
            from core.offline_engine import clear_pending_states
            clear_pending_states()
            
            ack = {
                "en": "Got it, sir. I'm listening again.",
                "te": "సరే సార్, నేను మళ్ళీ వింటున్నాను.",
                "hi": "ठीक है सर, मैं फिर से सुन रहा हूँ।"
            }
            speak(ack.get(LANGUAGE, ack["en"]), LANGUAGE)
            continue

        if is_stop_command(query):
            stop_speaking()   # 🔥 HARD STOP TTS
            from core.offline_engine import clear_pending_states
            clear_pending_states()
            update_ui_state("idle")
            continue

        if is_exit_command(query):
            stop_speaking()   # stop any ongoing speech
            from core.offline_engine import clear_pending_states
            clear_pending_states()
            
            sleep_msg = {
                "en": "Going back to sleep, sir. Say hello friday to wake me up.",
                "te": "నిద్రపోతున్నాను సార్. మళ్ళీ నన్ను లేపాలంటే హలో ఫ్రైడే అని పిలవండి.",
                "hi": "सो रहा हूँ सर। मुझे जगाने के लिए हेलो फ्राइडे कहें।"
            }
            speak(sleep_msg.get(LANGUAGE, sleep_msg["en"]), LANGUAGE)
            wait_for_speech()

            ACTIVE = False
            LANGUAGE = None

            reset_wake_lock()  # allow wake word again
            time.sleep(0.5)
            continue

        # -------- REAL QUERY: UPDATE UI TO THINKING --------
        update_ui_state("thinking", message=query)

        # -------- HANDLE QUERY --------
        try:
            action_signal = handle_query(query, LANGUAGE)
            if action_signal == "__EXIT__":
                stop_speaking()
                from core.offline_engine import clear_pending_states
                clear_pending_states()
                sleep_msg = {
                    "en": "Going back to sleep, sir. Say hello friday to wake me up.",
                    "te": "నిద్రపోతున్నాను సార్. మళ్ళీ నన్ను లేపాలంటే హలో ఫ్రైడే అని పిలవండి.",
                    "hi": "सो रहा हूँ सर। मुझे जगाने के लिए हेलो फ्राइडे कहें।"
                }
                speak(sleep_msg.get(LANGUAGE, sleep_msg["en"]), LANGUAGE)
                wait_for_speech()
                ACTIVE = False
                LANGUAGE = None
                reset_wake_lock()
                time.sleep(0.5)
                continue
        except Exception as e:
            print("Error handling query:", e)
            err_msg = {
                "en": "Sorry, something went wrong.",
                "te": "క్షమించండి, ఏదో తప్పు జరిగింది.",
                "hi": "माफ करना, कुछ गड़बड़ हो गई।"
            }
            speak(err_msg.get(LANGUAGE, err_msg["en"]), LANGUAGE)

if __name__ == "__main__":
    t = threading.Thread(target=main_loop, daemon=True)
    t.start()
    
    # Start the pywebview frontend on the main thread (blocking)
    import os
    index_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'frontend', '3d_avatar', 'index.html')
    webview.create_window('Friday', f'file://{index_path}', frameless=True, transparent=True, width=1400, height=900)
    webview.start()
