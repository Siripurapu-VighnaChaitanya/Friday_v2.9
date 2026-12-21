# offline_engine.py
import os
import re
import datetime
from PIL import ImageGrab
from controllers.system_controller import (
    set_volume,
    volume_up,
    volume_down,
    wifi,
    bluetooth,
    hotspot
)
from services.tts import speak, stop_speaking
from controllers.app_controller import open_app, close_app   # ✅ NEW IMPORT

# ================== GLOBAL STATE ==================
PENDING_CONFIRM = None
PENDING_CODE_DATA = None
PENDING_WHATSAPP_MSG = None  # {"name": str, "phone": str, "parts": list[str]}
PENDING_WHATSAPP_CONTACT = None  # {"stage": "name"|"phone", "name_parts": list[str], "phone_parts": list[str]}
PENDING_WEBSITE_ACTION = None  # "open" | "close" | None


def clear_pending_states():
    """Clears all active multi-turn interaction states safely."""
    global PENDING_CONFIRM, PENDING_CODE_DATA, PENDING_WHATSAPP_MSG, PENDING_WHATSAPP_CONTACT, PENDING_WEBSITE_ACTION
    PENDING_CONFIRM = None
    PENDING_CODE_DATA = None
    PENDING_WHATSAPP_MSG = None
    PENDING_WHATSAPP_CONTACT = None
    PENDING_WEBSITE_ACTION = None

# ================== WHATSAPP CONTACT SAVE HELPERS ==================
_CONTACT_SAVE_TRIGGERS = {
    "save contact number", "save the contact number", "save a contact number",
    "save phone number", "save the phone number", "save a phone number",
    "save contact", "save a contact", "save new contact", "save whatsapp contact",
    "add contact number", "add the contact number", "add phone number", "add the phone number",
    "add contact", "add a contact", "add new contact", "add whatsapp contact",
    "create contact", "new contact",
    "కాంటాక్ట్ నెంబర్ సేవ్ చేయి", "కాంటాక్ట్ నంబర్ సేవ్ చేయి", "ఫోన్ నెంబర్ సేవ్ చేయి",
    "కాంటాక్ట్ సేవ్ చేయి", "వాట్సాప్ కాంటాక్ట్ సేవ్ చేయి", "కొత్త కాంటాక్ట్ సేవ్ చేయి",
    "कॉन्टैक्ट नंबर सेव करो", "फोन नंबर सेव करो", "नया नंबर सेव करो",
    "नया कॉन्टैक्ट सेव करो", "कॉन्टैक्ट सेव करो",
}

_NAME_SAVE_EXACT = {
    "save contact name", "save the contact name", "save name", "confirm contact name",
    "confirm name", "contact name done",
    "కాంటాక్ట్ పేరు సేవ్ చేయి", "పేరు సేవ్ చేయి",
    "contact peru save cheyi", "contact peru save chey", "peru save cheyi", "peru save chey",
    "कॉन्टैक्ट नाम सेव करो", "नाम सेव करो",
    "contact naam save karo", "naam save karo", "contact name save karo",
}
_NAME_SAVE_TRAILING_RE = re.compile(
    r'\s+(?:save the contact name|save contact name|confirm contact name|save name|confirm name|కాంటాక్ట్ పేరు సేవ్ చేయి|పేరు సేవ్ చేయి|contact peru save chey[i]?|peru save chey[i]?|कॉन्टैक्ट नाम सेव करो|नाम सेव करो|contact naam save karo|naam save karo)$',
    re.IGNORECASE,
)
_NAME_READ_WORDS = {
    "read contact name", "read the contact name", "read name", "repeat contact name", "repeat name",
    "కాంటాక్ట్ పేరు చదువు", "పేరు చదువు",
    "contact peru chaduvu", "peru chaduvu", "contact peru read",
    "कॉन्टैक्ट नाम पढ़ो", "नाम पढ़ो",
    "contact naam padho", "naam padho", "contact name padho",
}
_NAME_UNDO_WORDS = {
    "undo contact name", "undo the contact name", "undo name", "remove last word",
    "delete last word", "undo last word",
    "కాంటాక్ట్ పేరు అండూ", "పేరు అండూ", "చివరి పదం తొలగించు",
    "contact peru undo", "peru undo",
    "कॉन्टैक्ट नाम अंडू", "नाम अंडू", "आखिरी शब्द हटाओ",
    "contact naam undo", "naam undo",
}
_NAME_CLEAR_WORDS = {
    "clear contact name", "clear the contact name", "clear name", "reset contact name",
    "reset name", "delete contact name",
    "కాంటాక్ట్ పేరు క్లియర్ చేయి", "పేరు క్లియర్ చేయి",
    "contact peru clear cheyi", "contact peru clear chey", "peru clear cheyi",
    "कॉन्टैक्ट नाम क्लियर करो", "कॉन्टैक्ट नाम साफ करो", "नाम साफ करो",
    "contact naam clear karo", "contact naam saaf karo", "naam saaf karo",
}
_NAME_CANCEL_WORDS = {
    "cancel contact name", "cancel the contact name", "cancel contact", "cancel saving contact",
    "cancel saving", "cancel name",
    "కాంటాక్ట్ పేరు క్యాన్సల్ చేయి", "కాంటాక్ట్ క్యాన్సల్ చేయి", "కాంటాక్ట్ రద్దు చేయి",
    "contact peru cancel cheyi", "contact peru cancel chey", "contact cancel cheyi",
    "कॉन्टैक्ट नाम कैंसिल करो", "कॉन्टैक्ट कैंसिल करो", "कॉन्टैक्ट रद्द करो",
    "contact naam cancel karo", "contact cancel karo",
}

_NUM_SAVE_EXACT = {
    "save contact number", "save the contact number", "save phone number", "save the phone number",
    "save number", "confirm contact number", "confirm number", "contact number done",
    "కాంటాక్ట్ నెంబర్ సేవ్ చేయి", "కాంటాక్ట్ నంబర్ సేవ్ చేయి", "ఫోన్ నెంబర్ సేవ్ చేయి", "నెంబర్ సేవ్ చేయి",
    "contact number save cheyi", "contact number save chey", "number save cheyi", "phone number save cheyi",
    "कॉन्टैक्ट नंबर सेव करो", "फोन नंबर सेव करो", "नंबर सेव करो",
    "contact number save karo", "phone number save karo", "number save karo",
}
_NUM_SAVE_TRAILING_RE = re.compile(
    r'\s+(?:save the contact number|save contact number|save the phone number|save phone number|confirm contact number|save number|confirm number|కాంటాక్ట్ నెంబర్ సేవ్ చేయి|కాంటాక్ట్ నంబర్ సేవ్ చేయి|ఫోన్ నెంబర్ సేవ్ చేయి|నెంబర్ సేవ్ చేయి|contact number save chey[i]?|number save chey[i]?|कॉन्टैक्ट नंबर सेव करो|फोन नंबर सेव करो|नंबर सेव करो|contact number save karo|number save karo)$',
    re.IGNORECASE,
)
_NUM_READ_WORDS = {
    "read contact number", "read the contact number", "read phone number", "read number",
    "repeat contact number", "repeat number",
    "కాంటాక్ట్ నెంబర్ చదువు", "కాంటాక్ట్ నంబర్ చదువు", "నెంబర్ చదువు",
    "contact number chaduvu", "number chaduvu",
    "कॉन्टैक्ट नंबर पढ़ो", "फोन नंबर पढ़ो", "नंबर पढ़ो",
    "contact number padho", "phone number padho", "number padho",
}
_NUM_UNDO_WORDS = {
    "undo contact number", "undo the contact number", "undo phone number", "undo number",
    "remove last digits", "delete last digits", "undo last digits",
    "కాంటాక్ట్ నెంబర్ అండూ", "నెంబర్ అండూ",
    "contact number undo", "number undo",
    "कॉन्टैक्ट नंबर अंडू", "नंबर अंडू",
    "contact number undo karo", "number undo karo",
}
_NUM_CLEAR_WORDS = {
    "clear contact number", "clear the contact number", "clear phone number", "clear number",
    "reset contact number", "reset number", "delete contact number",
    "కాంటాక్ట్ నెంబర్ క్లియర్ చేయి", "నెంబర్ క్లియర్ చేయి",
    "contact number clear cheyi", "contact number clear chey", "number clear cheyi",
    "कॉन्टैक्ट नंबर क्लियर करो", "कॉन्टैक्ट नंबर साफ करो", "नंबर साफ करो",
    "contact number clear karo", "contact number saaf karo", "number saaf karo",
}
_NUM_CANCEL_WORDS = {
    "cancel contact number", "cancel the contact number", "cancel phone number", "cancel number",
    "cancel contact", "cancel saving contact", "cancel saving",
    "కాంటాక్ట్ నెంబర్ క్యాన్సల్ చేయి", "కాంటాక్ట్ క్యాన్సల్ చేయి", "నెంబర్ క్యాన్సల్ చేయి",
    "contact number cancel cheyi", "contact number cancel chey", "contact cancel cheyi",
    "कॉन्टैक्ट नंबर कैंसिल करो", "कॉन्टैक्ट कैंसिल करो", "नंबर कैंसिल करो",
    "contact number cancel karo", "contact cancel karo",
}

