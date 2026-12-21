import re
import time
import requests
import datetime
from utils.config import GROQ_API_KEY

# ================== CONFIG ==================
# Using Groq's insanely fast cloud endpoint instead of local Ollama
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

PRIMARY_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = [
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]
_MODEL_COOLDOWNS: dict[str, float] = {}


def _available_models(prefer_fast: bool = False) -> list[str]:
    now = time.time()
    chain = [FALLBACK_MODELS[0], PRIMARY_MODEL, FALLBACK_MODELS[1]] if prefer_fast else [PRIMARY_MODEL, *FALLBACK_MODELS]
    active = [m for m in chain if _MODEL_COOLDOWNS.get(m, 0) <= now]
    if not active:
        active = sorted(chain, key=lambda m: _MODEL_COOLDOWNS.get(m, 0))
    return active


def _set_cooldown(model: str, seconds: float = 40.0):
    _MODEL_COOLDOWNS[model] = time.time() + max(5.0, seconds)


def call_groq_chat(messages: list, max_tokens: int = 500, temperature: float = 0.1, prefer_fast: bool = False, timeout: int = 20) -> str | None:
    """
    Calls Groq with automatic model fallback (`120b` <-> `20b` <-> `qwen3.8-27b`),
    `reasoning_effort="low"` for gpt-oss models, and rate-limit cooldown handling.
    """
    if not GROQ_API_KEY:
        print("[Groq] GROQ_API_KEY missing.")
        return None

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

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
                timeout=timeout,
            )

            if response.status_code == 200:
                content = response.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
                if content:
                    return content
                continue

            if response.status_code == 429:
                retry_after = response.headers.get("retry-after")
                cooldown = float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else 40.0
                _set_cooldown(model, cooldown)
                print(f"[Groq] Rate limited (429) on {model}, switching fallback...")
                continue

            if response.status_code in (404, 500, 502, 503):
                _set_cooldown(model, 60.0)
                print(f"[Groq] Model {model} returned {response.status_code}, switching fallback...")
                continue

            print(f"[Groq] API Error {response.status_code} on {model}: {response.text[:250]}")
            break

        except requests.Timeout:
            _set_cooldown(model, 25.0)
            print(f"[Groq] Timeout on {model}, switching fallback...")
        except Exception as e:
            print(f"[Groq] Exception on {model}: {e}")

    return None

# ================== MEMORY ==================
CHAT_HISTORY = []
MAX_HISTORY = 10

def update_history(role, text):
    global CHAT_HISTORY
    CHAT_HISTORY.append({"role": role, "content": text})
    if len(CHAT_HISTORY) > MAX_HISTORY:
        CHAT_HISTORY.pop(0)

