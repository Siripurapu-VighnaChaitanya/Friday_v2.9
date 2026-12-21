from core.offline_engine import (
    offline_response,
    has_pending_state,
    clear_pending_states,
    extract_code_language,
    generate_and_save_code,
    msg as oe_msg,
)
from core.groq_engine import qwen_response, normalize_to_english_command
from services.translator import from_english
from services.tts import speak
from controllers.productivity_controller import get_system_status, read_clipboard
from controllers.vision_controller import capture_and_describe
from controllers.whatsapp_controller import send_whatsapp_message, make_whatsapp_call, reject_call
from controllers.browser_controller import open_website, close_website, search_query
from controllers.weather_controller import get_weather
from controllers.news_controller import get_news
from controllers.currency_controller import convert_currency
from controllers.map_controller import open_map
from utils.constants import is_exit_command, is_stop_command, is_cancel_command
import re

# ------------------ FAST RESPONSES (0ms Latency) ------------------
FAST_RESPONSES = {
    "hi": "Hello! How can I help you today, sir?",
    "hello": "Hello! How can I help you today, sir?",
    "how are you": "I am doing great! Ready to assist you. What can I do for you, sir?",
    "what can you do": "I can help you with searches, weather, alarms, volume, system stats, code PDFs, WhatsApp messages and calls, and more, sir!",
    "thank you": "You're very welcome, sir!",
    "thanks": "You're very welcome, sir!",
    "bye": "Goodbye! Have a great day, sir!",
    "goodbye": "Goodbye! Have a great day, sir!",
}