_SPOKEN_DIGIT_MAP = {
    "zero": "0", "oh": "0", "o": "0", "one": "1", "two": "2", "to": "2", "too": "2",
    "three": "3", "four": "4", "for": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "ate": "8", "nine": "9",
    "సున్నా": "0", "ఒకటి": "1", "రెండు": "2", "మూడు": "3", "నాలుగు": "4",
    "ఐదు": "5", "ఆరు": "6", "ఏడు": "7", "ఎనిమిది": "8", "తొమ్మిది": "9",
    "शून्य": "0", "जीरो": "0", "एक": "1", "दो": "2", "तीन": "3", "चार": "4",
    "पांच": "5", "पाँच": "5", "छह": "6", "छः": "6", "सात": "7", "आठ": "8", "नौ": "9",
}


def extract_spoken_digits(text: str) -> str:
    """Converts spoken numbers/digits (including 'double 9', 'triple 0', EN/TE/HI digit words) into a digit string."""
    tokens = re.findall(r'\d+|[a-zA-Z\u0c00-\u0c7f\u0900-\u097f]+', str(text or "").lower())
    out: list[str] = []
    repeat = 1
    for tok in tokens:
        if tok == "double":
            repeat = 2
            continue
        if tok == "triple":
            repeat = 3
            continue
        if tok.isdigit():
            if repeat > 1 and len(tok) == 1:
                out.append(tok * repeat)
            else:
                out.append(tok)
            repeat = 1
        elif tok in _SPOKEN_DIGIT_MAP:
            out.append(_SPOKEN_DIGIT_MAP[tok] * repeat)
            repeat = 1
        else:
            repeat = 1
    return "".join(out)


def _space_digits(digits: str) -> str:
    return " ".join(str(digits or ""))


def has_pending_state() -> bool:
    """True when waiting for confirmation, code language, website name, WhatsApp contact, or WhatsApp message draft."""
    return bool(PENDING_CONFIRM or PENDING_CODE_DATA or PENDING_WHATSAPP_MSG or PENDING_WHATSAPP_CONTACT or PENDING_WEBSITE_ACTION)


def _format_local_datetime(now: datetime.datetime, lang: str, kind: str, alarm_str: str = "") -> str:
    """Returns pure English / Telugu / Hindi formatted time, date, day, or alarm strings."""
    if kind == "alarm":
        if lang not in ("te", "hi"):
            return alarm_str
        # alarm_str format: "7:30 pm"
        parts = alarm_str.lower().split()
        hm = parts[0] if parts else alarm_str
        ap = parts[1] if len(parts) > 1 else "am"
        if lang == "te":
            return f"{'ఉదయం' if ap == 'am' else 'రాత్రి'} {hm}"
        return f"{'सुबह' if ap == 'am' else 'शाम'} {hm}"

    if kind == "time":
        if lang not in ("te", "hi"):
            return now.strftime("%I:%M %p")
        h24 = now.hour
        t_hm = now.strftime("%I:%M").lstrip("0") or "12:00"
        if lang == "te":
            period = "ఉదయం" if h24 < 12 else ("మధ్యాహ్నం" if h24 < 16 else ("సాయంత్రం" if h24 < 19 else "రాత్రి"))
            return f"{period} {t_hm}"
        period = "सुबह" if h24 < 12 else ("दोपहर" if h24 < 16 else ("शाम" if h24 < 19 else "रात"))
        return f"{period} {t_hm}"

    if kind == "day":
        days_te = {0: "సోమవారం", 1: "మంగళవారం", 2: "బుధవారం", 3: "గురువారం", 4: "శుక్రవారం", 5: "శనివారం", 6: "ఆదివారం"}
        days_hi = {0: "सोमवार", 1: "मंगलवार", 2: "बुधवार", 3: "गुरुवार", 4: "शुक्रवार", 5: "शनिवार", 6: "रविवार"}
        if lang == "te":
            return days_te.get(now.weekday(), now.strftime("%A"))
        if lang == "hi":
            return days_hi.get(now.weekday(), now.strftime("%A"))
        return now.strftime("%A")

    if kind == "date":
        months_te = {1: "జనవరి", 2: "ఫిబ్రవరి", 3: "మార్చి", 4: "ఏప్రిల్", 5: "మే", 6: "జూన్", 7: "జూలై", 8: "ఆగస్టు", 9: "సెప్టెంబర్", 10: "అక్టోబర్", 11: "నవంబర్", 12: "డిసెంబర్"}
        months_hi = {1: "जनवरी", 2: "फ़रवरी", 3: "मार्च", 4: "अप्रैल", 5: "मई", 6: "जून", 7: "जुलाई", 8: "अगस्त", 9: "सितंबर", 10: "अक्टूबर", 11: "नवंबर", 12: "दिसंबर"}
        if lang == "te":
            return f"{now.day} {months_te.get(now.month, '')} {now.year}"
        if lang == "hi":
            return f"{now.day} {months_hi.get(now.month, '')} {now.year}"
        return now.strftime("%d %B %Y")

    return ""


def _localize_tool_result(text: str, lang: str) -> str:
    """Translates English controller result strings into pure Telugu/Hindi when needed."""
    if not text or lang not in ("te", "hi"):
        return text
    has_eng_phrase = bool(re.search(r'\b[a-zA-Z]{2,}\s+[a-zA-Z]{2,}\b', text))
    if re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', text) and not has_eng_phrase:
        return text
    try:
        from services.translator import from_english
        return from_english(text, lang)
    except Exception:
        return text


def start_whatsapp_contact_flow(lang: str = "en") -> str:
    """Starts the 2-step guided WhatsApp contact saving flow strictly in English."""
    global PENDING_WHATSAPP_CONTACT
    PENDING_WHATSAPP_CONTACT = {
        "stage": "name",
        "name_parts": [],
        "phone_parts": [],
    }
    return "Sure, sir. Switching to English for WhatsApp. Please say the contact name, and say save contact name when you are done."