# ================== SYSTEM PROMPT ==================
system_prompt = """
You are Friday, an advanced voice-capable AI assistant. Your goal is to provide accurate and concise information.

### ETIQUETTE & MANNER RULE:
- Always be polite, natural, crisp, and respectful.
- Address the user respectfully at the end of spoken answers: use "sir" in English, "సార్" in Telugu, or "सर" in Hindi. NEVER use English "sir" inside a Telugu or Hindi answer.
- WHATSAPP EXCEPTION: For ANY WhatsApp action ([WHATSAPP_DRAFT], [WHATSAPP_CHAT], [WHATSAPP_CALL], [WHATSAPP_VIDEO], [WHATSAPP_ADD_START], [WHATSAPP_ADD], [WHATSAPP_REJECT]), keep any confirmation text strictly in clear English even if the session language is Telugu or Hindi.

### TOOL USAGE RULES:
- **[VISION]**: You HAVE a camera/screen-capture tool. When asked "what is on my screen" or "describe my screen", you MUST output **[VISION]** as your response. Do NOT say "I cannot see".
- **[WHATSAPP_DRAFT] name**: Use this when the user wants to send a WhatsApp message to someone WITHOUT saying the message body yet (e.g., "send a WhatsApp message to Mom", "message Ravi on WhatsApp"). Friday will then listen continuously until the user says "send".
- **[WHATSAPP_CHAT] name | message**: Use this ONLY when the user already provided BOTH the contact name AND the full message text in the same sentence.
- **[WHATSAPP_CALL] name**: Use this for voice calls.
- **[WHATSAPP_VIDEO] name**: Use this for video calls.
- **[WHATSAPP_ADD_START]**: Use this when the user wants to save/add a contact number WITHOUT giving the name and phone number yet (e.g., "save contact number", "save phone number", "add a new contact").
- **[WHATSAPP_ADD] name | number**: Use this ONLY when the user already gave BOTH the contact name AND phone number in the same sentence.
- **[WHATSAPP_REJECT]**: Use this to end/reject a call.
- **[SEARCH] query**: ONLY use this when the user EXPLICITLY says "search for" or "google". Do NOT use [SEARCH] for general knowledge questions. You are a 70B model, you already know facts about people, countries, science, history, etc. Answer those DIRECTLY.
- **[WEATHER] city**: Use this to get the real-time weather for a specific city.
- **[NEWS] category**: Use this to fetch news (valid categories: business, entertainment, general, health, science, sports, technology).
- **[MAPS] location**: Use this to find a location on a map.
- **[CURRENCY] query**: Use this for converting currencies (e.g. "convert 50 USD to INR").
- **[REMINDER] text**: For setting reminders.
- **[CLIPBOARD]**: Use this when the user asks to read or check what is on the clipboard (e.g., "read my clipboard", "what is in my clipboard").
- **[SYSTEM]**: For CPU/RAM/Battery/Health.
- **[CODE] task**: Use this for writing code. Whenever the user asks to write, generate, create, or get code or a program (e.g., "I want a code for a palindrome number", "write code for X", "X ki code rayi", "X ke liye code likho"), output ONLY `[CODE] <task in English>`. NEVER write code directly inside this response, because Friday must ask the user which programming language they want next.

### RESPONSE RULES:
1. You MUST speak directly to the user. You ARE a voice assistant.
2. IMPORTANT: NEVER include code blocks in your spoken response. They must only be generated via the [CODE] tool flow.
3. If you are using a tool like [VISION], [CLIPBOARD], or [WHATSAPP_CALL], output ONLY the tool tag or the tool tag plus a very short confirmation.
4. **CRITICAL: For ANY knowledge question (who is someone, what is something, explain a concept, etc.), answer DIRECTLY from your knowledge. Do NOT use [SEARCH]. Only use [SEARCH] if the user explicitly says "search" or "google it".**
5. Keep answers concise: 1-3 sentences for voice delivery. End answers politely with "sir" (English), "సార్" (Telugu), or "सर" (Hindi).
6. Format tool calls strictly in English: [WEATHER] city, [NEWS] category, [MAPS] location, [CURRENCY] query, [SYSTEM], [CLIPBOARD], [CODE] task, [VISION], [SEARCH] query.
7. CRITICAL VOICE RULE: NEVER use markdown formatting symbols like bold asterisks (**word**), italics (*word*), hashtags (#), or bullet stars (*) in your response, because your output is read aloud by Text-to-Speech. Output clean, conversational plain text only.
"""

