import re

# constants.py

# ================== MULTILINGUAL COMMAND NORMALIZATION (EN / TE / HI) ==================
# Google Speech-to-Text often outputs alternate spellings in Telugu & Hindi
# (e.g., చెయ్ vs చేయి, క్యాన్సిల్ vs క్యాన్సల్, నంబర్ vs నెంబర్, कैंसल vs कैंसिल, कर दो vs करो).
# Use this ONLY for matching command keywords — never to alter user-dictated message text or names.
_MULTILANG_REPLACEMENTS = (
    # Zero-width characters
    ("\u200c", ""),
    ("\u200d", ""),
    ("\u200b", ""),
    # English hyphens/variants
    ("wi-fi", "wifi"),
    ("wi fi", "wifi"),
    # Telugu spelling variants (verbs, command nouns, apps, loanwords)
    ("క్యాన్సిల్", "క్యాన్సల్"),
    ("కాన్సిల్", "క్యాన్సల్"),
    ("కాన్సల్", "క్యాన్సల్"),
    ("క్లీయర్", "క్లియర్"),
    ("క్లిర్", "క్లియర్"),
    ("అన్డూ", "అండూ"),
    ("అన్డు", "అండూ"),
    ("అండు", "అండూ"),
    ("నమ్బర్", "నెంబర్"),
    ("నంబర్", "నెంబర్"),
    ("మెస్సేజ్", "మెసేజ్"),
    ("మేసేజ్", "మెసేజ్"),
    ("సందేశం", "మెసేజ్"),
    ("కాంటాక్టు", "కాంటాక్ట్"),
    ("కాంటెక్ట్", "కాంటాక్ట్"),
    ("ఫోను", "ఫోన్"),
    ("నేమ్", "పేరు"),
    ("చెయ్యండి", "చేయి"),
    ("చేయండి", "చేయి"),
    ("చెయ్యి", "చేయి"),
    ("చేయ్", "చేయి"),
    ("చెయ్", "చేయి"),
    ("చదవండి", "చదువు"),
    ("చదువ్", "చదువు"),
    ("తెరవండి", "తెరువు"),
    ("మూసివేయండి", "మూసేయి"),
    ("మూసివేయి", "మూసేయి"),
    ("మూసేయ్", "మూసేయి"),
    ("పంపండి", "పంపు"),
    ("పంపించు", "పంపు"),
    ("తీసేయ్", "తొలగించు"),
    ("తీసేయి", "తొలగించు"),
    ("తొలగించండి", "తొలగించు"),
    ("నోట్ పాడ్", "నోట్ప్యాడ్"),
    ("నోట్ ప్యాడ్", "నోట్ప్యాడ్"),
    ("నోట్పాడ్", "నోట్ప్యాడ్"),
    ("వాట్స్ యాప్", "వాట్సాప్"),
    ("వాట్స్అప్", "వాట్సాప్"),
    ("వాట్సప్", "వాట్సాప్"),
    ("వెబ్ సైట్", "వెబ్సైట్"),
    ("కాలిక్యులేటర్", "క్యాలిక్యులేటర్"),
    ("క్యాలిక్యూలేటర్", "క్యాలిక్యులేటర్"),
    ("కాల్క్యులేటర్", "క్యాలిక్యులేటర్"),
    ("వై ఫై", "వైఫై"),
    ("బ్లూ టూత్", "బ్లూటూత్"),
    ("హాట్ స్పాట్", "హాట్స్పాట్"),
    ("హాట్స్పాట్", "హాట్స్పాట్"),
    ("స్క్రీన్షాట్", "స్క్రీన్ షాట్"),
    ("శాతానికి", "శాతం"),
    ("పర్సెంట్", "శాతం"),
    ("రిజెక్టు", "రిజెక్ట్"),
    ("ఆపేయ్", "ఆపు"),
    # Hindi spelling variants (verbs, command nouns, apps, loanwords)
    ("कैन्सिल", "कैंसिल"),
    ("कैन्सल", "कैंसिल"),
    ("कैंसल", "कैंसिल"),
    ("क्लीयर", "क्लियर"),
    ("अन्डू", "अंडू"),
    ("अंडु", "अंडू"),
    ("अनडू", "अंडू"),
    ("नम्बर", "नंबर"),
    ("मैसेज़", "मैसेज"),
    ("मेसेज", "मैसेज"),
    ("संदेश", "मैसेज"),
    ("कॉन्टेक्ट", "कॉन्टैक्ट"),
    ("कांटेक्ट", "कॉन्टैक्ट"),
    ("कांटैक्ट", "कॉन्टैक्ट"),
    ("फ़ोन", "फोन"),
    ("नेम", "नाम"),
    ("नोट पैड", "नोटपैड"),
    ("व्हाट्स ऐप", "व्हाट्सएप"),
    ("वॉट्सऐप", "व्हाट्सएप"),
    ("वॉट्सएप", "व्हाट्सएप"),
    ("वेब साईट", "वेबसाइट"),
    ("वेब साइट", "वेबसाइट"),
    ("कैलक्युलेटर", "कैलकुलेटर"),
    ("वाई फाई", "वाईफाई"),
    ("वाई-फाई", "वाईफाई"),
    ("ब्लू टूथ", "ब्लूटूथ"),
    ("हॉट स्पॉट", "हॉटस्पॉट"),
    ("स्क्रीनशॉट", "स्क्रीन शॉट"),
    ("परसेंट", "प्रतिशत"),
    ("आवाज़", "आवाज"),
    ("वाल्यूम", "वॉल्यूम"),
    ("विडिओ", "वीडियो"),
    ("विडियो", "वीडियो"),
    ("खोल दीजिए", "खोलो"),
    ("खोल दो", "खोलो"),
    ("पढ़िए", "पढ़ो"),
    ("पढ़ दो", "पढ़ो"),
    ("भेजिए", "भेजो"),
    ("भेज दो", "भेजो"),
    ("हटाइए", "हटाओ"),
    ("हटा दो", "हटाओ"),
    ("कर दीजिए", "करो"),
    ("कर दो", "करो"),
    ("कीजिए", "करो"),
    ("करिए", "करो"),
)