def _handle_whatsapp_contact_save(raw_query: str, lang: str = "en") -> bool:
    """Handles 2-step contact saving strictly in English across EN/TE/HI sessions."""
    global PENDING_WHATSAPP_CONTACT
    from services.ui_server import update_ui_state

    draft = PENDING_WHATSAPP_CONTACT
    if not draft:
        return False

    q_clean = raw_query.strip()
    q_norm = normalize_command_text(q_clean)

    # ---------- STAGE 1: CONTACT NAME ----------
    if draft["stage"] == "name":
        if q_norm in _NAME_CANCEL_WORDS:
            PENDING_WHATSAPP_CONTACT = None
            speak("Contact saving cancelled, sir. I am listening again.", "en")
            return True

        if q_norm in _NAME_CLEAR_WORDS:
            draft["name_parts"] = []
            speak("Contact name cleared, sir. Please say the contact name again.", "en")
            return True

        if q_norm in _NAME_UNDO_WORDS:
            if draft["name_parts"]:
                removed = draft["name_parts"].pop()
                current = " ".join(draft["name_parts"]).strip()
                if current:
                    speak(f"Removed {removed}. Contact name is now {current}, sir.", "en")
                else:
                    speak(f"Removed {removed}. Contact name is now empty, sir.", "en")
            else:
                speak("Contact name is already empty, sir.", "en")
            return True

        if q_norm in _NAME_READ_WORDS:
            current = " ".join(draft["name_parts"]).strip()
            if current:
                speak(f"The contact name so far is {current}, sir.", "en")
            else:
                speak("You have not spoken a contact name yet, sir.", "en")
            return True

        should_save_name = False
        text_to_append = q_clean
        if q_norm in _NAME_SAVE_EXACT:
            should_save_name = True
            text_to_append = ""
        else:
            m = _NAME_SAVE_TRAILING_RE.search(q_norm)
            if m:
                should_save_name = True
                text_to_append = q_clean.rstrip(".!?")[:min(m.start(), len(q_clean.rstrip(".!?")))].strip()

        if text_to_append:
            # Strip filler like "name is ..." or "contact name ..." if spoken naturally
            cleaned_part = re.sub(r'^(?:the\s+)?(?:contact\s+)?name\s+(?:is\s+)?', '', text_to_append, flags=re.IGNORECASE).strip(" ,.-")
            if cleaned_part:
                draft["name_parts"].append(cleaned_part)

        if should_save_name:
            full_name = " ".join(p for p in draft["name_parts"] if p).strip()
            if not full_name:
                speak("The contact name is empty, sir. Please speak the contact name first.", "en")
                return True
            draft["stage"] = "phone"
            draft["name_parts"] = [full_name]
            speak(f"Contact name saved as {full_name}, sir. Now please say the phone number, and say save contact number when you are done.", "en")
            return True

        preview = " ".join(draft["name_parts"]).strip()
        print(f"[Contact Name Draft] {preview}")
        update_ui_state("listening", message=f"Contact name: {preview}  (say 'save contact name' when done)")
        return True

    # ---------- STAGE 2: CONTACT NUMBER ----------
    if q_norm in _NUM_CANCEL_WORDS:
        PENDING_WHATSAPP_CONTACT = None
        speak("Contact saving cancelled, sir. I am listening again.", "en")
        return True

    if q_norm in _NUM_CLEAR_WORDS:
        draft["phone_parts"] = []
        speak("Contact number cleared, sir. Please say the phone number again.", "en")
        return True

    if q_norm in _NUM_UNDO_WORDS:
        if draft["phone_parts"]:
            draft["phone_parts"].pop()
            current = "".join(draft["phone_parts"])
            if current:
                speak(f"Removed the last digits. The number so far is {_space_digits(current)}, sir.", "en")
            else:
                speak("Removed the last digits. The contact number is now empty, sir.", "en")
        else:
            speak("The contact number is already empty, sir.", "en")
        return True

    if q_norm in _NUM_READ_WORDS:
        current = "".join(draft["phone_parts"])
        if current:
            speak(f"The contact number so far has {len(current)} digits: {_space_digits(current)}, sir.", "en")
        else:
            speak("You have not spoken any phone number yet, sir.", "en")
        return True

    should_save_num = False
    chunk_text = q_clean
    if q_norm in _NUM_SAVE_EXACT:
        should_save_num = True
        chunk_text = ""
    else:
        m = _NUM_SAVE_TRAILING_RE.search(q_norm)
        if m:
            should_save_num = True
            chunk_text = q_clean.rstrip(".!?")[:min(m.start(), len(q_clean.rstrip(".!?")))].strip()

    if chunk_text:
        digits_chunk = extract_spoken_digits(chunk_text)
        if digits_chunk:
            draft["phone_parts"].append(digits_chunk)
        else:
            speak("I did not hear any digits in that, sir. Please speak the phone number.", "en")
            return True

    if should_save_num:
        full_name = " ".join(draft["name_parts"]).strip()
        all_digits = "".join(draft["phone_parts"])
        from controllers.whatsapp_controller import normalize_phone, add_contact_to_db

        norm_phone = normalize_phone(all_digits)
        if not norm_phone:
            speak(f"I have {len(all_digits)} digits so far ({_space_digits(all_digits)}). Please speak a valid 10-digit or international number, or say clear contact number, sir.", "en")
            return True

        PENDING_WHATSAPP_CONTACT = None
        result = add_contact_to_db(full_name, norm_phone)
        print(f"[WhatsApp Contact Save] {result}")
        speak(result, "en")
        return True

    current = "".join(draft["phone_parts"])
    print(f"[Contact Number Draft -> {draft['name_parts']}] {current}")
    update_ui_state("listening", message=f"Number for {' '.join(draft['name_parts'])}: {current} ({len(current)} digits — say 'save contact number')")
    return True

# ================== WHATSAPP DICTATION HELPERS ==================
_WA_SEND_EXACT = {
    "send message", "send the message", "send this message", "send my message",
    "send it now", "send it", "send now", "okay send message", "ok send message",
    "please send message", "please send", "okay send", "ok send", "send",
    "మెసేజ్ పంపు", "మెసేజ్ పంపించు", "పంపు", "పంపించు", "సెండ్ మెసేజ్", "సెండ్ చేయి", "సెండ్",
    "मैसेज भेजो", "मैसेज भेज दो", "सेंड मैसेज", "सेंड करो", "भेज दो", "भेजो", "सेंड",
}
_WA_SEND_TRAILING_RE = re.compile(
    r'\s+(?:please send message|okay send message|ok send message|send the message|send this message|send my message|send message|send it now|send it|send now|okay send|ok send|please send|send|మెసేజ్ పంపించు|మెసేజ్ పంపు|సెండ్ మెసేజ్|సెండ్ చేయి|పంపించు|పంపు|సెండ్|मैसेज भेज दो|मैसेज भेजो|सेंड मैसेज|सेंड करो|भेज दो|भेजो|सेंड)$',
    re.IGNORECASE,
)
_WA_CLEAR_WORDS = {
    "clear message", "clear the message", "clear draft", "clear all",
    "delete message", "delete draft", "reset message", "reset draft",
    "start over", "clear",
    "మెసేజ్ క్లియర్", "మెసేజ్ క్లియర్ చేయి", "క్లియర్ మెసేజ్", "డ్రాఫ్ట్ క్లియర్ చేయి", "మళ్ళీ చెప్పు", "క్లియర్",
    "मैसेज क्लियर करो", "क्लियर मैसेज", "मैसेज साफ करो", "मैसेज डिलीट करो", "फिर से शुरू", "साफ करो", "क्लियर",
}
_WA_UNDO_WORDS = {
    "undo message", "undo the message", "undo last message", "undo last line",
    "undo last", "delete last message", "delete last line",
    "remove last message", "remove last line", "remove last", "undo",
    "మెసేజ్ అండూ", "అండూ మెసేజ్", "మెసేజ్ అండూ చేయి", "చివరి లైన్ తొలగించు", "చివరిది తొలగించు", "వెనక్కి",
    "मैसेज अंडू", "अंडू मैसेज", "मैसेज अंडू करो", "आखिरी लाइन हटाओ", "आखिरी हटाओ",
}
_WA_CANCEL_WORDS = {
    "cancel message", "cancel the message", "cancel draft", "stop message",
    "abort message", "discard message", "cancel whatsapp", "cancel",
    "మెసేజ్ క్యాన్సల్", "మెసేజ్ క్యాన్సల్ చేయి", "క్యాన్సల్ మెసేజ్", "మెసేజ్ రద్దు చేయి", "రద్దు చేయి",
    "मैसेज कैंसिल", "मैसेज कैंसिल करो", "कैंसिल मैसेज", "मैसेज रद्द करो", "रद्द करो",
}
_WA_READ_WORDS = {
    "read message", "read the message", "read draft", "repeat message",
    "what did i say", "read it",
    "మెసేజ్ చదువు", "मैसेज पढ़ो",
}


