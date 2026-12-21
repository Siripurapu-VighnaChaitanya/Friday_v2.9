import difflib
import re
import urllib.parse


# Shared EN/TE/HI command spelling normalization for Google Speech-to-Text variants
_MULTILANG_REPLACEMENTS = (
    ("\u200c", ""), ("\u200d", ""), ("\u200b", ""),
    ("wi-fi", "wifi"), ("wi fi", "wifi"),
    # Telugu variants
    ("క్యాన్సిల్", "క్యాన్సల్"), ("కాన్సిల్", "క్యాన్సల్"), ("కాన్సల్", "క్యాన్సల్"),
    ("క్లీయర్", "క్లియర్"), ("క్లిర్", "క్లియర్"),
    ("అన్డూ", "అండూ"), ("అన్డు", "అండూ"), ("అండు", "అండూ"),
    ("నమ్బర్", "నెంబర్"), ("నంబర్", "నెంబర్"),
    ("మెస్సేజ్", "మెసేజ్"), ("మేసేజ్", "మెసేజ్"), ("సందేశం", "మెసేజ్"),
    ("కాంటాక్టు", "కాంటాక్ట్"), ("కాంటెక్ట్", "కాంటాక్ట్"),
    ("ఫోను", "ఫోన్"), ("నేమ్", "పేరు"),
    ("చెయ్యండి", "చేయి"), ("చేయండి", "చేయి"), ("చెయ్యి", "చేయి"), ("చేయ్", "చేయి"), ("చెయ్", "చేయి"),
    ("చదవండి", "చదువు"), ("చదువ్", "చదువు"),
    ("తెరవండి", "తెరువు"), ("మూసివేయండి", "మూసేయి"), ("మూసివేయి", "మూసేయి"), ("మూసేయ్", "మూసేయి"),
    ("పంపండి", "పంపు"), ("పంపించు", "పంపు"),
    ("తీసేయ్", "తొలగించు"), ("తీసేయి", "తొలగించు"), ("తొలగించండి", "తొలగించు"),
    ("వాట్స్ యాప్", "వాట్సాప్"), ("వాట్స్అప్", "వాట్సాప్"), ("వాట్సప్", "వాట్సాప్"),
    ("వెబ్ సైట్", "వెబ్సైట్"),
    ("రిజెక్టు", "రిజెక్ట్"),
    # Hindi variants
    ("कैन्सिल", "कैंसिल"), ("कैन्सल", "कैंसिल"), ("कैंसल", "कैंसिल"),
    ("क्लीयर", "क्लियर"),
    ("अन्डू", "अंडू"), ("अंडु", "अंडू"), ("अनडू", "अंडू"),
    ("नम्बर", "नंबर"),
    ("मैसेज़", "मैसेज"), ("मेसेज", "मैसेज"), ("संदेश", "मैसेज"),
    ("कॉन्टेक्ट", "कॉन्टैक्ट"), ("कांटेक्ट", "कॉन्टैक्ट"), ("कांटैक्ट", "कॉन्टैक्ट"),
    ("फ़ोन", "फोन"), ("नेम", "नाम"),
    ("व्हाट्स ऐप", "व्हाट्सएप"), ("वॉट्सऐप", "व्हाट्सएप"), ("वॉट्सएप", "व्हाट्सएप"),
    ("वेब साईट", "वेबसाइट"), ("वेब साइट", "वेबसाइट"),
    ("विडिओ", "वीडियो"), ("विडियो", "वीडियो"),
    ("खोल दीजिए", "खोलो"), ("खोल दो", "खोलो"),
    ("पढ़िए", "पढ़ो"), ("पढ़ दो", "पढ़ो"),
    ("भेजिए", "भेजो"), ("भेज दो", "भेजो"),
    ("हटाइए", "हटाओ"), ("हटा दो", "हटाओ"),
    ("कर दीजिए", "करो"), ("कर दो", "करो"), ("कीजिए", "करो"), ("करिए", "करो"),
)
_HINDI_BARE_KAR_RE = re.compile(
    r"(कैंसिल|क्लियर|साफ|सेव|रद्द|बंद|चालू|ओपन|क्लोज|ऑन|ऑफ|अनडू|रिजेक्ट|कट|कॉल|मैसेज)\s+कर(?=\s|$|[,.!?])"
)