_HINDI_BARE_KAR_RE = re.compile(
    r'(कैंसिल|क्लियर|साफ|सेव|रद्द|बंद|चालू|ओपन|क्लोज|ऑन|ऑफ|अनडू|रिजेक्ट|कट|कॉल|मैसेज)\s+कर(?=\s|$|[,.!?])'
)


def normalize_command_text(text: str) -> str:
    """Normalizes EN/TE/HI command spelling variants from Google Speech-to-Text."""
    t = str(text or "").lower().strip()
    t = re.sub(r'[.!?,]+$', '', t).strip()
    for src, dst in _MULTILANG_REPLACEMENTS:
        if src in t:
            t = t.replace(src, dst)
    t = _HINDI_BARE_KAR_RE.sub(r'\1 करो', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t


# ================== LANGUAGE KEYWORDS ==================
YES_WORDS = (
    "yes", "yeah", "yep", "sure", "ok", "okay",
    "అవును", "సరే",
    "हाँ", "ठीक", "ठीक है"
)

NO_WORDS = (
    "no", "nope",
    "కాదు",
    "नहीं"
)

# ================== STOP WORDS ==================
STOP_WORDS = [
    # English - natural stop phrases and words
    "stop",
    "stop it",
    "stop now",
    "stop please",
    "please stop",
    "just stop",
    "okay stop",
    "friday stop",
    "stop friday",
    "stop speaking",
    "stop talking",
    "that's enough",
    "thats enough",
    "enough now",
    "shut up",
    "be quiet",
    "quiet please",
    "hush",
    "halt",
    "pause",
    "hold on",

    # Telugu
    "ఆపు",
    "ఆపండి",
    "చాలు",
    "ఆపు ఆపు",
    "మాట్లాడటం ఆపు",
    "చాలు ఆపు",
    "రుకో",

    # Hindi
    "रुको",
    "रुको रुको",
    "रुक जाओ",
    "बस",
    "बस करो",
    "बस बस",
    "चुप",
    "चुप रहो",
    "बोलना बंद करो",
    "रोक दो",
]

# ================== CANCEL WORDS ==================
# These trigger a soft "cancel + re-listen" rather than hard stop
CANCEL_WORDS = [
    # English - 2- and 3-word phrases for reliable recognition (no bare single-word "cancel")
    "cancel command",
    "cancel that",
    "cancel it",
    "cancel now",
    "please cancel",
    "okay cancel",
    "ok cancel",
    "friday cancel",
    "cancel friday",
    "my mistake",
    "that's wrong",
    "ignore that",
    "forget it",
    "never mind",
    "nevermind",
    "no need",
    "sorry friday",
    "sorry cancel",

    # Telugu
    "క్యాన్సల్ చేయి",
    "రద్దు చేయి",
    "వద్దు ఆపు",
    "తప్పు అయింది",
    "క్షమించండి సార్",
    "అవసరం లేదు",
    "వదిలేయ్",

    # Hindi
    "कैंसिल करो",
    "रद्द करो",
    "माफ करना",
    "छोड़ दो",
    "गलती हो गई",
    "रहने दो",
    "जरूरत नहीं",
]

EXIT_WORDS = [
    "sleep friday",
    "friday sleep",
    "go to sleep",
    "goodbye friday",
    "good night friday",
    "sleep now",
    "exit friday",
    "friday exit",
    "exit",
    "goodbye",
    "close friday",

    # Telugu
    "స్లీప్ ఫ్రైడే",
    "నిద్రపో ఫ్రైడే",
    "నిద్రపో",
    "నిద్ర పో",
    "గుడ్ నైట్ ఫ్రైడే",
    "గుడ్ బై ఫ్రైడే",
    "సెలవు ఫ్రైడే",
    "వెళ్ళు",
    "వెళ్ళిపో",
    "ముగించు",

    # Hindi
    "स्लीप फ्राइडे",
    "सो जाओ फ्राइडे",
    "गुड नाइट फ्राइडे",
    "गुड बाय फ्राइडे",
    "अलविदा फ्राइडे",
    "सो जाओ",
    "अब सो जाओ",
    "बंद हो जाओ",
]

# ================== INTENT PREDICATES ==================
QUESTION_STARTERS = {
    "what", "why", "how", "who", "where", "when", "which", "tell", "explain",
    "search", "google", "is", "are", "can", "could", "do", "does",
    "ఏమిటి", "ఎందుకు", "ఎలా", "ఎవరు", "ఎక్కడ", "ఎప్పుడు",
    "क्या", "क्यों", "कैसे", "कौन", "कहाँ", "कब"
}
# SOV languages (Telugu/Hindi) place interrogatives at end/middle of the sentence
_SOV_QUESTION_MARKERS = (
    "ఏమిటి", "ఎందుకు", "ఎలా", "గురించి", "అంటే ఏ",
    "क्या", "क्यों", "कैसे", "मतलब", "बारे में",
)

def _has_question_intent(text: str) -> bool:
    words = text.split()
    if words and words[0] in QUESTION_STARTERS:
        return True
    return any(marker in text for marker in _SOV_QUESTION_MARKERS)

def is_stop_command(text: str) -> bool:
    """Detects if an utterance is an intentional Hard Stop command."""
    if not text:
        return False
    t = normalize_command_text(text)
    # Exact match (allow standalone "बंद करो" to stop speech, never hijack "क्रोम बंद करो")
    if t == "बंद करो" or any(phrase == t for phrase in STOP_WORDS):
        return True
    if _has_question_intent(t):
        return False
    # Short commands starting or ending with a stop phrase
    if any(t.startswith(phrase + " ") or t.endswith(" " + phrase) for phrase in STOP_WORDS):
        return True
    return False

def is_cancel_command(text: str) -> bool:
    """Detects if an utterance is an intentional Soft Cancel command."""
    if not text:
        return False
    t = normalize_command_text(text)
    # Exact match
    if any(phrase == t for phrase in CANCEL_WORDS):
        return True
    if _has_question_intent(t):
        return False
    if any(t.startswith(phrase + " ") or t.endswith(" " + phrase) for phrase in CANCEL_WORDS):
        return True
    return False

def is_exit_command(text: str) -> bool:
    """Detects if an utterance is an exit/sleep command."""
    if not text:
        return False
    t = normalize_command_text(text)
    if any(phrase == t for phrase in EXIT_WORDS):
        return True
    if _has_question_intent(t):
        return False
    if any(t.startswith(phrase + " ") or t.endswith(" " + phrase) for phrase in EXIT_WORDS):
        return True
    return False

# ================== ECHO-AWARE INTERRUPT DETECTION (WHILE SPEAKING) ==================
_INTERRUPT_STOP_PHRASES = (
    "stop speaking", "stop talking", "please stop", "just stop", "okay stop",
    "friday stop", "stop friday", "stop it", "stop now", "shut up",
    "be quiet", "quiet please", "that's enough", "thats enough", "enough now",
    "hold on", "stop", "halt", "hush", "quiet", "pause",
    "ఆపు ఆపు", "మాట్లాడటం ఆపు", "చాలు ఆపు", "ఆపు", "ఆపండి", "చాలు", "రుకో",
    "बोलना बंद करो", "चुप रहो", "बस करो", "रुक जाओ", "रोक दो",
    "रुको रुको", "रुको", "बस बस", "बस", "चुप",
)

_INTERRUPT_CANCEL_PHRASES = (
    "cancel command", "cancel that", "cancel it", "cancel now", "please cancel",
    "okay cancel", "ok cancel", "friday cancel", "cancel friday",
    "never mind", "nevermind", "ignore that", "forget it", "my mistake",
    "that's wrong", "no need", "sorry friday", "sorry cancel",
    "క్యాన్సల్ చేయి", "రద్దు చేయి", "వద్దు ఆపు", "క్షమించండి సార్", "అవసరం లేదు",
    "कैंसिल करो", "रद्द करो", "माफ करना", "छोड़ दो", "रहने दो",
)

_INTERRUPT_EXIT_PHRASES = (
    "sleep friday", "friday sleep", "go to sleep", "goodbye friday", "good night friday",
    "sleep now", "friday exit", "exit friday", "close friday", "goodbye", "exit",
    "స్లీప్ ఫ్రైడే", "నిద్రపో ఫ్రైడే", "గుడ్ నైట్ ఫ్రైడే", "గుడ్ బై ఫ్రైడే", "నిద్రపో", "వెళ్ళు", "ముగించు",
    "स्लीप फ्राइडे", "सो जाओ फ्राइडे", "गुड नाइट फ्राइडे", "अलविदा फ्राइडे", "सो जाओ", "बंद हो जाओ",
)


def _count_phrase(text: str, phrase: str) -> int:
    if not text or not phrase:
        return 0
    if phrase.isascii():
        return len(re.findall(rf'\b{re.escape(phrase)}\b', text))
    return text.count(phrase)


def match_interrupt_command(text: str, current_spoken_text: str = "") -> str | None:
    """
    Used ONLY while Friday is actively speaking.
    Returns canonical 'stop', 'cancel', 'exit', or None.
    Compares interrupt phrase counts against CURRENT_TEXT so:
      - User saying single-word 'stop' / 'cancel' (even mixed with speaker echo) ALWAYS triggers.
      - Friday's own spoken sentence echoing back (e.g. 'bus stop') does NOT self-interrupt.
    """
    if not text:
        return None
    heard = normalize_command_text(text)
    spoken = normalize_command_text(current_spoken_text or "")

    # Exact multi-word interrupt commands always win immediately
    if heard in ("stop speaking", "stop talking", "stop stop", "stop stop stop", "please stop", "shut up", "be quiet", "ఆపు ఆపు", "ఆపండి", "మాట్లాడటం ఆపు", "रुको रुको", "बोलना बंद करो", "बंद करो", "बस करो"):
        return "stop"
    if heard in ("cancel command", "cancel that", "cancel it", "cancel now", "please cancel", "never mind", "nevermind", "క్యాన్సల్ చేయి", "రద్దు చేయి", "कैंसिल करो", "रद्द करो"):
        return "cancel"

    # Check if heard audio contains any interrupt phrase MORE times than Friday's own text
    for phrase in _INTERRUPT_STOP_PHRASES:
        if _count_phrase(heard, phrase) > _count_phrase(spoken, phrase):
            return "stop"

    for phrase in _INTERRUPT_CANCEL_PHRASES:
        if _count_phrase(heard, phrase) > _count_phrase(spoken, phrase):
            return "cancel"

    for phrase in _INTERRUPT_EXIT_PHRASES:
        if _count_phrase(heard, phrase) > _count_phrase(spoken, phrase):
            return "exit"

    return None

# ================== VOICE FILTER PROMPTS ==================
# Fragments of Friday's own voice output — used to filter mic echo/self-hearing
FRIDAY_PROMPTS = [
    "please say the secret code",
    "please choose language",
    "english telugu or hindi",
    "friday is running",
    "i am ready",
    "you can speak now",
    "i didn't catch that",
    "try again",
    "attempts left",
    "wrong code",
    "access denied",
    "going back to sleep",
    "got it", "listening again",
    "could not close", "website tab",
    "closing the active",
    "opening whatsapp",
    "access granted",
    "i am friday",
    "how can i help",
    "hello chaitanya",

    # Telugu
    "భాషను ఎంచుకోండి", "తెలుగు ఎంచుకోబడింది", "నేను సిద్ధంగా ఉన్నాను",
    "మీరు ఇప్పుడు మాట్లాడవచ్చు", "రహస్య కోడ్", "మళ్ళీ ప్రయత్నించండి",
    "నిద్రపోతున్నాను", "అనుమతి నిరాకరించబడింది",
    "సరే", "మళ్ళీ వింటున్నాను", "క్లోజ్ చేయలేకపోయాను",

    # Hindi
    "भाषा चुनें", "हिंदी चुनी गई", "मैं तैयार हूँ",
    "आप अभी बोल सकते हैं", "गुप्त कोड", "फिर से प्रयास करें",
    "सो रहा हूँ", "पहुँच अस्वीकार",
    "ठीक है", "फिर से सुन रहा हूँ", "बंद नहीं कर सका"
]