def start_whatsapp_dictation(name: str, lang: str = "en") -> str:
    """Validates contact in Firebase and enters listen-until-'send' dictation mode strictly in English."""
    global PENDING_WHATSAPP_MSG
    from controllers.whatsapp_controller import find_contact

    resolved_name, resolved_phone = find_contact(name)
    if not resolved_phone:
        return f"Contact {name} was not found in your Firebase contacts, sir."

    PENDING_WHATSAPP_MSG = {
        "name": resolved_name,
        "phone": resolved_phone,
        "parts": [],
    }
    return f"Ready to message {resolved_name}, sir. Speak your message in English, and say send message when you are done."


def _handle_whatsapp_dictation(raw_query: str, lang: str = "en") -> bool:
    """Accumulates spoken message phrases strictly in English until user says 'send message'."""
    global PENDING_WHATSAPP_MSG
    from services.ui_server import update_ui_state

    draft = PENDING_WHATSAPP_MSG
    if not draft:
        return False

    q_clean = raw_query.strip()
    q_norm = normalize_command_text(q_clean)

    # 0. Cancel / discard draft explicitly
    if q_norm in _WA_CANCEL_WORDS:
        target_name = draft["name"]
        PENDING_WHATSAPP_MSG = None
        speak(f"Message to {target_name} cancelled, sir.", "en")
        return True

    # 1. Clear / restart draft
    if q_norm in _WA_CLEAR_WORDS:
        draft["parts"] = []
        speak(f"Draft cleared for {draft['name']}, sir. You can speak a new message.", "en")
        return True

    # 2. Undo last phrase
    if q_norm in _WA_UNDO_WORDS:
        if draft["parts"]:
            draft["parts"].pop()
            speak("Removed the last line, sir. Keep speaking or say send message.", "en")
        else:
            speak("Your message draft is already empty, sir.", "en")
        return True

    # 3. Read back current draft
    if q_norm in _WA_READ_WORDS:
        current = " ".join(draft["parts"]).strip()
        if current:
            speak(f"Your message to {draft['name']} says: {current}", "en")
        else:
            speak(f"You have not spoken any message for {draft['name']} yet, sir.", "en")
        return True

    # 4. Check explicit SEND trigger (standalone OR at the very end of the utterance)
    should_send = False
    text_to_append = q_clean
    if q_norm in _WA_SEND_EXACT:
        should_send = True
        text_to_append = ""
    else:
        m = _WA_SEND_TRAILING_RE.search(q_norm)
        if m:
            should_send = True
            text_to_append = q_clean.rstrip(".!?")[:min(m.start(), len(q_clean.rstrip(".!?")))].strip()

    if text_to_append:
        draft["parts"].append(text_to_append)

    if should_send:
        full_message = " ".join(p for p in draft["parts"] if p).strip()
        if not full_message:
            speak("Your message is empty, sir. Please speak your message before saying send message.", "en")
            return True

        target_name = draft["name"]
        target_phone = draft["phone"]
        PENDING_WHATSAPP_MSG = None

        from controllers.whatsapp_controller import send_whatsapp_message
        speak(f"Sending message to {target_name}, sir.", "en")
        result = send_whatsapp_message(target_name, full_message, phone=target_phone)
        speak(result, "en")
        return True

    # 5. Otherwise keep listening silently & show live draft in UI
    preview = " ".join(draft["parts"]).strip()
    print(f"[WhatsApp Draft -> {draft['name']}] {preview}")
    update_ui_state("listening", message=f"Draft for {draft['name']}: {preview}  (say 'send message' when done)")
    return True


_CODE_LANG_MAP = {
    "python": "python", "py": "python",
    "java": "java",
    "cpp": "cpp", "c++": "cpp", "c plus plus": "cpp", "cplusplus": "cpp",
    "c": "c",
    "php": "php",
    "javascript": "javascript", "js": "javascript",
    "html": "html",
    # Telugu (normal & spaced STT)
    "పైథాన్": "python", "పైతాన్": "python", "పై తాన్": "python",
    "జావా": "java", "జా వా": "java",
    "సిప్లస్ప్లస్": "cpp", "సి ప్లస్ ప్లస్": "cpp", "సి ప్లస్": "cpp",
    "సి": "c", "సీ": "c",
    "పిహెచ్పి": "php", "పిహెచ్ పి": "php", "పిహెచ్‌పి": "php",
    "జావాస్క్రిప్ట్": "javascript", "జావా స్క్రిప్ట్": "javascript",
    "హెచ్టిఎమ్ఎల్": "html", "హెచ్టిఎంఎల్": "html", "హెచ్ టీ ఎం ఎల్": "html",
    # Hindi (normal & spaced STT)
    "पायथन": "python", "पाइथन": "python", "पाईथन": "python",
    "जावा": "java",
    "सीप्लसप्लस": "cpp", "सी प्लस प्लस": "cpp",
    "सी": "c",
    "पीएचपी": "php",
    "जावास्क्रिप्ट": "javascript", "जावा स्क्रिप्ट": "javascript",
    "एचटीएमएल": "html",
}


def extract_code_language(text: str) -> str | None:
    """Extracts a supported programming language name from a spoken phrase (EN/TE/HI/compact)."""
    import difflib
    if not text:
        return None
    norm = normalize_command_text(text)
    if norm in _CODE_LANG_MAP:
        return _CODE_LANG_MAP[norm]
    compact = norm.replace(" ", "")
    if compact in _CODE_LANG_MAP:
        return _CODE_LANG_MAP[compact]

    for key in sorted(_CODE_LANG_MAP.keys(), key=len, reverse=True):
        if key == "c":
            continue
        if re.search(rf'(?:^|\s){re.escape(key)}(?:\s|$)', norm):
            return _CODE_LANG_MAP[key]

    if re.search(r'\b(?:in c|c language|c program|c code)\b', norm):
        return "c"

    for tok in norm.split():
        close = difflib.get_close_matches(tok, ("python", "java", "javascript", "html", "php", "cpp"), n=1, cutoff=0.78)
        if close:
            return close[0]
    return None


def detect_code_request_task(raw_query: str) -> str | None:
    """Extracts the coding topic from natural EN, TE/Tenglish, or HI/Hinglish code requests."""
    q = normalize_command_text(raw_query)
    if not q:
        return None
    # Guard: never hijack questions like "what is source code" or "కోడ్ అంటే ఏమిటి"
    if re.match(r'^(?:what|why|how|who|when|where)\b', q) or any(m in q for m in ("గురించి", "అంటే ఏ", "अर्थ", "मतलब", "क्या है")):
        return None

    patterns = (
        # English
        r'^(?:please\s+)?(?:i\s+want|i\s+need|give\s+me|write|generate|create|make|build|show\s+me)\s+(?:a|the|some)?\s*(?:source\s+)?(?:code|program|script)\s+(?:for|to|of|about|on)\s+(.+)$',
        r'^(?:write|generate|create|make)\s+(?:a|the)?\s*([a-z0-9\s+#.-]+?)\s+(?:code|program|script)$',
        # Telugu & Tenglish (captures mixed 'palindrome number key code rayi', 'పాలిండ్రోమ్ నెంబర్ కి కోడ్ రాయండి')
        r'^(.+?)\s+(?:ki|key|ku|kosam|కి|కు|కోసం)\s+(?:code|program|కోడ్|ప్రోగ్రామ్)\s+(?:rayi|raayi|rayandi|rayu|rasi\s+ivvu|cheyi|ivvu|రాయి|రాయ్|రాయండి|రాసి\s+ఇవ్వు|తయారు\s+చేయి|చేయి|ఇవ్వు)$',
        r'^(.+?)\s+(?:code|program|కోడ్|ప్రోగ్రామ్)\s+(?:rayi|raayi|rayandi|rayu|rasi\s+ivvu|తయారు\s+చేయి|రాయి|రాయ్|రాయండి)$',
        # Hindi & Hinglish (captures mixed 'palindrome number ke liye code likho', 'फाइबोनैचि का कोड लिखो')
        r'^(.+?)\s+(?:ke\s+liye|ki|ka|के\s+लिए|की|का)\s+(?:code|program|कोड|प्रोग्राम)\s+(?:likho|likhiye|likh\s+do|banao|bana\s+do|do|लिखो|लिखिए|बनाओ|तैयार\s+करो)$',
        r'^(.+?)\s+(?:code|program|कोड|प्रोग्राम)\s+(?:likho|likhiye|likh\s+do|banao|bana\s+do|लिखो|लिखिए|बनाओ|तैयार\s+करो)$',
    )
    for pat in patterns:
        m = re.match(pat, q, re.IGNORECASE)
        if m:
            task = m.group(1).strip(" .?!,-")
            if task and len(task) >= 2:
                return task
    return None