def normalize_multilang_text(text: str) -> str:
    t = str(text or "").lower().strip()
    t = re.sub(r"[.!?,]+$", "", t).strip()
    for src, dst in _MULTILANG_REPLACEMENTS:
        if src in t:
            t = t.replace(src, dst)
    t = _HINDI_BARE_KAR_RE.sub(r"\1 करो", t)
    return re.sub(r"\s+", " ", t).strip()


def normalize_phone(raw_phone: str) -> str | None:
    """
    Cleans a phone number into digits suitable for wa.me / whatsapp://send?phone=.
    Prepends '91' for 10-digit numbers (default India country code).
    """
    if not raw_phone:
        return None
    digits = re.sub(r"\D", "", str(raw_phone))
    if len(digits) == 10:
        return "91" + digits
    if 11 <= len(digits) <= 15:
        return digits
    return None


def _clean_contact_name(name: str) -> str:
    cleaned = str(name or "").lower()
    cleaned = cleaned.replace("'s", "").replace("\u2019s", "")
    cleaned = re.sub(r"[^a-z0-9\u0c00-\u0c7f\u0900-\u097f\s]", " ", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def find_web_contact(query_target: str, contacts: list[dict] | None) -> tuple[str | None, str | None]:
    """
    Resolves a contact from either a direct phone number or the user's browser-local
    contacts list (passed from localStorage — never exposing private server contacts).
    """
    raw = str(query_target or "").strip()
    if not raw:
        return None, None

    # Allow speaking/typing a direct phone number
    digits_only = re.sub(r"\D", "", raw)
    if len(digits_only) >= 10 and len(digits_only) == len(re.sub(r"[\s\-+()]", "", raw)):
        norm = normalize_phone(raw)
        if norm:
            return raw, norm

    target = _clean_contact_name(raw)
    if not target or not contacts:
        return None, None

    cleaned_list: list[tuple[str, str, str]] = []
    for item in contacts:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        phone = normalize_phone(str(item.get("phone", "")))
        if name and phone:
            cleaned_list.append((_clean_contact_name(name), name, phone))

    if not cleaned_list:
        return None, None

    # 1. Exact match
    for norm_name, orig_name, phone in cleaned_list:
        if norm_name == target:
            return orig_name, phone

    # 2. Whole-word match
    word_matches = [
        (orig_name, phone)
        for norm_name, orig_name, phone in cleaned_list
        if re.search(rf"\b{re.escape(target)}\b", norm_name) or re.search(rf"\b{re.escape(norm_name)}\b", target)
    ]
    if len(word_matches) == 1:
        return word_matches[0]

    # 3. Unique substring match
    sub_matches = [
        (orig_name, phone)
        for norm_name, orig_name, phone in cleaned_list
        if target in norm_name or norm_name in target
    ]
    if len(sub_matches) == 1:
        return sub_matches[0]

    # 4. Fuzzy match
    name_map = {norm_name: (orig_name, phone) for norm_name, orig_name, phone in cleaned_list}
    fuzzy = difflib.get_close_matches(target, list(name_map.keys()), n=1, cutoff=0.65)
    if fuzzy:
        return name_map[fuzzy[0]]

    return None, None


def build_whatsapp_message_links(phone: str, message: str) -> dict:
    norm = normalize_phone(phone) or ""
    encoded = urllib.parse.quote(str(message or "").strip())
    return {
        "web_url": f"https://wa.me/{norm}?text={encoded}",
        "app_url": f"whatsapp://send?phone={norm}&text={encoded}",
    }


def build_whatsapp_call_links(phone: str, video: bool = False) -> dict:
    norm = normalize_phone(phone) or ""
    data = {
        "web_url": f"https://wa.me/{norm}",
        "app_url": f"whatsapp://send?phone={norm}",
    }
    if not video and norm:
        data["tel_url"] = f"tel:+{norm}"
    return data


# ================== DICTATION CONTROL PHRASES (EN / TE / HI) ==================
_SEND_PHRASES = {
    "send message", "send the message", "send it", "send now", "send whatsapp",
    "మెసేజ్ పంపు", "సెండ్ మెసేజ్", "పంపు", "సెండ్",
    "मैसेज भेजो", "संदेश भेजो", "सेंड मैसेज", "भेजो",
}
_UNDO_PHRASES = {
    "undo message", "undo last message", "undo last line", "delete last line",
    "remove last line", "undo",
    "అండూ మెసేజ్", "మెసేజ్ అండూ", "చివరి లైన్ తీసేయి", "చివరి లైన్ తొలగించు", "చివరిది తొలగించు",
    "अंडू मैसेज", "मैसेज अंडू", "आखिरी लाइन हटाओ", "पिछली लाइन हटाओ",
}
_CLEAR_PHRASES = {
    "clear message", "clear draft", "reset message", "start over", "clear",
    "మెసేజ్ క్లియర్ చేయి", "డ్రాఫ్ట్ క్లియర్ చేయి", "క్లియర్",
    "मैसेज क्लियर करो", "मैसेज साफ करो", "क्लियर",
}
_CANCEL_PHRASES = {
    "cancel message", "cancel draft", "cancel whatsapp", "cancel", "stop message",
    "మెసేజ్ క్యాన్సల్ చేయి", "క్యాన్సల్ మెసేజ్", "క్యాన్సల్", "వద్దు",
    "मैसेज कैंसिल करो", "कैंसिल मैसेज", "कैंसिल", "छोड़ो",
}
_READ_PHRASES = {
    "read message", "read the message", "read draft", "what does it say", "read it",
    "మెసేజ్ చదువు", "డ్రాఫ్ట్ చదువు", "చదువు",
    "मैसेज पढ़ो", "संदेश पढ़ो", "पढ़ो",
}


def parse_draft_control(text: str) -> str | None:
    cleaned = normalize_multilang_text(text)
    if cleaned in _SEND_PHRASES:
        return "send"
    if cleaned in _UNDO_PHRASES:
        return "undo"
    if cleaned in _CLEAR_PHRASES:
        return "clear"
    if cleaned in _CANCEL_PHRASES:
        return "cancel"
    if cleaned in _READ_PHRASES:
        return "read"
    return None


# ================== NATURAL COMMAND PARSERS (ZERO-TOKEN FAST PATH) ==================
def try_parse_save_contact(query: str) -> tuple[str, str] | None:
    q = normalize_multilang_text(query)
    patterns = [
        r"(?:save|add|store)\s+(?:whatsapp\s+)?contact\s+(?P<name>.+?)\s+(?:with\s+)?(?:number|phone|mobile)?\s*(?P<phone>\+?\d[\d\s\-]{8,16}\d)\s*$",
        r"(?:save|add)\s+(?P<name>[a-zA-Z\u0c00-\u0c7f\u0900-\u097f ]+?)\s+(?:number|phone)\s+(?P<phone>\+?\d[\d\s\-]{8,16}\d)\s*$",
        r"(?:వాట్సాప్\s+)?కాంటాక్ట్\s+సేవ్\s+చేయి\s+(?P<name>.+?)\s+నెంబర్\s*(?P<phone>\+?\d[\d\s\-]{8,16}\d)\s*$",
        r"(?:नया\s+)?(?:नंबर|कॉन्टैक्ट)\s+सेव\s+करो\s+(?P<name>.+?)\s+(?:नंबर|फोन)\s*(?P<phone>\+?\d[\d\s\-]{8,16}\d)\s*$",
    ]
    for pat in patterns:
        m = re.search(pat, q, flags=re.IGNORECASE)
        if m:
            name = m.group("name").strip(" ,.-")
            phone = normalize_phone(m.group("phone"))
            if name and phone:
                return name, phone
    return None


def try_parse_one_shot_message(query: str) -> tuple[str, str] | None:
    q = normalize_multilang_text(query)
    patterns = [
        r"^(?:please\s+)?send\s+(?:a\s+)?whatsapp(?:\s+message|\s+text)?\s+to\s+(?P<name>.+?)\s+(?:saying|that|message|text|:)\s+(?P<msg>.+)$",
        r"^(?:please\s+)?whatsapp\s+(?P<name>.+?)\s+(?:saying|that|:)\s+(?P<msg>.+)$",
        r"^(?:please\s+)?send\s+(?:a\s+)?message\s+to\s+(?P<name>.+?)\s+on\s+whatsapp\s+(?:saying|that|:)\s+(?P<msg>.+)$",
        r"^(?P<name>.+?)\s+కి\s+వాట్సాప్\s+మెసేజ్\s+పంపు\s+(?P<msg>.+?)(?:\s+అని)?$",
        r"^(?P<name>.+?)\s+को\s+व्हाट्सएप\s+मैसेज\s+भेजो\s+(?P<msg>.+)$",
    ]
    for pat in patterns:
        m = re.match(pat, q, flags=re.IGNORECASE)
        if m:
            name = m.group("name").strip(" ,.-")
            msg = m.group("msg").strip(" ,.")
            if name and msg:
                return name, msg
    return None


def try_parse_draft_start(query: str) -> str | None:
    q = normalize_multilang_text(query)
    patterns = [
        r"^(?:please\s+)?send\s+(?:a\s+)?whatsapp(?:\s+message|\s+text)?\s+to\s+(?P<name>.+?)[.!?]*$",
        r"^(?:please\s+)?(?:message|text)\s+(?P<name>.+?)\s+on\s+whatsapp[.!?]*$",
        r"^(?:please\s+)?send\s+(?:a\s+)?message\s+to\s+(?P<name>.+?)\s+on\s+whatsapp[.!?]*$",
        r"^(?P<name>.+?)\s+కి\s+వాట్సాప్\s+మెసేజ్\s+పంపు[.!?]*$",
        r"^(?P<name>.+?)\s+को\s+व्हाट्सएप\s+मैसेज\s+भेजो[.!?]*$",
    ]
    for pat in patterns:
        m = re.match(pat, q, flags=re.IGNORECASE)
        if m:
            name = m.group("name").strip(" ,.-")
            if name:
                return name
    return None


def try_parse_call_command(query: str) -> tuple[str, bool] | None:
    q = normalize_multilang_text(query)
    video_patterns = [
        r"^(?:please\s+)?(?:make\s+a\s+)?(?:whatsapp\s+)?video\s+call\s+(?:to\s+)?(?P<name>.+?)(?:\s+on\s+whatsapp)?[.!?]*$",
        r"^(?:please\s+)?(?:call|video\s+call)\s+(?P<name>.+?)\s+(?:on\s+)?whatsapp\s+video[.!?]*$",
        r"^(?P<name>.+?)\s+కి\s+వాట్సాప్\s+వీడియో\s+కాల్\s+చేయి[.!?]*$",
        r"^(?P<name>.+?)\s+को\s+व्हाट्सएप\s+वीडियो\s+कॉल\s+करो[.!?]*$",
    ]
    for pat in video_patterns:
        m = re.match(pat, q, flags=re.IGNORECASE)
        if m and ("whatsapp" in q.lower() or "వాట్సాప్" in q or "व्हाट्सएप" in q):
            name = m.group("name").strip(" ,.-")
            if name:
                return name, True

    voice_patterns = [
        r"^(?:please\s+)?(?:make\s+a\s+)?(?:whatsapp\s+)?(?:voice\s+|audio\s+)?call\s+(?:to\s+)?(?P<name>.+?)\s+on\s+whatsapp[.!?]*$",
        r"^(?:please\s+)?whatsapp\s+(?:voice\s+|audio\s+)?call\s+(?:to\s+)?(?P<name>.+?)[.!?]*$",
        r"^(?P<name>.+?)\s+కి\s+వాట్సాప్\s+కాల్\s+చేయి[.!?]*$",
        r"^(?P<name>.+?)\s+को\s+व्हाट्सएप\s+कॉल\s+करो[.!?]*$",
    ]
    for pat in voice_patterns:
        m = re.match(pat, q, flags=re.IGNORECASE)
        if m:
            name = m.group("name").strip(" ,.-")
            if name and "video" not in name.lower():
                return name, False

    return None


def is_reject_call_command(query: str) -> bool:
    q = normalize_multilang_text(query)
    triggers = (
        "reject whatsapp call", "decline whatsapp call", "end whatsapp call",
        "hang up whatsapp", "reject call", "decline call", "end call", "hang up",
        "వాట్సాప్ కాల్ కట్ చేయి", "రిజెక్ట్ కాల్", "కాల్ కట్ చేయి",
        "कॉल कट करो", "व्हाट्सएप कॉल रिजेक्ट करो", "कॉल रिजेक्ट करो",
    )
    return any(t in q for t in triggers)


# ================== GUIDED 2-STEP CONTACT SAVE (NAME -> PHONE) ==================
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
    "कॉन्टैक्ट नाम सेव करो", "नाम सेव करो",
}
_NAME_SAVE_TRAILING_RE = re.compile(
    r"\s+(?:save the contact name|save contact name|confirm contact name|save name|confirm name|కాంటాక్ట్ పేరు సేవ్ చేయి|పేరు సేవ్ చేయి|कॉन्टैक्ट नाम सेव करो|नाम सेव करो)$",
    re.IGNORECASE,
)
_NAME_READ_WORDS = {
    "read contact name", "read the contact name", "read name", "repeat contact name", "repeat name",
    "కాంటాక్ట్ పేరు చదువు", "పేరు చదువు",
    "कॉन्टैक्ट नाम पढ़ो", "नाम पढ़ो",
}
_NAME_UNDO_WORDS = {
    "undo contact name", "undo the contact name", "undo name", "remove last word",
    "delete last word", "undo last word",
    "కాంటాక్ట్ పేరు అండూ", "పేరు అండూ", "చివరి పదం తొలగించు",
    "कॉन्टैक्ट नाम अंडू", "नाम अंडू", "आखिरी शब्द हटाओ",
}
_NAME_CLEAR_WORDS = {
    "clear contact name", "clear the contact name", "clear name", "reset contact name",
    "reset name", "delete contact name",
    "కాంటాక్ట్ పేరు క్లియర్ చేయి", "పేరు క్లియర్ చేయి",
    "कॉन्टैक्ट नाम क्लियर करो", "कॉन्टैक्ट नाम साफ करो", "नाम साफ करो",
}
_NAME_CANCEL_WORDS = {
    "cancel contact name", "cancel the contact name", "cancel contact", "cancel saving contact",
    "cancel saving", "cancel name", "cancel",
    "కాంటాక్ట్ పేరు క్యాన్సల్ చేయి", "కాంటాక్ట్ క్యాన్సల్ చేయి", "కాంటాక్ట్ రద్దు చేయి", "క్యాన్సల్",
    "कॉन्टैक्ट नाम कैंसिल करो", "कॉन्टैक्ट कैंसिल करो", "कॉन्टैक्ट रद्द करो", "कैंसिल",
}

