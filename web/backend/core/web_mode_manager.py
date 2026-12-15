import re
import datetime
from core.groq_engine import (
    get_groq_response,
    generate_code_via_groq,
    translate_tool_text,
)
from controllers.weather_controller import get_weather
from controllers.news_controller import get_news
from controllers.currency_controller import convert_currency
from controllers.map_controller import locate_place
from controllers.code_controller import generate_code_pdf
from controllers.browser_controller import resolve_website, build_search_url, parse_close_target


def _localize(lang: str, en: str, te: str, hi: str) -> str:
    return {"en": en, "te": te, "hi": hi}.get(lang, en)


FAST_RESPONSES = {
    "hi": (
        "Hello! How can I assist you today, sir?",
        "హలో సార్! ఈ రోజు నేను మీకు ఎలా సహాయపడగలను?",
        "नमस्ते सर! आज मैं आपकी क्या सहायता कर सकता हूँ?",
    ),
    "hello": (
        "Hello! How can I assist you today, sir?",
        "హలో సార్! ఈ రోజు నేను మీకు ఎలా సహాయపడగలను?",
        "नमस्ते सर! आज मैं आपकी क्या सहायता कर सकता हूँ?",
    ),
    "how are you": (
        "I am operating at peak efficiency, sir! Ready to assist you. What can I do for you?",
        "నేను చాలా బాగున్నాను సార్! మీకు సహాయం చేయడానికి సిద్ధంగా ఉన్నాను.",
        "मैं बिल्कुल ठीक हूँ सर और आपकी मदद के लिए तैयार हूँ। बताइए क्या करना है?",
    ),
    "what can you do": (
        "I can speak in English, Telugu, and Hindi, explain my architecture or Chaitanya's profile, open websites directly, check live weather, news, currency, and maps, or generate downloadable Code PDFs, sir.",
        "నేను ఇంగ్లీష్, తెలుగు, హిందీలో మాట్లాడగలను, వెబ్‌సైట్‌లను ఓపెన్ చేయగలను, వాతావరణం, వార్తలు, కరెన్సీ, మ్యాప్స్ చూపగలను మరియు కోడ్ PDF తయారు చేయగలను సార్.",
        "मैं इंग्लिश, तेलुगु और हिंदी में बात कर सकता हूँ, वेबसाइट खोल सकता हूँ, मौसम, समाचार, करेंसी, मैप्स बता सकता हूँ और कोड PDF बना सकता हूँ सर।",
    ),
    "thank you": (
        "You're very welcome, sir!",
        "మీకు ధన్యవాదాలు సార్!",
        "आपका स्वागत है सर!",
    ),
    "thanks": (
        "You're very welcome, sir!",
        "మీకు ధన్యవాదాలు సార్!",
        "आपका स्वागत है सर!",
    ),
    "bye": (
        "Goodbye, sir! Have a wonderful day ahead!",
        "వీడ్కోలు సార్! మీ రోజు శుభప్రదంగా ఉండాలని కోరుకుంటున్నాను!",
        "अलविदा सर! आपका दिन शुभ हो!",
    ),
    "goodbye": (
        "Goodbye, sir! Have a wonderful day ahead!",
        "వీడ్కోలు సార్! మీ రోజు శుభప్రదంగా ఉండాలని కోరుకుంటున్నాను!",
        "अलविदा सर! आपका दिन शुभ हो!",
    ),
}

CREATOR_KEYWORDS = [
    "who created you", "who invented you", "who made you", "who discovered you",
    "who built you", "who is your creator", "who developed you",
    "నిన్ను ఎవరు సృష్టించారు", "నిన్ను ఎవరు తయారు చేశారు",
    "तुम्हें किसने बनाया", "तुम्हारा निर्माता कौन है",
]

IDENTITY_KEYWORDS = [
    "who are you", "what is your name", "what's your name", "introduce yourself",
    "నువ్వు ఎవరు", "నీ పేరు ఏమిటి",
    "तुम कौन हो", "तुम्हारा नाम क्या है",
]