def generate_and_save_code(task: str, language: str, lang: str) -> bool:
    """Generates clean compilable code via Groq with retry guard and saves a non-empty PDF to Desktop."""
    from controllers.code_controller import save_code_as_pdf, _clean_code
    from core.groq_engine import call_groq_chat, normalize_to_english_command

    pdf_task = str(task or "").strip() or f"{language} program"
    if re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', pdf_task):
        norm_task = normalize_to_english_command(pdf_task, lang if lang in ("te", "hi") else "te")
        if norm_task and norm_task != "CHAT":
            pdf_task = norm_task
        else:
            pdf_task = f"{language.upper()} Code Generation"

    gen_msg = {
        "en": f"Generating {language} code, sir.",
        "te": f"{language} కోడ్ తయారు చేస్తున్నాను సార్.",
        "hi": f"{language} कोड तैयार कर रहा हूँ सर।",
    }
    speak(gen_msg.get(lang, gen_msg["en"]), lang)

    code_prompt = (
        f"Write complete, clean, working {language} code for: {pdf_task}. "
        f"Interpret any minor speech transcription typos intelligently. "
        f"Use plain ASCII English comments only. Return ONLY the code inside one ```{language} ... ``` block."
    )
    messages = [
        {"role": "system", "content": f"You are an expert programmer. Output ONLY valid working {language} code inside a single ```{language} ... ``` block. Never output an empty code block or prose."},
        {"role": "user", "content": code_prompt},
    ]

    code_result = call_groq_chat(messages, max_tokens=1600, temperature=0.1, prefer_fast=False, timeout=25)
    cleaned = _clean_code(code_result or "")
    if len(re.sub(r'\s+', '', cleaned)) < 10:
        code_result = call_groq_chat(messages, max_tokens=1600, temperature=0.2, prefer_fast=False, timeout=30)
        cleaned = _clean_code(code_result or "")

    if len(re.sub(r'\s+', '', cleaned)) >= 10:
        final_msg = save_code_as_pdf(code_result or cleaned, language=language, task=pdf_task)
        speak(_localize_tool_result(final_msg, lang), lang)
        return True

    err_code = {
        "en": "Sorry, I could not generate valid code for that request, sir.",
        "te": "క్షమించండి సార్, సరైన కోడ్ తయారు చేయలేకపోయాను.",
        "hi": "माफ करना सर, मैं सही कोड तैयार नहीं कर सका।",
    }
    speak(err_code.get(lang, err_code["en"]), lang)
    return True

# ================== LANGUAGE MESSAGES ==================
MESSAGES = {
    "open_app": {
        "en": "Opening {app}, sir.",
        "te": "{app} ఓపెన్ చేస్తున్నాను సార్.",
        "hi": "{app} खोल रहा हूँ सर।"
    },
    "close_app": {
        "en": "Closing {app}, sir.",
        "te": "{app} మూసేస్తున్నాను సార్.",
        "hi": "{app} बंद कर रहा हूँ सर।"
    },
    "app_not_found": {
        "en": "I could not find that application, sir.",
        "te": "ఆ యాప్ నాకు కనిపించలేదు సార్.",
        "hi": "मुझे वह ऐप नहीं मिला सर।"
    },
    "time": {
        "en": "The time is {value}, sir.",
        "te": "ఇప్పుడు సమయం {value}, సార్.",
        "hi": "अभी समय {value} है सर।"
    },
    "date": {
        "en": "Today's date is {value}, sir.",
        "te": "ఈ రోజు తేదీ {value}, సార్.",
        "hi": "आज की तारीख {value} है सर।"
    },
    "day": {
        "en": "Today is {value}, sir.",
        "te": "ఈ రోజు {value}, సార్.",
        "hi": "आज {value} है सर।"
    },
    "screenshot": {
        "en": "Screenshot taken, sir.",
        "te": "స్క్రీన్ షాట్ తీసాను సార్.",
        "hi": "स्क्रीनशॉट लिया गया सर।"
    },
    "wifi_on": {
        "en": "WiFi turned on, sir.",
        "te": "వైఫై ఆన్ చేశాను సార్.",
        "hi": "वाईफाई चालू कर दिया सर।"
    },
    "wifi_off": {
        "en": "WiFi turned off, sir.",
        "te": "వైఫై ఆఫ్ చేశాను సార్.",
        "hi": "वाईफाई बंद कर दिया सर।"
    },
    "bluetooth": {
        "en": "Opening Bluetooth settings, sir.",
        "te": "బ్లూటూత్ సెట్టింగ్స్ ఓపెన్ చేస్తున్నాను సార్.",
        "hi": "ब्लूटूथ सेटिंग्स खोल रहा हूँ सर।"
    },
    "hotspot": {
        "en": "Opening Hotspot settings, sir.",
        "te": "హాట్‌స్పాట్ సెట్టింగ్స్ ఓపెన్ చేస్తున్నాను సార్.",
        "hi": "हॉटस्पॉट सेटिंग्स खोल रहा हूँ सर।"
    },
    "volume_set": {
        "en": "Volume set to {value} percent, sir.",
        "te": "వాల్యూమ్ {value} శాతానికి సెట్ చేశాను సార్.",
        "hi": "वॉल्यूम {value} प्रतिशत पर सेट किया सर।"
    },
    "volume_up": {
        "en": "Volume increased, sir.",
        "te": "వాల్యూమ్ పెంచాను సార్.",
        "hi": "वॉल्यूम बढ़ा दिया सर।"
    },
    "volume_down": {
        "en": "Volume decreased, sir.",
        "te": "వాల్యూమ్ తగ్గించాను సార్.",
        "hi": "वॉल्यूम कम कर दिया सर।"
    },
    "confirm": {
        "en": "Are you sure, sir?",
        "te": "మీకు ఖచ్చితంగా కావాలా సార్?",
        "hi": "क्या आप निश्चित हैं सर?"
    },
    "cancel": {
        "en": "Cancelled, sir.",
        "te": "రద్దు చేశాను సార్.",
        "hi": "रद्द कर दिया सर।"
    },
    "ask_language": {
        "en": "In which programming language should I write this code, sir?",
        "te": "ఈ కోడ్ ఏ ప్రోగ్రామింగ్ భాషలో వ్రాయాలి సార్?",
        "hi": "यह कोड किस प्रोग्रामिंग भाषा में लिखा जाना चाहिए सर?"
    },
    "creator": {
        "en": "I was created by Chaitanya, sir.",
        "te": "నన్ను చైతన్య సృష్టించారు సార్.",
        "hi": "मुझे चैतन्य ने बनाया है सर।"
    },
    "identity": {
        "en": "I am Friday, an advanced male artificial intelligence voice assistant, sir.",
        "te": "నేను ఫ్రైడే, ఒక అడ్వాన్స్‌డ్ పురుష ఆర్టిఫిషియల్ ఇంటెలిజెన్స్ వాయిస్ అసిస్టెంట్‌ని సార్.",
        "hi": "मैं फ्राइडे हूँ, एक उन्नत पुरुष आर्टिफिशियल इंटेलिजेंस वॉयस असिस्टेंट सर।"
    }
}

