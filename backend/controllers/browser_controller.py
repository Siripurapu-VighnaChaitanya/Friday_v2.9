import os
import webbrowser
import pyautogui
import pygetwindow as gw
import time

from utils.constants import normalize_command_text

# Common website mappings
WEBSITE_MAP = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "facebook": "https://www.facebook.com",
    "instagram": "https://www.instagram.com",
    "twitter": "https://www.twitter.com",
    "github": "https://www.github.com",
    "stackoverflow": "https://www.stackoverflow.com",
    "gmail": "https://mail.google.com",
    "linkedin": "https://www.linkedin.com",
    "whatsapp": "https://web.whatsapp.com",
    "openai": "https://www.openai.com",
    "chatgpt": "https://chat.openai.com",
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


def is_known_website(raw_query: str) -> bool:
    """Returns True when the spoken target maps to a known site or domain name."""
    site = _normalize_site_name(raw_query)
    return bool(site in WEBSITE_MAP or ("." in site and " " not in site))


def open_website(query: str) -> bool:
    """
    Opens a website in Chrome.
    Supports English, Telugu, and Hindi website names, domains (like 'openai.com'),
    and general names (appending '.com').
    """
    query = _normalize_site_name(query)

    # 1. Check if it's a known website
    url = WEBSITE_MAP.get(query)
    
    # 2. If not known, check if it looks like a URL (contains a dot)
    if not url:
        if "." in query:
            if not query.startswith("http"):
                url = f"https://{query}"
            else:
                url = query
        else:
            # 3. If no dot, assume .com
            url = f"https://www.{(query.replace(' ', ''))}.com"

    try:
        # Use 'start chrome' to force Chrome on Windows
        os.system(f'start chrome "{url}"')
        return True
    except Exception as e:
        print(f"Error opening website: {e}")
        # Fallback to default browser if chrome fails
        try:
            webbrowser.open(url)
            return True
        except:
            return False

def close_website(website_name: str = None):
    """
    Closes a specific tab in Chrome using Ctrl+Tab to search and Ctrl+W to close.
    """
    try:
        # If no specific name, just close current active tab
        if not website_name:
            pyautogui.hotkey('ctrl', 'w')
            return "Closing the active website tab."

        website_name = _normalize_site_name(website_name)
        
        # Find all Chrome windows
        chrome_windows = [w for w in gw.getWindowsWithTitle('Chrome') if 'Google Chrome' in w.title]
        
        if not chrome_windows:
            return "No Chrome windows found."

        # Search through ALL Chrome windows
        for chrome_win in chrome_windows:
            try:
                if chrome_win.isMinimized:
                    chrome_win.restore()
                chrome_win.activate()
                time.sleep(0.5)
            except:
                pass

            # Try to find the tab in this window (max 20 tabs)
            for _ in range(20):
                try:
                    active_win = gw.getActiveWindow()
                    # Verify we are in A Chrome window (any Chrome window is fine for cycling)
                    if not active_win or "Chrome" not in str(active_win.title):
                        try: chrome_win.activate()
                        except: pass
                        time.sleep(0.3)
                        active_win = gw.getActiveWindow()

                    if active_win and "Chrome" in str(active_win.title):
                        current_title = str(active_win.title).lower()
                        if website_name in current_title:
                            pyautogui.hotkey('ctrl', 'w')
                            return f"Closed {website_name} tab."
                    
                    # Switch to next tab
                    pyautogui.hotkey('ctrl', 'tab')
                    time.sleep(0.4) 
                except Exception as win_e:
                    print(f"Window interaction warning: {win_e}")
                    pyautogui.hotkey('ctrl', 'tab')
                    time.sleep(0.4)
            
        return f"Could not find a tab named {website_name} in any Chrome window."

    except Exception as e:
        print(f"Error closing website: {e}")
        return "Sorry, I could not close the website tab."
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