# Only match explicit OS/hardware ACTION commands — NEVER hijack conceptual questions like "how does bluetooth work" or "write code for calculator"!
DESKTOP_ACTION_PATTERNS = [
    r'\b(turn on|turn off|switch on|switch off|enable|disable)\s+(wifi|wi-fi|bluetooth|hotspot)\b',
    r'\b(wifi on|wifi off|wi-fi on|wi-fi off)\b',
    r'^(bluetooth|hotspot)\s*(on|off|settings)?$',
    r'\b(set|increase|decrease|raise|lower|mute|unmute)\s+(the\s+)?volume\b',
    r'\bvolume\s+(up|down|\d+)\b',
    r'\b(take|capture)\s+(a\s+)?screenshot\b|^screenshot$',
    r'\b(open|launch|start|close|kill)\s+(the\s+)?(notepad|calculator|camera|task manager|file explorer|file manager|chrome|app|settings)\b',
    r'\b(set|create)\s+(an?\s+)?alarm\b|\bwake me up\b',
    r'\b(whatsapp call|whatsapp video|video call .* on whatsapp|call .* on whatsapp|send whatsapp|send a whatsapp)\b',
    r'\b(what is on my screen|describe my screen)\b',
    r'(వైఫై|వాల్యూమ్|బ్లూటూత్|वाईफाई|वॉल्यूम|ब्लूटूथ)',
]

OPEN_PREFIXES = (
    "open ", "launch ", "visit ", "go to ", "browse ",
    "ఓపెన్ ", "తెరువు ", "खोलो ",
)

NON_SITE_OPEN_PHRASES = (
    "open source", "open-source", "open ended", "open-ended", "open mind", "open ai ", "open book",
)

CLOSE_PREFIXES = (
    "close ", "క్లోజ్ ", "మూసేయి ", "बंद करो ", "बंद ",
)

QUESTION_STARTERS = (
    "what ", "what's ", "why ", "how ", "who ", "where ", "when ", "which ",
    "explain ", "define ", "describe ", "difference between ", "tell me about ",
    "is ", "are ", "can you explain ", "could you explain ",
)


def _is_desktop_action(q_lower: str) -> bool:
    if q_lower.startswith(QUESTION_STARTERS):
        # Allow screen-vision question ("what is on my screen"), block conceptual questions ("what is a calculator")
        if "on my screen" not in q_lower:
            return False
    return any(re.search(pat, q_lower) for pat in DESKTOP_ACTION_PATTERNS)

SEARCH_PREFIXES = (
    "search for ", "google ", "search ",
)

CODE_LANG_MAP = {
    "javascript": "javascript",
    "js": "javascript",
    "typescript": "javascript",
    "python": "python",
    "java": "java",
    "c++": "cpp",
    "cpp": "cpp",
    "html": "html",
    "php": "php",
}


def _detect_code_language(text: str) -> str:
    q = text.lower()
    for token, canonical in CODE_LANG_MAP.items():
        if re.search(rf'(?:^|\W){re.escape(token)}(?:$|\W)', q):
            return canonical
    if re.search(r'(?:^|\W)c(?:$|\W)', q) and "c++" not in q:
        return "c"
    return "python"


def _run_code_pipeline(task_desc: str, target_lang: str, user_lang: str) -> dict:
    raw_code = generate_code_via_groq(task_desc, language=target_lang)
    if not raw_code:
        return {
            "text": _localize(
                user_lang,
                "I could not generate that code right now due to heavy server load. Please try again in a moment, sir.",
                "సర్వర్ లోడ్ ఎక్కువగా ఉన్నందున ప్రస్తుతం కోడ్ రూపొందించలేకపోయాను సార్. దయచేసి కొద్దిసేపటి తర్వాత మళ్ళీ ప్రయత్నించండి.",
                "सर्वर लोड अधिक होने के कारण मैं अभी कोड नहीं बना सका सर। कृपया कुछ क्षण बाद पुनः प्रयास करें।",
            )
        }

    pdf_res = generate_code_pdf(raw_code, language=target_lang, task=task_desc)
    if not pdf_res.get("success"):
        return {"text": pdf_res.get("message", "Sorry, I could not prepare the code PDF, sir.")}

    spoken = _localize(
        user_lang,
        f"I have generated the {target_lang} code for you. You can preview it or download the PDF directly in your browser, sir.",
        f"నేను మీ కోసం {target_lang} కోడ్ సిద్ధం చేశాను సార్. మీరు దానిని చూడవచ్చు లేదా PDF డౌన్‌లోడ్ చేసుకోవచ్చు.",
        f"मैंने आपके लिए {target_lang} कोड तैयार कर दिया है सर। आप इसे देख सकते हैं या PDF डाउनलोड कर सकते हैं।",
    )
    return {
        "text": spoken,
        "pdf": {
            "filename": pdf_res["filename"],
            "base64": pdf_res["base64"],
        },
        "code": {
            "language": target_lang,
            "task": task_desc,
            "content": pdf_res.get("code", ""),
        },
    }


