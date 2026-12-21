import os
import re
import socket
import time
import webbrowser
import pyautogui
import pygetwindow as gw

from utils.constants import normalize_command_text

# Common website mappings
WEBSITE_MAP = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "github": "https://github.com",
    "stackoverflow": "https://stackoverflow.com",
    "stack overflow": "https://stackoverflow.com",
    "gmail": "https://mail.google.com",
    "linkedin": "https://www.linkedin.com",
    "whatsapp": "https://web.whatsapp.com",
    "openai": "https://openai.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "gemini": "https://gemini.google.com",
    "perplexity": "https://www.perplexity.ai",
    "amazon": "https://www.amazon.in",
    "flipkart": "https://www.flipkart.com",
    "netflix": "https://www.netflix.com",
    "spotify": "https://open.spotify.com",
    "canva": "https://www.canva.com",
    "figma": "https://www.figma.com",
    "leetcode": "https://leetcode.com",
    "hackerrank": "https://www.hackerrank.com",
    "geeksforgeeks": "https://www.geeksforgeeks.org",
    "render": "https://render.com",
    "vercel": "https://vercel.com",
    "netlify": "https://www.netlify.com",
    "wikipedia": "https://www.wikipedia.org",
    "reddit": "https://www.reddit.com",
    "quora": "https://www.quora.com",
    "notion": "https://www.notion.so",
    "google drive": "https://drive.google.com",
    "drive": "https://drive.google.com",
    "google maps": "https://maps.google.com",
    "maps": "https://maps.google.com",
    "zoom": "https://zoom.us",
}

# Telugu & Hindi spoken website names -> English keys in WEBSITE_MAP
LOCAL_WEBSITE_MAP = {
    # Telugu
    "యూట్యూబ్": "youtube",
    "గూగుల్": "google",
    "జీమెయిల్": "gmail",
    "జిమెయిల్": "gmail",
    "ఫేస్బుక్": "facebook",
    "ఫేస్ బుక్": "facebook",
    "ఇన్‌స్టాగ్రామ్": "instagram",
    "ఇన్స్టాగ్రామ్": "instagram",
    "ట్విట్టర్": "twitter",
    "గిట్హబ్": "github",
    "గిట్ హబ్": "github",
    "లింక్డ్ఇన్": "linkedin",
    "లింక్డిన్": "linkedin",
    "వాట్సాప్": "whatsapp",
    "చాట్జిపిటి": "chatgpt",
    "చాట్ జిపిటి": "chatgpt",
    "ఓపెన్ఏఐ": "openai",
    "అమెజాన్": "amazon",
    "ఫ్లిప్‌కార్ట్": "flipkart",
    "ఫ్లిప్కార్ట్": "flipkart",
    "నెట్‌ఫ్లిక్స్": "netflix",
    "నెట్ఫ్లిక్స్": "netflix",
    "స్పాటిఫై": "spotify",
    "జెమిని": "gemini",
    "క్లాడ్": "claude",
    "పర్ప్లెక్సిటీ": "perplexity",
    "రెండర్": "render",
    "వర్సెల్": "vercel",
    "లీట్‌కోడ్": "leetcode",
    "లీట్కోడ్": "leetcode",
    "కాన్వా": "canva",
    "వికీపీడియా": "wikipedia",
    "రెడ్డిట్": "reddit",
    # Hindi
    "यूट्यूब": "youtube",
    "गूगल": "google",
    "जीमेल": "gmail",
    "फेसबुक": "facebook",
    "इंस्टाग्राम": "instagram",
    "ट्विटर": "twitter",
    "गिटहब": "github",
    "लिंक्डइन": "linkedin",
    "व्हाट्सएप": "whatsapp",
    "चैटजीपीटी": "chatgpt",
    "चैट जीपीटी": "chatgpt",
    "ओपनएआई": "openai",
    "अमेज़न": "amazon",
    "अमेजन": "amazon",
    "फ्लिपकार्ट": "flipkart",
    "नेटफ्लिक्स": "netflix",
    "स्पॉटिफाई": "spotify",
    "जेमिनी": "gemini",
    "क्लॉड": "claude",
    "रेंडर": "render",
    "वर्सेल": "vercel",
    "लीटकोड": "leetcode",
    "कैनवा": "canva",
    "विकिपीडिया": "wikipedia",
    "रेडिट": "reddit",
}

# Tab-title match keywords for smarter Chrome tab closing
_TAB_TITLE_ALIASES = {
    "twitter": ("twitter", "x"),
    "x": ("twitter", "x"),
    "gmail": ("gmail", "inbox", "mail"),
    "chatgpt": ("chatgpt", "openai"),
    "openai": ("openai", "chatgpt"),
    "google drive": ("google drive", "my drive", "drive"),
    "drive": ("google drive", "my drive", "drive"),
    "stack overflow": ("stack overflow", "stackoverflow"),
    "stackoverflow": ("stack overflow", "stackoverflow"),
}