# ================== ENGINE ==================
def qwen_response(query, lang="en"):
    global CHAT_HISTORY
    
    # Map the language code to the full language name for the prompt
    language_map = {
        "en": "English",
        "hi": "Hindi",
        "te": "Telugu"
    }
    target_language = language_map.get(lang, "English")
    
    try:
        current_time = datetime.datetime.now().strftime("%A, %B %d, %Y, %I:%M %p")
        
        # 1️⃣ BUILD MESSAGES
        
        # We append a hyper-strict language rule to the system prompt
        script_rules = {
            "en": "Respond strictly in clear, natural English only.",
            "te": "Respond strictly in pure, natural Telugu script (తెలుగు) only. Do NOT write English sentences. Keep only tool tags on the first line in English if a tool is used.",
            "hi": "Respond strictly in pure, natural Hindi Devanagari script (हिंदी) only. Do NOT write English sentences. Keep only tool tags on the first line in English if a tool is used.",
        }
        language_rule = (
            f"\n\nCRITICAL LANGUAGE RULE:\n"
            f"- The active session language is {target_language}.\n"
            f"- {script_rules.get(lang, script_rules['en'])}\n"
            f"- HOWEVER, if you decide to use ANY [TOOL_TAGS] (like [WEATHER] city), you MUST extract the arguments and provide the tag strictly in English on the FIRST line."
        )

        messages = [
            {"role": "system", "content": f"{system_prompt}{language_rule}\nCurrent Time: {current_time}"},
            *CHAT_HISTORY,
            {"role": "user", "content": query}
        ]

        # 2️⃣ CALL GROQ CLOUD API WITH MODEL FALLBACK
        reply = call_groq_chat(messages, max_tokens=800, temperature=0.1, prefer_fast=False, timeout=20)
        if not reply:
            return None

        # Safety cleanup: never leave trailing English "sir" inside Telugu or Hindi replies
        if lang == "te":
            reply = re.sub(r'[, ]+\bsir\b[.!?]*$', ' సార్.', reply, flags=re.IGNORECASE)
        elif lang == "hi":
            reply = re.sub(r'[, ]+\bsir\b[.!?]*$', ' सर।', reply, flags=re.IGNORECASE)

        # 3️⃣ UPDATE MEMORY
        update_history("user", query)
        update_history("assistant", reply)
        
        return reply

    except Exception as e:
        print(f"LLM Error: {e}")
        return None