def _extract_error_reply(err_reason: str, lang: str) -> str:
    if err_reason == "rate_limit":
        return _localize(
            lang,
            "My AI models are briefly cooling down from high request volume. Please wait a few seconds and try again, sir.",
            "అభ్యర్థనలు ఎక్కువగా ఉన్నందున నా AI మోడల్‌లు కొద్దిసేపు కూల్‌డౌన్ అవుతున్నాయి సార్. దయచేసి కొన్ని సెకన్ల తర్వాత మళ్ళీ ప్రయత్నించండి.",
            "अधिक अनुरोधों के कारण मेरे AI मॉडल थोड़े समय के लिए कूलडाउन हो रहे हैं सर। कृपया कुछ सेकंड बाद फिर से पूछें।",
        )
    if err_reason == "missing_key":
        return "Groq API Key is not configured on this server, sir."
    return _localize(
        lang,
        "I am having trouble reaching my cloud AI engine right now. Please try again shortly, sir.",
        "ప్రస్తుతం నా క్లౌడ్ AI ఇంజిన్‌కు కనెక్ట్ అవ్వడంలో సమస్య ఉంది సార్. దయచేసి కొద్దిసేపట్లో మళ్ళీ ప్రయత్నించండి.",
        "अभी मेरे क्लाउड AI इंजन से जुड़ने में समस्या आ रही है सर। कृपया थोड़ी देर बाद फिर प्रयास करें।",
    )


def _handle_close_website(raw_query: str, open_tabs: list[dict] | None, lang: str) -> dict:
    """
    Matches a close request ONLY against tabs that Friday actually opened in this browser session.
    Never attempts to close Friday's own window or unmanaged tabs.
    """
    mode, label, target_url = parse_close_target(raw_query)
    tracked = open_tabs or []

    if not tracked:
        return {
            "text": _localize(
                lang,
                "There are no tabs opened by me in this session right now. For browser security, I can only close tabs that I opened, sir.",
                "ఈ సెషన్‌లో నేను ఓపెన్ చేసిన ట్యాబ్‌లు ఏవీ లేవు సార్. బ్రౌజర్ సెక్యూరిటీ కారణంగా నేను ఓపెన్ చేసిన ట్యాబ్‌లను మాత్రమే క్లోజ్ చేయగలను.",
                "इस सत्र में मेरे द्वारा खोला गया कोई टैब अभी खुला नहीं है सर। ब्राउज़र सुरक्षा के कारण मैं केवल वही टैब बंद कर सकता हूँ जो मैंने खोले हैं।",
            )
        }

    if mode == "all":
        return {
            "text": _localize(
                lang,
                "Closing all tabs that I opened in this session, sir.",
                "ఈ సెషన్‌లో నేను ఓపెన్ చేసిన ట్యాబ్‌లన్నింటినీ క్లోజ్ చేస్తున్నాను సార్.",
                "इस सत्र में मैंने जो भी टैब खोले हैं, उन सभी को बंद कर रहा हूँ सर।",
            ),
            "action": {"type": "close_url", "mode": "all", "label": "All opened tabs"},
        }

    if mode == "last":
        last_tab = tracked[-1]
        last_label = last_tab.get("label") or "the last opened tab"
        return {
            "text": _localize(
                lang,
                f"Closing {last_label}, sir.",
                f"{last_label} ను క్లోజ్ చేస్తున్నాను సార్.",
                f"{last_label} को बंद कर रहा हूँ सर।",
            ),
            "action": {"type": "close_url", "mode": "last", "label": last_label, "url": last_tab.get("url")},
        }

    # mode == "match"
    target_norm = (label or "").lower()
    url_norm = (target_url or "").lower().rstrip("/")
    matched = None
    for tab in reversed(tracked):
        t_label = str(tab.get("label", "")).lower()
        t_url = str(tab.get("url", "")).lower().rstrip("/")
        if (url_norm and t_url == url_norm) or (target_norm and (target_norm in t_label or t_label in target_norm)):
            matched = tab
            break

    if matched:
        m_label = matched.get("label") or label
        return {
            "text": _localize(
                lang,
                f"Closing {m_label}, sir.",
                f"{m_label} ను క్లోజ్ చేస్తున్నాను సార్.",
                f"{m_label} को बंद कर रहा हूँ सर।",
            ),
            "action": {"type": "close_url", "mode": "match", "label": m_label, "url": matched.get("url")},
        }

    return {
        "text": _localize(
            lang,
            f"I don't see an open {label} tab from this session. Browser security only lets me close tabs that I opened, sir.",
            f"ఈ సెషన్‌లో నేను ఓపెన్ చేసిన {label} ట్యాబ్ కనిపించలేదు సార్. నేను ఓపెన్ చేసిన ట్యాబ్‌లను మాత్రమే క్లోజ్ చేయగలను.",
            f"इस सत्र में मेरे द्वारा खोला गया {label} टैब मुझे नहीं मिला सर। मैं केवल वे टैब बंद कर सकता हूँ जो मैंने खोले हैं।",
        )
    }