def msg(key, lang, **kw):
    return MESSAGES[key].get(lang, MESSAGES[key]["en"]).format(**kw)

# ================== MAIN ENGINE ==================

from utils.constants import YES_WORDS, NO_WORDS, is_stop_command, is_cancel_command, normalize_command_text
# ================== SYSTEM COMMAND KEYWORDS ==================
WIFI_ON_WORDS = (
    "wifi on",
    "వైఫై ఆన్",
    "వైఫై ఆన్ చేయి",
    "वाईफाई चालू",
    "वाईफाई ऑन"
)

WIFI_OFF_WORDS = (
    "wifi off",
    "వైఫై ఆఫ్",
    "వైఫై ఆఫ్ చేయి",
    "वाईफाई बंद",
    "वाईफाई ऑफ"
)

BLUETOOTH_WORDS = (
    "bluetooth",
    "బ్లూటూత్",
    "ब्लूटूथ"
)

HOTSPOT_WORDS = (
    "hotspot",
    "హాట్స్పాట్",
    "హాట్‌స్పాట్",
    "हॉटस्पॉट"
)

VOLUME_WORDS = (
    "volume", "వాల్యూమ్", "ఆవాజ్",
    "आवाज", "आवाज़", "वॉल्यूम", "ध्वनि", "तेज़", "कम"
)

