import re
import requests
import datetime
from utils.config import GROQ_API_KEY

# ================== CONFIG ==================
# Using Groq's insanely fast cloud endpoint instead of local Ollama
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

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
- **[SYSTEM]**: For CPU/RAM/Battery/Health.
- **[CODE] task**: Use this for writing code. You MUST ALWAYS use this tool first when asked for code. NEVER provide literal code blocks in your initial response; instead, output [CODE] followed by the task. If you provide code later, wrap it in triple backticks.

### RESPONSE RULES:
1. You MUST speak directly to the user. You ARE a voice assistant.
2. IMPORTANT: NEVER include code blocks in your spoken response. They must only be generated via the [CODE] tool flow.
3. If you are using a tool like [VISION] or [WHATSAPP_CALL], output ONLY the tool tag or the tool tag plus a very short confirmation.
4. **CRITICAL: For ANY knowledge question (who is someone, what is something, explain a concept, etc.), answer DIRECTLY from your knowledge. Do NOT use [SEARCH]. Only use [SEARCH] if the user explicitly says "search" or "google it".**
5. Keep answers concise: 1-3 sentences for voice delivery. End answers politely with "sir" (English), "సార్" (Telugu), or "सर" (Hindi).
6. Format tool calls exactly: [WEATHER] city, [NEWS] category, [MAPS] location, [CURRENCY] query, [REMINDER] text, [SYSTEM], [CODE] task, [VISION], [SEARCH] query.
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

        # 2️⃣ CALL GROQ CLOUD API
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        response = requests.post(
            GROQ_API_URL,
            headers=headers,
            json={
                "model": "openai/gpt-oss-120b",  # 🚀 120B model confirmed available on this Groq account
                "messages": messages,
                "temperature": 0.1,  # Precision
                "max_tokens": 800    # Ensure full code blocks are generated
            },
            timeout=10  # Groq is ultra-fast, doesn't need 120s timeout!
        )
        
        if response.status_code == 200:
            # Groq uses standard OpenAI response format
            reply = response.json().get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        else:
            print(f"Groq API Error: {response.status_code} - {response.text}")
            return None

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