def handle_web_query(query: str, chat_history: list, lang: str = "en", open_tabs: list[dict] | None = None) -> dict:
    """
    Processes incoming web queries and returns structured payload:
    {
      "text": "spoken response text",
      "pdf": {"filename": "...", "base64": "..."} (optional),
      "code": {"language": "...", "task": "...", "content": "..."} (optional),
      "action": {"type": "open_url", "label": "...", "url": "...", "auto_open": bool} (optional),
      "skip_history": bool (optional)
    }
    """
    q_lower = query.lower().strip()
    now = datetime.datetime.now()

    # 1. Zero-Token Fast Responses
    if q_lower.rstrip(".!?") in FAST_RESPONSES:
        en, te, hi = FAST_RESPONSES[q_lower.rstrip(".!?")]
        return {"text": _localize(lang, en, te, hi)}

    # 2. Identity / Creator
    if any(k in q_lower for k in CREATOR_KEYWORDS):
        return {
            "text": _localize(
                lang,
                "I was created by Siripurapu Vighna Chaitanya, a final-year B.Tech AI and Machine Learning student and Full Stack Python Developer, sir. You can ask me about his portfolio, skills, or projects anytime.",
                "నన్ను సిరిపురపు విఘ్న చైతన్య సృష్టించారు సార్. ఆయన AI & ML బీటెక్ ఫైనల్ ఇయర్ విద్యార్థి మరియు ఫుల్ స్టాక్ పైథాన్ డెవలపర్.",
                "मुझे सिरिपुरपु विघ्न चैतन्य ने बनाया है सर, जो B.Tech AI और ML के छात्र और फुल स्टैक पायथन डेवलपर हैं।",
            )
        }

    if (any(k in q_lower for k in IDENTITY_KEYWORDS) or q_lower.rstrip(".!?") == "what are you") and "how are you" not in q_lower:
        return {
            "text": _localize(
                lang,
                "I am Friday version 2.9, an interactive trilingual 3D AI voice assistant built by Chaitanya, sir. I run on Groq Cloud intelligence, neural speech synthesis, and real-time Three.js blendshape animation.",
                "నేను ఫ్రైడే 2.9, చైతన్య రూపొందించిన 3D AI వాయిస్ అసిస్టెంట్‌ని సార్. నేను ఇంగ్లీష్, తెలుగు మరియు హిందీలో రియల్-టైమ్ వాయిస్ మరియు టూల్స్‌తో సహాయం చేయగలను.",
                "मैं फ्राइडे 2.9 हूँ, जिसे चैतन्य ने बनाया है सर। मैं इंग्लिश, तेलुगु और हिंदी में रियल-टाइम 3D वॉइस और वेब टूल्स के साथ आपकी मदद कर सकता हूँ।",
            )
        }

    # 3. Time / Date / Day (Zero-Token)
    if (
        re.search(r'\b(what time|what\'?s the time|what is the time|current time|tell me the time|time now)\b', q_lower)
        or any(w in q_lower for w in ["సమయం", "समय", "టైమ్"])
        or q_lower.rstrip(".!?") == "time"
    ) and "complexity" not in q_lower:
        time_str = now.strftime("%I:%M %p")
        return {
            "text": _localize(
                lang,
                f"The current time is {time_str}, sir.",
                f"ఇప్పుడు సమయం {time_str} అయింది సార్.",
                f"अभी समय {time_str} हो रहा है सर।",
            )
        }

    if any(w in q_lower for w in ["today's date", "todays date", "what is the date", "current date", "తేదీ", "तारीख"]) or q_lower == "date":
        date_str = now.strftime("%A, %d %B %Y")
        return {
            "text": _localize(
                lang,
                f"Today's date is {date_str}, sir.",
                f"ఈ రోజు తేదీ {date_str}, సార్.",
                f"आज की तारीख {date_str} है सर।",
            )
        }

    # 4. Desktop-Only System Automation Notice (only genuine OS action commands)
    if _is_desktop_action(q_lower):
        return {
            "text": _localize(
                lang,
                "That hardware or local app command is only supported in my Windows Desktop Edition, sir.",
                "ఆ హార్డ్‌వేర్ లేదా లోకల్ యాప్ కమాండ్ నా విండోస్ డెస్క్‌టాప్ ఎడిషన్‌లో మాత్రమే పనిచేస్తుంది సార్.",
                "यह हार्डवेयर या लोकल ऐप कमांड केवल मेरे विंडोज़ डेस्कटॉप संस्करण में काम करता है सर।",
            )
        }

    # 5. Direct Website Opening (Zero-Token Fast Path, matching Desktop experience)
    if q_lower.startswith(OPEN_PREFIXES) and not any(q_lower.startswith(p) for p in NON_SITE_OPEN_PHRASES):
        label, url = resolve_website(query)
        spoken = _localize(
            lang,
            f"Opening {label} in a new tab, sir.",
            f"{label} ను కొత్త ట్యాబ్‌లో ఓపెన్ చేస్తున్నాను సార్.",
            f"{label} को नए टैब में खोल रहा हूँ सर।",
        )
        return {
            "text": spoken,
            "action": {
                "type": "open_url",
                "label": f"Open {label}",
                "url": url,
                "auto_open": True,
            },
        }

    # 5b. Safe Website / Tab Closing (Zero-Token Fast Path, tracked tabs only)
    if q_lower.startswith(CLOSE_PREFIXES):
        return _handle_close_website(query, open_tabs, lang)

    # 6. Explicit Google Search Fast Path
    for sp in SEARCH_PREFIXES:
        if q_lower.startswith(sp):
            search_term = query[len(sp):].strip()
            if search_term:
                label, url = build_search_url(search_term)
                spoken = _localize(
                    lang,
                    f"Searching Google for {search_term}, sir.",
                    f"{search_term} కోసం గూగుల్‌లో శోధిస్తున్నాను సార్.",
                    f"{search_term} के लिए गूगल पर खोज रहा हूँ सर।",
                )
                return {
                    "text": spoken,
                    "action": {
                        "type": "open_url",
                        "label": label,
                        "url": url,
                        "auto_open": True,
                    },
                }

    # 6b. Explicit Map Lookup Fast Path
    map_match = re.match(r'^(?:find|locate|show|navigate to)\s+(.+?)\s+(?:on\s+(?:the\s+)?maps?|on\s+google\s+maps?)$', q_lower)
    if map_match:
        loc = map_match.group(1).strip()
        map_res = locate_place(loc)
        map_res["text"] = translate_tool_text(map_res["text"], lang)
        return map_res

    # 6c. Explicit Weather Fast Path (guarantees live WeatherAPI data and saves LLM tokens)
    weather_match = re.match(r'^(?:what(?:\'s| is) the )?weather\s+(?:in|at|for|of)\s+([a-zA-Z\s,.-]+?)[?.!]*$', q_lower)
    if weather_match:
        city = weather_match.group(1).strip()
        if city:
            return {"text": translate_tool_text(get_weather(city), lang)}

    # 7. Direct Code Generation Request (only imperative generation requests, never conceptual questions)
    code_match = re.search(r'\b(write|generate|create|give me|make|build)\b.*\b(code|program|script|function)\b', q_lower)
    is_code_question = q_lower.startswith(QUESTION_STARTERS)
    if code_match and not is_code_question:
        target_lang = _detect_code_language(q_lower)
        return _run_code_pipeline(query, target_lang, lang)

    # 8. Groq Cloud Reasoning & Tool Interception
    llm_output, err_reason = get_groq_response(query, chat_history, lang=lang)
    if not llm_output:
        return {"text": _extract_error_reply(err_reason or "api_error", lang), "skip_history": True}

    clean_line = llm_output.split("\n")[0].strip()

    if "[OPEN_WEBSITE]" in clean_line:
        site_arg = clean_line.split("[OPEN_WEBSITE]", 1)[1].strip()
        label, url = resolve_website(site_arg)
        spoken = _localize(
            lang,
            f"Opening {label} in a new tab, sir.",
            f"{label} ను కొత్త ట్యాబ్‌లో ఓపెన్ చేస్తున్నాను సార్.",
            f"{label} को नए टैब में खोल रहा हूँ सर।",
        )
        return {
            "text": spoken,
            "action": {"type": "open_url", "label": f"Open {label}", "url": url, "auto_open": True},
        }

    if "[CLOSE_WEBSITE]" in clean_line:
        site_arg = clean_line.split("[CLOSE_WEBSITE]", 1)[1].strip()
        return _handle_close_website(f"close {site_arg}", open_tabs, lang)

    if "[SEARCH]" in clean_line:
        q = clean_line.split("[SEARCH]", 1)[1].strip() or query
        label, url = build_search_url(q)
        spoken = _localize(
            lang,
            f"Opening Google search results for {q}, sir.",
            f"{q} కోసం గూగుల్ సెర్చ్ ఫలితాలను ఓపెన్ చేస్తున్నాను సార్.",
            f"{q} के लिए गूगल सर्च खोल रहा हूँ सर।",
        )
        return {
            "text": spoken,
            "action": {"type": "open_url", "label": label, "url": url, "auto_open": True},
        }

    if "[WEATHER]" in clean_line:
        city = clean_line.split("[WEATHER]", 1)[1].strip()
        res_text = get_weather(city)
        return {"text": translate_tool_text(res_text, lang)}

    if "[NEWS]" in clean_line:
        category = clean_line.split("[NEWS]", 1)[1].strip() or "general"
        res_text = get_news(category)
        return {"text": translate_tool_text(res_text, lang)}

    if "[MAPS]" in clean_line:
        location = clean_line.split("[MAPS]", 1)[1].strip()
        map_res = locate_place(location)
        map_res["text"] = translate_tool_text(map_res["text"], lang)
        return map_res

    if "[CURRENCY]" in clean_line:
        cur_q = clean_line.split("[CURRENCY]", 1)[1].strip()
        res_text = convert_currency(cur_q)
        return {"text": translate_tool_text(res_text, lang)}

    if "[CODE]" in clean_line:
        code_arg = clean_line.split("[CODE]", 1)[1].strip()
        if "|" in code_arg:
            lang_part, task_part = code_arg.split("|", 1)
            target_lang = _detect_code_language(lang_part)
            task_desc = task_part.strip() or query
        else:
            target_lang = _detect_code_language(query + " " + code_arg)
            task_desc = code_arg or query
        return _run_code_pipeline(task_desc, target_lang, lang)

    # Pure conversational reply from Groq (already generated natively in `lang`)
    return {"text": llm_output}