_NUM_SAVE_EXACT = {
    "save contact number", "save the contact number", "save phone number", "save the phone number",
    "save number", "confirm contact number", "confirm number", "contact number done",
    "కాంటాక్ట్ నెంబర్ సేవ్ చేయి", "కాంటాక్ట్ నంబర్ సేవ్ చేయి", "ఫోన్ నెంబర్ సేవ్ చేయి", "నెంబర్ సేవ్ చేయి",
    "कॉन्टैक्ट नंबर सेव करो", "फोन नंबर सेव करो", "नंबर सेव करो",
}
_NUM_SAVE_TRAILING_RE = re.compile(
    r"\s+(?:save the contact number|save contact number|save the phone number|save phone number|confirm contact number|save number|confirm number|కాంటాక్ట్ నెంబర్ సేవ్ చేయి|కాంటాక్ట్ నంబర్ సేవ్ చేయి|ఫోన్ నెంబర్ సేవ్ చేయి|నెంబర్ సేవ్ చేయి|कॉन्टैक्ट नंबर सेव करो|फोन नंबर सेव करो|नंबर सेव करो)$",
    re.IGNORECASE,
)
_NUM_READ_WORDS = {
    "read contact number", "read the contact number", "read phone number", "read number",
    "repeat contact number", "repeat number",
    "కాంటాక్ట్ నెంబర్ చదువు", "కాంటాక్ట్ నంబర్ చదువు", "నెంబర్ చదువు",
    "कॉन्टैक्ट नंबर पढ़ो", "फोन नंबर पढ़ो", "नंबर पढ़ो",
}
_NUM_UNDO_WORDS = {
    "undo contact number", "undo the contact number", "undo phone number", "undo number",
    "remove last digits", "delete last digits", "undo last digits",
    "కాంటాక్ట్ నెంబర్ అండూ", "నెంబర్ అండూ",
    "कॉन्टैक्ट नंबर अंडू", "नंबर अंडू",
}
_NUM_CLEAR_WORDS = {
    "clear contact number", "clear the contact number", "clear phone number", "clear number",
    "reset contact number", "reset number", "delete contact number",
    "కాంటాక్ట్ నెంబర్ క్లియర్ చేయి", "నెంబర్ క్లియర్ చేయి",
    "कॉन्टैक्ट नंबर क्लियर करो", "कॉन्टैक्ट नंबर साफ करो", "नंबर साफ करो",
}
_NUM_CANCEL_WORDS = {
    "cancel contact number", "cancel the contact number", "cancel phone number", "cancel number",
    "cancel contact", "cancel saving contact", "cancel saving", "cancel",
    "కాంటాక్ట్ నెంబర్ క్యాన్సల్ చేయి", "కాంటాక్ట్ క్యాన్సల్ చేయి", "నెంబర్ క్యాన్సల్ చేయి", "క్యాన్సల్",
    "कॉन्टैक्ट नंबर कैंसिल करो", "कॉन्टैक्ट कैंसिल करो", "नंबर कैंसिल करो", "कैंसिल",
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


def is_contact_save_trigger(query: str) -> bool:
    return normalize_multilang_text(query) in _CONTACT_SAVE_TRIGGERS


def extract_spoken_digits(text: str) -> str:
    tokens = re.findall(r"\d+|[a-zA-Z\u0c00-\u0c7f\u0900-\u097f]+", str(text or "").lower())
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


def parse_contact_name_control(text: str) -> tuple[str | None, str]:
    raw = str(text or "").strip()
    norm = normalize_multilang_text(raw)
    if norm in _NAME_CANCEL_WORDS:
        return "cancel", ""
    if norm in _NAME_CLEAR_WORDS:
        return "clear", ""
    if norm in _NAME_UNDO_WORDS:
        return "undo", ""
    if norm in _NAME_READ_WORDS:
        return "read", ""
    if norm in _NAME_SAVE_EXACT:
        return "save", ""
    m = _NAME_SAVE_TRAILING_RE.search(norm)
    if m:
        return "save", raw.rstrip(".!?")[:min(m.start(), len(raw.rstrip(".!?")))].strip()
    return None, raw


def parse_contact_number_control(text: str) -> tuple[str | None, str]:
    raw = str(text or "").strip()
    norm = normalize_multilang_text(raw)
    if norm in _NUM_CANCEL_WORDS:
        return "cancel", ""
    if norm in _NUM_CLEAR_WORDS:
        return "clear", ""
    if norm in _NUM_UNDO_WORDS:
        return "undo", ""
    if norm in _NUM_READ_WORDS:
        return "read", ""
    if norm in _NUM_SAVE_EXACT:
        return "save", ""
    m = _NUM_SAVE_TRAILING_RE.search(norm)
    if m:
        return "save", raw.rstrip(".!?")[:min(m.start(), len(raw.rstrip(".!?")))].strip()
    return None, raw