def offline_response(query, lang="en"):
    global PENDING_CONFIRM, PENDING_CODE_DATA, PENDING_WHATSAPP_MSG, PENDING_WHATSAPP_CONTACT, PENDING_WEBSITE_ACTION
    q = query.lower().strip()
    now = datetime.datetime.now()

    if is_stop_command(q):
        stop_speaking()
        clear_pending_states()
        return True

    # ----- WHATSAPP GUIDED CONTACT SAVE ("name" -> "phone", English-only) -----
    if PENDING_WHATSAPP_CONTACT:
        return _handle_whatsapp_contact_save(query, "en")

    if is_cancel_command(q):
        stop_speaking()
        clear_pending_states()
        speak(msg("cancel", lang), lang)
        return True

    # ----- GUIDED WEBSITE NAME CAPTURE (listening in en-IN) -----
    if PENDING_WEBSITE_ACTION:
        action = PENDING_WEBSITE_ACTION
        PENDING_WEBSITE_ACTION = None
        if any(w in q for w in NO_WORDS):
            speak(msg("cancel", lang), lang)
            return True
        site_target = re.sub(r'^(?:open|launch|close|website|site|the)\s+', '', q).strip()
        site_target = re.sub(r'\s+(?:website|site)$', '', site_target).strip()
        if not site_target:
            PENDING_WEBSITE_ACTION = action
            ask_site = {
                "en": f"Please tell me the website name to {action}, sir.",
                "te": "దయచేసి వెబ్సైట్ పేరు చెప్పండి సార్.",
                "hi": "कृपया वेबसाइट का नाम बताएं सर।",
            }
            speak(ask_site.get(lang, ask_site["en"]), lang)
            return True

        from controllers.browser_controller import open_website, close_website
        if action == "open":
            if open_website(site_target):
                speak(msg("open_app", lang, app=site_target), lang)
            else:
                speak(_localize_tool_result(f"I could not find the website {site_target}, sir.", lang), lang)
        else:
            PENDING_CONFIRM = lambda: speak(_localize_tool_result(close_website(site_target), lang), lang)
            speak(msg("confirm", lang), lang)
        return True

    # ----- TRIGGER GUIDED CONTACT SAVE (English-only across all modes) -----
    q_trigger = normalize_command_text(q)
    if q_trigger in _CONTACT_SAVE_TRIGGERS:
        speak(start_whatsapp_contact_flow("en"), "en")
        return True

    # ----- WHATSAPP MULTI-TURN DICTATION ("listen until 'send'", English-only) -----
    if PENDING_WHATSAPP_MSG:
        return _handle_whatsapp_dictation(query, "en")

    # ----- CONFIRMATION -----
    if PENDING_CONFIRM:
        if any(word in q for word in YES_WORDS):
            action = PENDING_CONFIRM
            PENDING_CONFIRM = None
            action()
            return True

        if any(word in q for word in NO_WORDS) or is_cancel_command(q) or is_stop_command(q):
            speak(msg("cancel", lang), lang)
            PENDING_CONFIRM = None
            return True

        # ⛔ Ignore everything else while waiting for yes/no
        return True

    # ----- CODE LANGUAGE CAPTURE -----
    if PENDING_CODE_DATA:
        # Check if user wants to cancel the code request
        if is_cancel_command(q) or is_stop_command(q) or any(w in q for w in NO_WORDS):
            PENDING_CODE_DATA = None
            speak(msg("cancel", lang), lang)
            return True

        language = extract_code_language(q)
        if not language:
            retry_lang = {
                "en": "I did not catch that language, sir. Please say Python, Java, C++, JavaScript, C, PHP, or HTML.",
                "te": "ఆ భాష నాకు సరిగ్గా వినిపించలేదు సార్. పైథాన్, జావా, సి ప్లస్ ప్లస్, జావాస్క్రిప్ట్, లేదా హెచ్టిఎంఎల్ అని చెప్పండి.",
                "hi": "मुझे वह भाषा समझ नहीं आई सर। कृपया पायथन, जावा, सी प्लस प्लस, जावास्क्रिप्ट, या एचटीएमएल बोलें।",
            }
            speak(retry_lang.get(lang, retry_lang["en"]), lang)
            return True

        task = PENDING_CODE_DATA
        PENDING_CODE_DATA = None
        return generate_and_save_code(task, language, lang)


    # Use normalized command text for reliable EN/TE/HI matching across ALL features
    q_cmd = normalize_command_text(q)

    # ----- WHATSAPP REJECT / END CALL (English reply across EN/TE/HI) -----
    _wa_reject_phrases = (
        "reject whatsapp call", "decline whatsapp call", "end whatsapp call",
        "hang up whatsapp", "reject call", "decline call", "end call", "cancel call", "hang up",
        "వాట్సాప్ కాల్ కట్ చేయి", "కాల్ కట్ చేయి", "రిజెక్ట్ కాల్", "కాల్ రిజెక్ట్ చేయి", "వాట్సాప్ కాల్ రిజెక్ట్ చేయి",
        "व्हाट्सएप कॉल रिजेक्ट करो", "व्हाट्सएप कॉल कट करो", "कॉल कट करो", "कॉल रिजेक्ट करो",
    )
    if any(p in q_cmd for p in _wa_reject_phrases):
        from controllers.whatsapp_controller import reject_call
        speak(reject_call(), "en")
        return True

    # ----- ENGLISH WHATSAPP DIRECT FAST PATHS (speak strictly in English across EN/TE/HI) -----
    _en_wa_video = re.match(r'^(?:video call|make a video call to|whatsapp video call)\s+(.+?)(?:\s+on whatsapp)?$', q_cmd)
    if _en_wa_video and ("whatsapp" in q_cmd or q_cmd.startswith("video call ")):
        from controllers.whatsapp_controller import make_whatsapp_call
        speak(make_whatsapp_call(_en_wa_video.group(1).strip(), video=True), "en")
        return True

    _en_wa_voice = re.match(r'^(?:call|voice call|audio call|make a call to|call to)\s+(.+?)\s+on whatsapp$', q_cmd)
    if _en_wa_voice:
        from controllers.whatsapp_controller import make_whatsapp_call
        speak(make_whatsapp_call(_en_wa_voice.group(1).strip(), video=False), "en")
        return True

    _en_wa_oneshot = re.match(r'^send (?:a )?whatsapp message to (.+?) saying (.+)$', q_cmd)
    if _en_wa_oneshot:
        from controllers.whatsapp_controller import send_whatsapp_message
        speak(send_whatsapp_message(_en_wa_oneshot.group(1).strip(), _en_wa_oneshot.group(2).strip()), "en")
        return True

    _en_wa_draft = re.match(r'^(?:send (?:a )?whatsapp message to|message)\s+(.+?)(?:\s+on whatsapp)?$', q_cmd)
    if _en_wa_draft and "whatsapp" in q_cmd:
        speak(start_whatsapp_dictation(_en_wa_draft.group(1).strip(), "en"), "en")
        return True

    # ----- DIRECT CODE REQUEST (EN / TE / Tenglish / HI / Hinglish -> ALWAYS ask language) -----
    _direct_code_task = detect_code_request_task(q)
    if _direct_code_task:
        clean_task = _direct_code_task
        if re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', clean_task):
            from core.groq_engine import normalize_to_english_command
            norm_task = normalize_to_english_command(f"write code for {clean_task}", lang if lang in ("te", "hi") else "te")
            if norm_task and norm_task != "CHAT" and not re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', norm_task):
                clean_task = norm_task
        PENDING_CODE_DATA = clean_task
        speak(msg("ask_language", lang), lang)
        return True

    # ----- IDENTITY / CREATOR -----
    creator_keywords = (
        "who invented you", "who discovered you", "who created you", "who made you",
        "నిన్ను ఎవరు కనిపెట్టారు", "నిన్ను ఎవరు సృష్టించారు", "నిన్ను ఎవరు తయారు చేశారు",
        "నిన్ను ఎవరు చేశారు", "నీ క్రియేటర్ ఎవరు",
        "तुम्हें किसने बनाया", "तुम्हें किसने खोजा", "तुम्हें किसने तैयार किया",
        "तुम्हारा क्रिएटर कौन है", "आप को किसने बनाया", "आपको किसने बनाया",
    )
    if any(word in q_cmd for word in creator_keywords):
        speak(msg("creator", lang), lang)
        return True

    identity_keywords = (
        "who are you", "what are you", "what is your name",
        "నీవు ఎవరివి", "నువ్వు ఎవరు", "నీ పేరు ఏమిటి", "నీ పేరేంటి", "మీ పేరు ఏమిటి", "నీ పేరు ఏంటి",
        "तुम कौन हो", "आप कौन हैं", "आप कौन हो", "तुम्हारा नाम क्या है", "आपका नाम क्या है",
    )
    if any(word in q_cmd for word in identity_keywords) and "how are you" not in q_cmd:
        speak(msg("identity", lang), lang)
        return True

    # ----- TIME / DATE / DAY (Pure EN / TE / HI) -----
    if any(word in q_cmd for word in ("time", "సమయం", "టైమ్", "టైం", "समय", "टाइम")):
        speak(msg("time", lang, value=_format_local_datetime(now, lang, "time")), lang)
        return True

    if any(word in q_cmd for word in ("date", "తేదీ", "తేది", "డేట్", "तारीख", "डेट")):
        speak(msg("date", lang, value=_format_local_datetime(now, lang, "date")), lang)
        return True

    if any(word in q_cmd for word in ("what day", "ఏ వారం", "ఏం వారం", "ఈ రోజు ఏ వారం", "कौन सा दिन", "कौन सा वार", "आज क्या दिन")) and "weather" not in q_cmd and "వాతావరణం" not in q_cmd:
        speak(msg("day", lang, value=_format_local_datetime(now, lang, "day")), lang)
        return True

    # ----- ALARM SETTING -----
    alarm_time_str = None
    from controllers.alarm_controller import parse_time, set_windows_alarm

    TELUGU_NUMS = {
        "సున్నా": "0", "సున్న": "0", "పదకొండు": "11", "పన్నెండు": "12",
        "ఒకటి": "1", "రెండు": "2", "మూడు": "3", "నాలుగు": "4",
        "అయిదు": "5", "ఐదు": "5", "ఆరు": "6", "ఏడు": "7",
        "ఎనిమిది": "8", "తొమ్మిది": "9", "పది": "10",
    }
    HINDI_NUMS = {
        "ग्यारह": "11", "बारह": "12", "शून्य": "0", "जीरो": "0",
        "एक": "1", "दो": "2", "तीन": "3", "चार": "4",
        "पाँच": "5", "पांच": "5", "छह": "6", "छः": "6", "छे": "6",
        "सात": "7", "आठ": "8", "नौ": "9", "दस": "10",
    }

    def normalize_to_digits(text, num_map):
        for word, digit in num_map.items():
            text = text.replace(word, digit)
        return text

    alarm_keywords = (
        "alarm", "wake me up", "wake me",
        "అలారం", "నన్ను లేపు", "లేపు", "నిద్ర లేపు",
        "अलार्म", "उठाओ", "जगाओ"
    )

    if any(k in q_cmd for k in alarm_keywords):
        norm_q = q_cmd
        if lang == "te":
            norm_q = normalize_to_digits(norm_q, TELUGU_NUMS)
        elif lang == "hi":
            norm_q = normalize_to_digits(norm_q, HINDI_NUMS)
            
        h, m, ap = parse_time(norm_q)
        if h:
            alarm_time_str = f"{h}:{m} {ap}"

    if alarm_time_str:
        spoken_alarm = _format_local_datetime(now, lang, "alarm", alarm_time_str)
        setting_msg = {
            "en": f"Setting an alarm for {spoken_alarm}.",
            "te": f"{spoken_alarm} కి అలారం సెట్ చేస్తున్నాను సార్.",
            "hi": f"{spoken_alarm} के लिए अलार्म सेट कर रहा हूँ सर।"
        }
        speak(setting_msg.get(lang, setting_msg["en"]), lang)
        result_msg = set_windows_alarm(alarm_time_str)
        done_msg = {
            "en": result_msg,
            "te": f"అలారం సెట్ అయింది: {spoken_alarm} సార్.",
            "hi": f"अलार्म सेट हो गया: {spoken_alarm} सर।"
        }
        speak(done_msg.get(lang, result_msg), lang)
        return True

    # ----- SCREENSHOT -----
    if any(w in q_cmd for w in ("screenshot", "screen shot", "స్క్రీన్ షాట్", "స్క్రీన్షాట్", "स्क्रीन शॉट", "स्क्रीनशॉट")):
        img = ImageGrab.grab()
        img.save(f"screenshot_{now.strftime('%H%M%S')}.png")
        speak(msg("screenshot", lang), lang)
        return True

    # ----- OPEN WEBSITE / APP (EN / TE / HI word orders + guided en-IN website capture) -----
    website_keywords = ("website", "వెబ్సైట్", "वेबसाइट")
    if q_cmd in (
        "open website", "open a website", "launch website",
        "ఓపెన్ వెబ్సైట్", "వెబ్సైట్ ఓపెన్ చేయి", "వెబ్సైట్ తెరువు",
        "वेबसाइट खोलो", "वेबसाइट ओपन करो",
    ):
        PENDING_WEBSITE_ACTION = "open"
        ask_open = {
            "en": "Which website should I open, sir? Please say the website name.",
            "te": "ఏ వెబ్సైట్ ఓపెన్ చేయాలి సార్? వెబ్సైట్ పేరు ఇంగ్లీష్‌లో చెప్పండి.",
            "hi": "कौन सी वेबसाइट खोलनी है सर? कृपया वेबसाइट का नाम बताएं।",
        }
        speak(ask_open.get(lang, ask_open["en"]), lang)
        return True

    if q_cmd in (
        "close website", "close a website",
        "క్లోజ్ వెబ్సైట్", "వెబ్సైట్ క్లోజ్ చేయి", "వెబ్సైట్ మూసేయి",
        "वेबसाइट बंद करो", "वेबसाइट क्लोज करो",
    ):
        PENDING_WEBSITE_ACTION = "close"
        ask_close = {
            "en": "Which website tab should I close, sir? Please say the website name.",
            "te": "ఏ వెబ్సైట్ ట్యాబ్ మూసేయాలి సార్? వెబ్సైట్ పేరు ఇంగ్లీష్‌లో చెప్పండి.",
            "hi": "कौन सा वेबसाइट टैब बंद करना है सर? कृपया वेबसाइट का नाम बताएं।",
        }
        speak(ask_close.get(lang, ask_close["en"]), lang)
        return True

    open_target = None
    for prefix in ("open ", "launch ", "ఓపెన్ ", "खोलो ", "ओपन "):
        if q_cmd.startswith(prefix):
            open_target = q_cmd[len(prefix):].strip()
            break
    if not open_target:
        for suffix in (" open చేయి", " ఓపెన్ చేయి", " తెరువు", " खोलो", " ओपन करो"):
            if q_cmd.endswith(suffix):
                open_target = q_cmd[:-len(suffix)].strip()
                break

    if open_target and any(w in q_cmd for w in website_keywords):
        from controllers.browser_controller import open_website, _normalize_site_name
        norm_site = _normalize_site_name(open_target)
        # Never open non-ASCII Telugu/Hindi words as a .com domain; normalize via English brain first
        if lang in ("te", "hi") and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', norm_site):
            return False
        if open_website(open_target):
            speak(msg("open_app", lang, app=norm_site), lang)
            return True
        not_found_site = {
            "en": f"I could not find the website {norm_site}, sir.",
            "te": f"{norm_site} వెబ్సైట్ నాకు కనిపించలేదు సార్.",
            "hi": f"मुझे {norm_site} वेबसाइट नहीं मिली सर।",
        }
        speak(not_found_site.get(lang, not_found_site["en"]), lang)
        return True

    if open_target:
        from controllers.app_controller import SYSTEM_APPS, APP_INDEX, fuzzy_match, normalize_app_name
        from controllers.browser_controller import is_known_website, open_website, _normalize_site_name

        app_norm = normalize_app_name(open_target)
        site_norm = _normalize_site_name(open_target)

        if lang in ("te", "hi") and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', app_norm) and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', site_norm):
            return False

        if app_norm not in SYSTEM_APPS and is_known_website(open_target):
            if open_website(open_target):
                speak(msg("open_app", lang, app=site_norm), lang)
                return True

        is_app = bool(
            app_norm in SYSTEM_APPS
            or fuzzy_match(app_norm, SYSTEM_APPS.keys())
            or any(app_norm in k for k in APP_INDEX)
            or fuzzy_match(app_norm, list(APP_INDEX.keys()))
        )
        if is_app:
            open_app(open_target, lang, msg)
            return True

        if open_website(open_target):
            speak(msg("open_app", lang, app=site_norm), lang)
            return True

        not_found_any = {
            "en": f"I could not find any app or website named {open_target}, sir.",
            "te": f"{open_target} అనే యాప్ లేదా వెబ్సైట్ నాకు కనిపించలేదు సార్.",
            "hi": f"मुझे {open_target} नाम का कोई ऐप या वेबसाइट नहीं मिली सर।",
        }
        speak(not_found_any.get(lang, not_found_any["en"]), lang)
        return True

    # ----- CLOSE WEBSITE / APP (EN / TE / HI word orders) -----
    close_target = None
    for prefix in ("close ", "క్లోజ్ ", "बंद करो ", "बंद ", "क्लोज "):
        if q_cmd.startswith(prefix):
            close_target = q_cmd[len(prefix):].strip()
            break
    if not close_target:
        for suffix in (" క్లోజ్ చేయి", " మూసేయి", " బంద్ చేయి", " बंद करो", " बंद", " क्लोज करो"):
            if q_cmd.endswith(suffix):
                close_target = q_cmd[:-len(suffix)].strip()
                break

    if close_target and any(w in q_cmd for w in website_keywords):
        from controllers.browser_controller import close_website, _normalize_site_name
        website_to_close = close_target
        for w in website_keywords:
            if website_to_close.endswith(w):
                website_to_close = website_to_close[:-len(w)].strip()
                break
        if lang in ("te", "hi") and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', _normalize_site_name(website_to_close)):
            return False
        PENDING_CONFIRM = lambda: speak(_localize_tool_result(close_website(website_to_close), lang), lang)
        speak(msg("confirm", lang), lang)
        return True

    if close_target:
        from controllers.app_controller import APP_PROCESS_MAP, normalize_app_name, fuzzy_match
        from controllers.browser_controller import close_website, _normalize_site_name

        app_norm = normalize_app_name(close_target)
        site_norm = _normalize_site_name(close_target)
        if lang in ("te", "hi") and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', app_norm) and re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', site_norm):
            return False

        is_close_app = bool(
            app_norm in ("file manager", "file explorer", "explorer", "whatsapp", "camera", "microsoft store")
            or app_norm in APP_PROCESS_MAP
            or fuzzy_match(app_norm, APP_PROCESS_MAP.keys())
        )
        if is_close_app:
            PENDING_CONFIRM = lambda: close_app(close_target, lang, msg)
        else:
            PENDING_CONFIRM = lambda: speak(_localize_tool_result(close_website(close_target), lang), lang)
        speak(msg("confirm", lang), lang)
        return True

    # ----- WIFI -----
    if any(word in q_cmd for word in WIFI_ON_WORDS):
        ok, err_msg = wifi(True)
        if ok:
            speak(msg("wifi_on", lang), lang)
        else:
            speak(_localize_tool_result(err_msg, lang), lang)
        return True

    if any(word in q_cmd for word in WIFI_OFF_WORDS):
        def _do_wifi_off():
            ok, err_msg = wifi(False)
            if ok:
                speak(msg("wifi_off", lang), lang)
            else:
                speak(_localize_tool_result(err_msg, lang), lang)

        PENDING_CONFIRM = _do_wifi_off
        speak(msg("confirm", lang), lang)
        return True

    # ----- BLUETOOTH / HOTSPOT -----
    if any(word in q_cmd for word in BLUETOOTH_WORDS):
        bluetooth()
        speak(msg("bluetooth", lang), lang)
        return True

    if any(word in q_cmd for word in HOTSPOT_WORDS):
        hotspot()
        speak(msg("hotspot", lang), lang)
        return True

    # ----- VOLUME (30%, 50%, 75%, 100%, any 0-100%, plus up/down) -----
    if any(w in q_cmd for w in VOLUME_WORDS):
        vol_text = q_cmd
        for word_val, num_val in (
            ("డెబ్బై ఐదు", "75"), ("డెబ్భై ఐదు", "75"), ("ముప్పై", "30"), ("యాభై", "50"),
            ("వంద", "100"), ("నూరు", "100"), ("నలభై", "40"), ("అరవై", "60"),
            ("ఎనభై", "80"), ("తొంభై", "90"), ("ఇరవై", "20"), ("పది", "10"),
            ("पचहत्तर", "75"), ("तीस", "30"), ("पचास", "50"), ("सौ", "100"),
            ("बीस", "20"), ("पच्चीस", "25"), ("चालीस", "40"), ("साठ", "60"),
            ("सत्तर", "70"), ("अस्सी", "80"), ("नब्बे", "90"),
        ):
            if word_val in vol_text:
                vol_text = vol_text.replace(word_val, num_val)

        match = re.search(r'(\d{1,3})\s*(?:percent|%|శాతం|प्रतिशत)', vol_text) or re.search(r'(?<!\d)(\d{1,3})(?!\d)', vol_text)
        if match:
            p = max(0, min(100, int(match.group(1))))
            if set_volume(p):
                speak(msg("volume_set", lang, value=p), lang)
            else:
                speak(_localize_tool_result("I could not adjust system volume right now, sir.", lang), lang)
            return True

    if any(p in q_cmd for p in ("increase volume", "volume up", "వాల్యూమ్ పెంచు", "आवाज बढ़ाओ", "वॉल्यूम बढ़ाओ")):
        if volume_up():
            speak(msg("volume_up", lang), lang)
        else:
            speak(_localize_tool_result("I could not adjust system volume right now, sir.", lang), lang)
        return True

    if any(p in q_cmd for p in ("decrease volume", "volume down", "వాల్యూమ్ తగ్గించు", "आवाज़ कम करो", "वॉल्यूम कम करो", "आवाज कम करो")):
        if volume_down():
            speak(msg("volume_down", lang), lang)
        else:
            speak(_localize_tool_result("I could not adjust system volume right now, sir.", lang), lang)
        return True

    return False