def _normalize_site_name(raw_query: str) -> str:
    query = normalize_command_text(raw_query)
    # Remove website suffix (EN/TE/HI)
    for suffix in (" website", " site", " వెబ్సైట్", " वेबसाइट"):
        if query.endswith(suffix):
            query = query[:-len(suffix)].strip()
            break
    # Map Telugu / Hindi spoken site names to English keys
    if query in LOCAL_WEBSITE_MAP:
        return LOCAL_WEBSITE_MAP[query]
    for local_name, eng_key in LOCAL_WEBSITE_MAP.items():
        if local_name in query:
            return eng_key
    return query


def _domain_exists(host: str) -> bool:
    if os.environ.get("FRIDAY_SKIP_DNS_CHECK") == "1":
        return True
    try:
        socket.getaddrinfo(host, 443)
        return True
    except OSError:
        return False


def _resolve_website_url(site: str) -> str | None:
    """Resolves a clean English website name/domain to a verified launch URL."""
    if not site or re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', site):
        return None

    # 1. Exact mapped site
    if site in WEBSITE_MAP:
        return WEBSITE_MAP[site]

    # 2. Explicit domain like 'render.com' or 'friday.vercel.app'
    compact = site.replace(" ", "")
    if "." in compact and not compact.startswith(".") and not compact.endswith("."):
        host = re.sub(r'^https?://', '', compact).split("/")[0]
        if _domain_exists(host):
            return compact if compact.startswith("http") else f"https://{compact}"
        return None

    # 3. General site name: verify .com / .org / .in / .ai before opening
    slug = re.sub(r'[^a-z0-9-]', '', compact.lower())
    if len(slug) < 2:
        return None
    for tld in ("com", "org", "in", "ai", "io"):
        host = f"www.{slug}.{tld}" if tld in ("com", "org", "in") else f"{slug}.{tld}"
        if _domain_exists(host):
            return f"https://{host}"
    return None


def is_known_website(raw_query: str) -> bool:
    """Returns True when the spoken target maps to a known site or reachable domain."""
    site = _normalize_site_name(raw_query)
    if site in WEBSITE_MAP:
        return True
    if not site or re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', site):
        return False
    compact = site.replace(" ", "")
    if "." in compact and not compact.startswith(".") and not compact.endswith("."):
        host = re.sub(r'^https?://', '', compact).split("/")[0]
        return _domain_exists(host)
    return False


def open_website(query: str) -> bool:
    """
    Opens a verified website in Chrome.
    Supports English/Telugu/Hindi website names and domains without opening nonexistent bogus URLs.
    """
    site = _normalize_site_name(query)
    url = _resolve_website_url(site)
    if not url:
        return False

    try:
        os.system(f'start chrome "{url}"')
        return True
    except Exception as e:
        print(f"Error opening website: {e}")
        try:
            webbrowser.open(url)
            return True
        except Exception:
            return False


def _tab_matches(title_lower: str, site_key: str) -> bool:
    root = site_key.split(".")[0].strip()
    candidates = _TAB_TITLE_ALIASES.get(site_key, (site_key, root))
    for tok in candidates:
        if tok and tok in title_lower:
            return True
    return False


def close_website(website_name: str = None):
    """
    Closes a matching tab in Chrome with a single clean pass per window (no endless tab cycling).
    """
    try:
        if not website_name:
            pyautogui.hotkey('ctrl', 'w')
            return "Closing the active website tab."

        site_key = _normalize_site_name(website_name)
        if not site_key or re.search(r'[\u0c00-\u0c7f\u0900-\u097f]', site_key):
            return "I could not recognize the website name to close, sir."

        chrome_windows = [w for w in gw.getWindowsWithTitle('Chrome') if 'Google Chrome' in w.title]
        if not chrome_windows:
            return "No Chrome windows are open right now, sir."

        for chrome_win in chrome_windows:
            try:
                if chrome_win.isMinimized:
                    chrome_win.restore()
                chrome_win.activate()
                time.sleep(0.35)
            except Exception:
                pass

            first_title = None
            visited_titles = []
            for idx in range(12):
                try:
                    active_win = gw.getActiveWindow()
                    if not active_win or "Chrome" not in str(active_win.title):
                        break

                    current_title = str(active_win.title).lower()
                    if _tab_matches(current_title, site_key):
                        pyautogui.hotkey('ctrl', 'w')
                        return f"Closed the {site_key} tab, sir."

                    if first_title is None:
                        first_title = current_title
                    elif current_title == first_title and len(set(visited_titles)) >= 2:
                        # Completed one full cycle around this window's tabs — stop cleanly
                        break

                    visited_titles.append(current_title)
                    if len(visited_titles) >= 3 and len(set(visited_titles[-3:])) == 1:
                        # Single-tab window or tab switch blocked — do not loop further
                        break

                    pyautogui.hotkey('ctrl', 'tab')
                    time.sleep(0.25)
                except Exception as win_e:
                    print(f"Window interaction warning: {win_e}")
                    break

        return f"I could not find an open {site_key} tab in Chrome, sir."

    except Exception as e:
        print(f"Error closing website: {e}")
        return "Sorry, I could not close the website tab, sir."
def search_query(query: str):
    """
    Performs a Google search for the given query.
    """
    url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
    try:
        os.system(f'start chrome "{url}"')
        return f"Searching for {query} on Google."
    except Exception as e:
        webbrowser.open(url)
        return f"Searching for {query}."