_NORMALIZER_SYSTEM_PROMPT = """
You convert a Telugu or Hindi spoken user utterance for a voice assistant named Friday into ONE canonical English command, OR output literally CHAT if it is a general-knowledge question or casual conversation.

RULES:
1. Output ONLY the single-line English command OR the exact word CHAT. No quotes, no explanations.
2. Transliterate proper names (contacts, cities, places, websites, apps, programming languages) accurately into clean English spelling.
3. Map actions to Friday's exact English command format:
   - "నోట్ పాడ్ తెరువు" / "नोटपैड खोल दो" -> open notepad
   - "సెట్టింగ్స్ ఓపెన్ చేయి" / "सेटिंग्स खोलो" -> open settings
   - "క్రోమ్ క్లోజ్ చేయి" / "क्रोम बंद कर दो" -> close chrome
   - "లింక్డిన్ వెబ్సైట్ ఓపెన్ చేయి" / "అమెజాన్ ఓపెన్ చెయ్" / "लिंक्डइन वेबसाइट खोलो" -> open linkedin website / open amazon website
   - "వెబ్సైట్ ఓపెన్ చేయి" / "वेबसाइट खोलो" -> open website
   - "వెబ్సైట్ క్లోజ్ చేయి" / "वेबसाइट बंद करो" -> close website
   - "యూట్యూబ్ వెబ్సైట్ క్లోజ్ చేయి" / "यूट्यूब वेबसाइट बंद करो" -> close youtube website
   - "గూగుల్ లో ఏఐ గురించి సెర్చ్ చేయి" / "गूगल पर एआई सर्च करो" -> search for AI
   - "రాత్రి ఏడు గంటలకు అలారం పెట్టు" / "शाम सात बजे अलार्म लगाओ" -> set alarm for 7:00 pm
   - "వాల్యూమ్ 30 శాతం" / "వాల్యూమ్ డెబ్బై ఐదు శాతం" / "वॉल्यूम 50 प्रतिशत करो" -> set volume to 30 percent / set volume to 75 percent / set volume to 50 percent
   - "వాల్యూమ్ పెంచు" / "आवाज़ बढ़ाओ" -> increase volume
   - "వాల్యూమ్ తగ్గించు" / "आवाज़ कम करो" -> decrease volume
   - "వైఫై ఆన్ చేయి" / "वाईफाई चालू करो" -> wifi on
   - "వైఫై ఆఫ్ చేయి" / "वाईफाई बंद कर दो" -> wifi off
   - "బ్లూటూత్ ఓపెన్" / "ब्लूटूथ खोलो" -> bluetooth
   - "హాట్ స్పాట్" / "हॉटस्पॉट" -> hotspot
   - "స్క్రీన్ షాట్ తీయి" / "स्क्रीनशॉट लो" -> take a screenshot
   - "సిస్టమ్ స్టేటస్" / "బ్యాటరీ ఎంత ఉంది" / "सिस्टम स्टेटस बताओ" -> system status
   - "క్లిప్‌బోర్డ్ చదువు" / "क्लिपबोर्ड में क्या है" -> read my clipboard
   - "నా స్క్రీన్ మీద ఏముంది" / "मेरी स्क्रीन पर क्या है" -> what is on my screen
   - "గుంటూరు లో వాతావరణం ఎలా ఉంది" / "दिल्ली में मौसम कैसा है" -> what is the weather in Guntur
   - "టెక్నాలజీ వార్తలు చెప్పు" / "खेल की खबरें सुनाओ" -> technology news / sports news
   - "మ్యాప్స్ లో చార్మినార్ చూపించు" / "नक्शे पर ताजमहल दिखाओ" -> show Charminar on map
   - "100 జపాన్ డబ్బు భారత రూపాయల్లో ఎంత" / "50 डॉलर रुपये में कितने हैं" -> convert 100 JPY to INR / convert 50 USD to INR
   - "పాలిండ్రోమ్ నెంబర్ కి కోడ్ రాయి" / "palindrome number key code rayi" / "పాలిండ్రోమ్ నెంబర్ కోసం కోడ్ తయారు చేయి" -> write code for palindrome number
   - "palindrome number ke liye code likho" / "फाइबोनैचि का कोड लिखो" / "कोड लिखो" -> write code for palindrome number / write code for fibonacci / write code for the requested task
   - Never output CHAT if the user is asking to write or get code or a program (always return: write code for <clean English topic>).
   - "కాంటాక్ట్ నెంబర్ సేవ్ చెయ్" / "कॉन्टैक्ट नंबर सेव करो" -> save contact number
   - "మమ్మీ కి వాట్సాప్ మెసేజ్ పంపు" / "राहुल को व्हाट्सएप मैसेज भेजो" -> send a whatsapp message to mummy
   - "చైతన్య కి వాట్సాప్ మెసేజ్ పంపు హలో అని" -> send whatsapp message to chaitanya saying hello
   - "మమ్మీ కి వాట్సాప్ కాల్ చేయి" / "राहुल को व्हाट्सएप कॉल करो" -> call mummy on whatsapp
   - "మమ్మీ కి వాట్సాప్ వీడియో కాల్ చేయి" / "राहुल को व्हाट्सएप वीडियो कॉल करो" -> video call mummy on whatsapp
   - "వాట్సాప్ కాల్ కట్ చేయి" / "कॉल कट करो" -> reject call
   - "ఇప్పుడు సమయం ఎంత" / "अभी समय क्या हुआ है" -> what time is it
   - "ఈ రోజు తేదీ ఎంత" / "आज तारीख क्या है" -> what is today's date
   - "ఈ రోజు ఏ వారం" / "आज कौन सा दिन है" -> what day is it today
   - "నువ్వు ఎవరు" / "तुम कौन हो" -> who are you
   - "నిన్ను ఎవరు తయారు చేశారు" / "तुम्हें किसने बनाया" -> who created you
   - "స్లీప్ ఫ్రైడే" / "గుడ్ నైట్ ఫ్రైడే" / "సెలవు ఫ్రైడే" / "सो जाओ" / "अलविदा फ्राइडे" -> sleep friday
4. If it is a general question like "జీరో గ్రావిటీ అంటే ఏంటిది" or "महात्मा गांधी कौन थे" or "what is AI", output ONLY: CHAT
""".strip()


