# translator.py
from deep_translator import GoogleTranslator


def to_english(text):
    try:
        return GoogleTranslator(source="auto", target="en").translate(text)
    except Exception:
        return text


def from_english(text, target_lang):
    if not text or target_lang not in ("te", "hi"):
        return text
    try:
        from core.groq_engine import translate_reply
        return translate_reply(text, target_lang)
    except Exception:
        pass
    try:
        return GoogleTranslator(source="en", target=target_lang).translate(text)
    except Exception:
        return text