def handle_query(query, lang):
    query_l = query.lower().strip()

    if is_exit_command(query):
        clear_pending_states()
        return "__EXIT__"

    # 0️⃣ ACTIVE MULTI-TURN FLOWS (Confirmations, Code Language, Contact Save, Message Dictation, Website Slot)
    if has_pending_state():
        if offline_response(query, lang):
            return None

    # 1️⃣ FAST RESPONSE LAYER (0ms Local Check)
    if query_l in FAST_RESPONSES:
        answer = FAST_RESPONSES[query_l]
        if lang in ("te", "hi"):
            answer = from_english(answer, lang)
        speak(answer, lang)
        return None

    # 2️⃣ DIRECT OFFLINE ENGINE (works natively for EN + exact TE/HI commands)
    if offline_response(query, lang):
        return None

    # 3️⃣ UNIFIED ENGLISH BRAIN FOR TELUGU & HINDI COMMANDS
    # Translates any Telugu/Hindi phrasing/STT spelling into a clean English command,
    # while routing genuine general-knowledge questions straight to Groq in pure TE/HI.
    llm_query = query
    llm_lang = lang

    if lang in ("te", "hi"):
        norm_cmd = normalize_to_english_command(query, lang)
        if norm_cmd and norm_cmd != "CHAT":
            if is_exit_command(norm_cmd):
                clear_pending_states()
                return "__EXIT__"
            if is_stop_command(norm_cmd):
                return None
            if is_cancel_command(norm_cmd):
                ack = {
                    "en": "Got it, sir. I'm listening again.",
                    "te": "సరే సార్, నేను మళ్ళీ వింటున్నాను.",
                    "hi": "ठीक है सर, मैं फिर से सुन रहा हूँ।",
                }
                speak(ack.get(lang, ack["en"]), lang)
                return None
            # Run normalized English command through the exact English offline engine (preserving `lang` replies!)
            if offline_response(norm_cmd, lang):
                return None
            # Otherwise send clean English command to Groq so tool tags ([WEATHER], [MAPS], [CURRENCY], etc.) trigger reliably
            llm_query = norm_cmd
            llm_lang = "en"

    # 4️⃣ ASK GROQ (Tool Extraction or Direct Fluent Conversation)
    english_answer = qwen_response(llm_query, lang=llm_lang)

    if not english_answer:
        no_ans = {
            "en": "Sorry, I could not find an answer, sir.",
            "te": "క్షమించండి సార్, దానికి సమాధానం దొరకలేదు.",
            "hi": "माफ करना सर, मुझे इसका उत्तर नहीं मिल पाया।",
        }
        speak(no_ans.get(lang, no_ans["en"]), lang)
        return None

    # --- AUTO-DETECT AND SAVE DIRECT CODE BLOCKS ---
    if "```" in english_answer:
        from controllers.code_controller import save_code_as_pdf
        from core import offline_engine
        lang_match = re.search(r'```(\w+)', english_answer)
        code_lang = extract_code_language(lang_match.group(1)) if lang_match else None
        detected = code_lang or extract_code_language(llm_query) or "python"
        if not offline_engine.PENDING_CODE_DATA and not extract_code_language(llm_query) and not lang_match:
            offline_engine.PENDING_CODE_DATA = llm_query
            speak(oe_msg("ask_language", lang), lang)
            return None

        pdf_msg = save_code_as_pdf(english_answer, language=detected, task=llm_query if llm_lang == "en" else "Code Generation")
        if lang in ("te", "hi"):
            pdf_msg = from_english(pdf_msg, lang)
        speak(pdf_msg, lang)
        return None

    final_output = english_answer
    already_localized = False

    clean_answer = english_answer.split("\n")[0].strip()

    if "[VISION]" in clean_answer:
        final_output = capture_and_describe()

    elif "[CLIPBOARD]" in clean_answer:
        final_output = read_clipboard()

    elif "[SEARCH]" in clean_answer:
        q = clean_answer.split("[SEARCH]", 1)[1].strip()
        final_output = search_query(q)

    elif "[WEATHER]" in clean_answer:
        city = clean_answer.split("[WEATHER]", 1)[1].strip()
        final_output = get_weather(city)

    elif "[NEWS]" in clean_answer:
        category = clean_answer.split("[NEWS]", 1)[1].strip() or "general"
        final_output = get_news(category)

    elif "[MAPS]" in clean_answer:
        location = clean_answer.split("[MAPS]", 1)[1].strip()
        final_output = open_map(location)

    elif "[CURRENCY]" in clean_answer:
        q = clean_answer.split("[CURRENCY]", 1)[1].strip()
        final_output = convert_currency(q)

    elif "[REMINDER]" in clean_answer:
        rem_msg = {
            "en": "The reminder feature has been disabled, sir.",
            "te": "రిమైండర్ ఫీచర్ ప్రస్తుతం ఆఫ్ చేయబడింది సార్.",
            "hi": "रिमाइंडर फ़ीचर अभी बंद किया गया है सर।",
        }
        final_output = rem_msg.get(lang, rem_msg["en"])
        already_localized = True

    elif "[WHATSAPP_DRAFT]" in clean_answer:
        name = clean_answer.split("[WHATSAPP_DRAFT]", 1)[1].strip()
        from core.offline_engine import start_whatsapp_dictation
        speak(start_whatsapp_dictation(name), "en")
        return None

    elif "[WHATSAPP_CHAT]" in clean_answer:
        tools_data = clean_answer.split("[WHATSAPP_CHAT]", 1)[1].strip()
        parts = tools_data.split("|")
        if len(parts) >= 2 and parts[1].strip():
            final_output = send_whatsapp_message(parts[0].strip(), parts[1].strip())
        elif parts and parts[0].strip():
            from core.offline_engine import start_whatsapp_dictation
            final_output = start_whatsapp_dictation(parts[0].strip())
        else:
            final_output = "I need both a contact name and a message to send a WhatsApp message, sir."
        speak(final_output, "en")
        return None

    elif "[WHATSAPP_CALL]" in clean_answer:
        name = clean_answer.split("[WHATSAPP_CALL]", 1)[1].strip()
        speak(make_whatsapp_call(name, video=False), "en")
        return None

    elif "[WHATSAPP_VIDEO]" in clean_answer:
        name = clean_answer.split("[WHATSAPP_VIDEO]", 1)[1].strip()
        speak(make_whatsapp_call(name, video=True), "en")
        return None

    elif "[WHATSAPP_REJECT]" in clean_answer:
        speak(reject_call(), "en")
        return None

    elif "[WHATSAPP_ADD_START]" in clean_answer:
        from core.offline_engine import start_whatsapp_contact_flow
        speak(start_whatsapp_contact_flow(), "en")
        return None

    elif "[WHATSAPP_ADD]" in clean_answer:
        tools_data = clean_answer.split("[WHATSAPP_ADD]", 1)[1].strip()
        parts = tools_data.split("|")
        if len(parts) >= 2 and parts[0].strip() and parts[1].strip():
            from controllers.whatsapp_controller import add_contact_to_db
            final_output = add_contact_to_db(parts[0].strip(), parts[1].strip())
        else:
            from core.offline_engine import start_whatsapp_contact_flow
            final_output = start_whatsapp_contact_flow()
        speak(final_output, "en")
        return None

    elif "[SYSTEM]" in clean_answer:
        final_output = get_system_status()

    elif "[CODE]" in english_answer:
        code_task = english_answer.split("[CODE]", 1)[1].strip() or llm_query
        if lang in ("te", "hi") and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', code_task):
            norm_task = normalize_to_english_command(code_task, lang)
            if norm_task and norm_task != "CHAT":
                code_task = norm_task
        # If programming language was already clearly named in the request, generate right away!
        detected_lang = extract_code_language(code_task) or extract_code_language(llm_query) or extract_code_language(query)
        if detected_lang:
            generate_and_save_code(code_task, detected_lang, lang)
            return None
        from core import offline_engine
        offline_engine.PENDING_CODE_DATA = code_task
        speak(oe_msg("ask_language", lang), lang)
        return None

    # 5️⃣ ENSURE STRICT TARGET LANGUAGE OUTPUT
    # Translate any English controller text OR English plain reply when user is in Telugu/Hindi mode
    needs_translation = (
        lang in ("te", "hi")
        and not already_localized
        and (final_output != english_answer or llm_lang == "en")
    )
    if needs_translation:
        final_answer = from_english(final_output, lang)
    else:
        final_answer = final_output

    speak(final_answer, lang)
    return None