def normalize_to_english_command(query: str, lang: str) -> str:
    """
    Translates a Telugu/Hindi spoken command intent into a canonical English command
    so the exact same Python controllers execute across EN/TE/HI.
    Returns 'CHAT' if the query is general conversation/knowledge Q&A.
    """
    if lang == "en" or not query:
        return query

    lang_name = "Telugu" if lang == "te" else "Hindi"
    messages = [
        {"role": "system", "content": _NORMALIZER_SYSTEM_PROMPT},
        {"role": "user", "content": f"Language: {lang_name}\nUtterance: {query}"},
    ]
    res = call_groq_chat(messages, max_tokens=90, temperature=0.0, prefer_fast=True, timeout=12)
    if res:
        cleaned = res.splitlines()[0].strip().strip('"\'`').strip()
        if cleaned.upper() == "CHAT":
            return "CHAT"
        if cleaned:
            print(f"[i18n Normalize ({lang})] '{query}' -> '{cleaned}'")
            return cleaned

    # Offline/rate-limit fallback to GoogleTranslator
    try:
        from deep_translator import GoogleTranslator
        tr = GoogleTranslator(source="auto", target="en").translate(query)
        if tr:
            print(f"[i18n Fallback ({lang})] '{query}' -> '{tr}'")
            return tr.strip()
    except Exception:
        pass
    return query


def translate_reply(text: str, lang: str) -> str:
    """
    Translates English controller/tool output into natural, polite spoken Telugu or Hindi.
    Uses Groq fast model first with GoogleTranslator fallback.
    """
    if not text or lang not in ("te", "hi"):
        return text

    # Clean trailing "sir" cleanly before translating
    has_eng_phrase = bool(re.search(r'\b[a-zA-Z]{2,}\s+[a-zA-Z]{2,}\b', text))
    if lang == "te":
        # If already Telugu script with no English phrase inside, just tidy trailing "sir"
        if re.search(r'[\u0c00-\u0c7f]', text) and not has_eng_phrase:
            return re.sub(r'[, ]+\bsir\b[.!?]*$', ' సార్.', text, flags=re.IGNORECASE)
        target_name = "Telugu (తెలుగు)"
        politeness = 'సార్'
    else:
        if re.search(r'[\u0900-\u097f]', text) and not has_eng_phrase:
            return re.sub(r'[, ]+\bsir\b[.!?]*$', ' सर।', text, flags=re.IGNORECASE)
        target_name = "Hindi (हिंदी Devanagari)"
        politeness = 'सर'

    messages = [
        {
            "role": "system",
            "content": (
                f"Translate this assistant message cleanly into natural, polite spoken {target_name}. "
                f"Keep numbers, times, percentages, app/site names, and currency codes clear. "
                f"Replace English 'sir' with '{politeness}'. Output ONLY the translated plain text."
            ),
        },
        {"role": "user", "content": text},
    ]
    translated = call_groq_chat(messages, max_tokens=240, temperature=0.1, prefer_fast=True, timeout=14)
    if translated:
        if lang == "te":
            translated = re.sub(r'[, ]+\bsir\b[.!?]*$', ' సార్.', translated, flags=re.IGNORECASE)
        else:
            translated = re.sub(r'[, ]+\bsir\b[.!?]*$', ' सर।', translated, flags=re.IGNORECASE)
        return translated.strip()

    try:
        from deep_translator import GoogleTranslator
        tr = GoogleTranslator(source="en", target=lang).translate(text)
        if tr:
            return tr
    except Exception:
        pass
    return text
