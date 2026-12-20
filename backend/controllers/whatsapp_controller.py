import ctypes
import difflib
import os
import re
import time
import urllib.parse
import webbrowser
import pyautogui
import pygetwindow as gw
from utils.firebase_util import get_db

# Keep PyAutoGUI emergency corner abort enabled for safety
pyautogui.FAILSAFE = True

# Optional safe Win32 & UI Automation imports
try:
    import win32con
    import win32gui
    import win32process
    HAS_WIN32 = True
except Exception:
    HAS_WIN32 = False

try:
    import uiautomation as auto
    HAS_UIA = True
except Exception:
    HAS_UIA = False

# ================== FIREBASE CONTACT CACHE ==================
_CONTACTS_CACHE: list[dict] = []
_CACHE_LOADED_AT: float = 0.0
_CACHE_TTL_SEC: float = 60.0

# ================== UI AUTOMATION BUTTON LABELS ==================
VOICE_CALL_LABELS = (
    "voice call",
    "audio call",
    "start voice call",
    "start audio call",
    "call",
)
VIDEO_CALL_LABELS = (
    "video call",
    "start video call",
)
SEND_BUTTON_LABELS = (
    "send",
    "send message",
)
REJECT_CALL_LABELS = (
    "decline",
    "reject",
    "end call",
    "hang up",
    "leave call",
    "leave",
    "decline call",
    "reject call",
    "end video call",
    "end voice call",
)


# ================== PHONE & CONTACT HELPERS ==================
def normalize_phone(raw_phone: str) -> str | None:
    """
    Cleans a phone number into digits suitable for whatsapp://send?phone=.
    Prepends '91' for 10-digit numbers (default India country code).
    """
    if not raw_phone:
        return None
    digits = re.sub(r'\D', '', str(raw_phone))
    if len(digits) == 10:
        return "91" + digits
    if 11 <= len(digits) <= 15:
        return digits
    return None


def _clean_contact_name(name: str) -> str:
    cleaned = str(name or "").lower()
    cleaned = cleaned.replace("'s", "").replace("\u2019s", "")
    cleaned = re.sub(r'[^a-z0-9\u0c00-\u0c7f\u0900-\u097f\s]', ' ', cleaned)
    return re.sub(r'\s+', ' ', cleaned).strip()


def _load_contacts(force_refresh: bool = False) -> list[dict]:
    """Lazily connects to Firebase Firestore and caches contacts for 60s."""
    global _CONTACTS_CACHE, _CACHE_LOADED_AT
    now = time.time()
    if not force_refresh and _CONTACTS_CACHE and (now - _CACHE_LOADED_AT) < _CACHE_TTL_SEC:
        return _CONTACTS_CACHE

    db = get_db()
    if db is None:
        print("[WhatsApp] Firebase DB unavailable (check internet or credentials JSON).")
        return _CONTACTS_CACHE

    try:
        docs = db.collection('contacts').stream()
        loaded = []
        for doc in docs:
            data = doc.to_dict() or {}
            raw_name = str(data.get('name', '')).strip()
            norm_phone = normalize_phone(data.get('phone', ''))
            if raw_name and norm_phone:
                loaded.append({
                    "id": doc.id,
                    "name": raw_name,
                    "name_norm": _clean_contact_name(raw_name),
                    "phone": norm_phone,
                })
        _CONTACTS_CACHE = loaded
        _CACHE_LOADED_AT = now
        return _CONTACTS_CACHE
    except Exception as e:
        print(f"[WhatsApp] Firebase contact load error: {e}")
        return _CONTACTS_CACHE


def find_contact(name: str) -> tuple[str | None, str | None]:
    """
    Safely resolves a spoken contact name (or direct phone number) to (display_name, phone).
    Priority: direct phone -> exact -> whole-word -> unique substring -> high-confidence fuzzy.
    """
    raw = str(name or "").strip()
    if not raw:
        return None, None

    # Allow direct spoken/typed phone numbers
    if re.fullmatch(r'[\+\d\s\-()]{10,20}', raw):
        norm = normalize_phone(raw)
        if norm:
            return raw, norm

    target = _clean_contact_name(raw)
    if not target:
        return None, None

    contacts = _load_contacts()
    if not contacts:
        return None, None

    # 1. Exact match
    for c in contacts:
        if c["name_norm"] == target:
            return c["name"], c["phone"]

    # 2. Whole-word match (only if unique)
    word_pat = re.compile(rf'(?:^|\s){re.escape(target)}(?:$|\s)')
    word_hits = [c for c in contacts if word_pat.search(c["name_norm"])]
    if len(word_hits) == 1:
        return word_hits[0]["name"], word_hits[0]["phone"]

    # 3. Reverse whole-word match (e.g., spoken "call mom please" -> stored "mom")
    rev_hits = [
        c for c in contacts
        if c["name_norm"] and re.search(rf'(?:^|\s){re.escape(c["name_norm"])}(?:$|\s)', target)
    ]
    if len(rev_hits) == 1:
        return rev_hits[0]["name"], rev_hits[0]["phone"]

    # 4. Unique substring match (only for target length >= 3 to prevent 'a'/'r' false matches)
    if len(target) >= 3:
        sub_hits = [c for c in contacts if target in c["name_norm"] or c["name_norm"] in target]
        if len(sub_hits) == 1:
            return sub_hits[0]["name"], sub_hits[0]["phone"]

    # 5. High-confidence fuzzy match (guards minor STT spelling differences)
    name_map = {c["name_norm"]: c for c in contacts}
    matches = difflib.get_close_matches(target, list(name_map.keys()), n=1, cutoff=0.78)
    if matches:
        c = name_map[matches[0]]
        return c["name"], c["phone"]

    return None, None


def get_contact_number(name: str) -> str | None:
    """Backward-compatible helper returning only the normalized phone number."""
    _, phone = find_contact(name)
    return phone


def add_contact_to_db(name: str, phone: str) -> str:
    """
    Saves (or updates if the same name exists) a contact in Firebase Firestore.
    """
    clean_name = str(name or "").strip().lower()
    norm_phone = normalize_phone(phone)
    if not clean_name:
        return "Please provide a valid contact name, sir."
    if not norm_phone:
        return "Please provide a valid 10-digit or international phone number, sir."

    db = get_db()
    if db is None:
        return "Cannot save contact because Firebase is not connected right now, sir."

    try:
        contacts_ref = db.collection('contacts')
        # Check for existing contact with the same normalized name to prevent duplicates
        target_norm = _clean_contact_name(clean_name)
        for doc in contacts_ref.stream():
            data = doc.to_dict() or {}
            if _clean_contact_name(data.get('name', '')) == target_norm:
                contacts_ref.document(doc.id).update({"name": clean_name, "phone": norm_phone})
                _load_contacts(force_refresh=True)
                return f"Updated {clean_name} with number {norm_phone} in your contacts, sir."

        contacts_ref.add({"name": clean_name, "phone": norm_phone})
        _load_contacts(force_refresh=True)
        return f"Successfully saved {clean_name} with number {norm_phone} to your contacts, sir."
    except Exception as e:
        print(f"[WhatsApp] Error saving contact: {e}")
        return f"Error saving contact: {e}"


# ================== SAFE WINDOW FOCUS HELPERS ==================
def find_whatsapp_windows() -> list[tuple[int, str]]:
    """Returns list of visible top-level (hwnd, title) windows belonging to WhatsApp."""
    hits: list[tuple[int, str]] = []
    if HAS_WIN32:
        def _cb(hwnd, _):
            try:
                if win32gui.IsWindowVisible(hwnd):
                    title = win32gui.GetWindowText(hwnd) or ""
                    if "whatsapp" in title.lower():
                        hits.append((hwnd, title))
            except Exception:
                pass
        try:
            win32gui.EnumWindows(_cb, None)
        except Exception:
            pass
    else:
        for w in gw.getWindowsWithTitle('WhatsApp'):
            if w.title and "whatsapp" in w.title.lower():
                hits.append((w._hWnd, w.title))
    return hits


def _is_whatsapp_foreground() -> bool:
    """STRICT SAFETY GUARD: True only when the currently active window really is WhatsApp."""
    try:
        if HAS_WIN32:
            hwnd = win32gui.GetForegroundWindow()
            title = (win32gui.GetWindowText(hwnd) or "").lower()
            return "whatsapp" in title
        active = gw.getActiveWindow()
        return bool(active and "whatsapp" in (active.title or "").lower())
    except Exception:
        return False


def _bring_to_front(hwnd: int) -> bool:
    """Safely brings a WhatsApp window to the foreground WITHOUT blind mouse clicks."""
    try:
        if HAS_WIN32:
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.35)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
                # AttachThreadInput workaround when Windows blocks SetForegroundWindow
                fg_hwnd = win32gui.GetForegroundWindow()
                cur_tid = ctypes.windll.kernel32.GetCurrentThreadId()
                fg_tid = win32process.GetWindowThreadProcessId(fg_hwnd)[0]
                if fg_tid and fg_tid != cur_tid:
                    ctypes.windll.user32.AttachThreadInput(fg_tid, cur_tid, True)
                    try:
                        win32gui.BringWindowToTop(hwnd)
                        win32gui.SetForegroundWindow(hwnd)
                    finally:
                        ctypes.windll.user32.AttachThreadInput(fg_tid, cur_tid, False)
            time.sleep(0.45)
            return _is_whatsapp_foreground()

        wins = gw.getWindowsWithTitle('WhatsApp')
        if wins:
            w = wins[0]
            if w.isMinimized:
                w.restore()
                time.sleep(0.35)
            w.activate()
            time.sleep(0.45)
            return _is_whatsapp_foreground()
    except Exception as e:
        print(f"[WhatsApp] Focus error: {e}")
    return False


def _wait_for_whatsapp_window(timeout: float = 9.0) -> list[tuple[int, str]]:
    """Polls until a visible WhatsApp window appears (safer and faster than blind long sleeps)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        wins = find_whatsapp_windows()
        if wins:
            return wins
        time.sleep(0.4)
    return []


def _focus_whatsapp_main(wait_timeout: float = 8.0) -> int | None:
    """Waits for WhatsApp main window and safely brings it to foreground."""
    wins = _wait_for_whatsapp_window(timeout=wait_timeout)
    if not wins:
        return None
    # Prefer the main "WhatsApp" window over floating call popups if both exist
    wins_sorted = sorted(wins, key=lambda item: (item[1].strip().lower() != "whatsapp", len(item[1])))
    hwnd = wins_sorted[0][0]
    _bring_to_front(hwnd)
    return hwnd


# ================== UI AUTOMATION HELPERS ==================
def _iter_buttons(root_control, max_depth: int = 12, max_nodes: int = 450):
    """Breadth-first bounded traversal over UI Automation controls looking for buttons."""
    queue = [(root_control, 0)]
    visited = 0
    while queue and visited < max_nodes:
        ctrl, depth = queue.pop(0)
        visited += 1
        try:
            ctype = ctrl.ControlTypeName
            if ctype in ("ButtonControl", "SplitButtonControl", "MenuItemControl"):
                yield ctrl
            if depth < max_depth:
                for child in ctrl.GetChildren():
                    queue.append((child, depth + 1))
        except Exception:
            continue


def _invoke_button(ctrl) -> bool:
    """Activates a UIA button via InvokePattern first, then safe center click inside its rect."""
    try:
        invoke = ctrl.GetInvokePattern()
        if invoke:
            invoke.Invoke()
            return True
    except Exception:
        pass
    try:
        rect = ctrl.BoundingRectangle
        if rect and rect.width() > 4 and rect.height() > 4:
            ctrl.Click(simulateMove=False)
            return True
    except Exception:
        pass
    return False


VOICE_CALL_EXCLUDE = ("video", "end", "decline", "reject", "missed", "history", "tab", "link", "new call", "create", "calls")
VIDEO_CALL_EXCLUDE = ("audio", "voice", "end", "decline", "reject", "missed", "history", "tab", "link", "new call", "create")
SEND_EXCLUDE = ("voice", "video", "audio", "emoji", "attach", "sticker", "gif")
REJECT_EXCLUDE = ("send", "audio call", "video call", "voice call")


def _find_and_click_uia_button(hwnd: int, target_labels: tuple[str, ...], exclude_terms: tuple[str, ...] = ()) -> bool:
    """
    Searches a WhatsApp window's accessibility tree for a button matching target_labels.
    Checks ALL exact matches first before trying safe partial matches.
    Logs discovered button names if no match is found to aid debugging.
    """
    if not HAS_UIA:
        print("[WhatsApp UIA] uiautomation not installed.")
        return False

    try:
        with auto.UIAutomationInitializerInThread():
            root = auto.ControlFromHandle(hwnd)
            if not root:
                return False

            discovered = []
            exact_matches = []
            partial_matches = []
            labels_lower = tuple(lbl.lower() for lbl in target_labels)
            excl_lower = tuple(x.lower() for x in exclude_terms)

            for btn in _iter_buttons(root):
                try:
                    name = (btn.Name or "").strip()
                    auto_id = (btn.AutomationId or "").strip()
                    if name:
                        discovered.append(name)
                    name_l = name.lower()
                    id_l = auto_id.lower()

                    if any(ex in name_l for ex in excl_lower):
                        continue

                    if any(name_l == lbl or id_l == lbl for lbl in labels_lower):
                        exact_matches.append((btn, name, auto_id))
                    elif any(lbl in name_l or (len(lbl) >= 5 and lbl in id_l) for lbl in labels_lower):
                        partial_matches.append((btn, name, auto_id))
                except Exception:
                    continue

            for btn, name, auto_id in exact_matches:
                print(f"[WhatsApp UIA] Exact match button '{name}' (id='{auto_id}')")
                if _invoke_button(btn):
                    return True

            # Try best partial match (prefer shorter, more specific labels like "Video call")
            partial_matches.sort(key=lambda item: len(item[1]))
            for btn, name, auto_id in partial_matches:
                print(f"[WhatsApp UIA] Matched button '{name}' (id='{auto_id}')")
                if _invoke_button(btn):
                    return True

            if discovered:
                unique_names = list(dict.fromkeys(discovered))[:25]
                print(f"[WhatsApp UIA] No match for {target_labels}. Visible buttons: {unique_names}")
    except Exception as e:
        print(f"[WhatsApp UIA] Lookup error: {e}")

    return False


# ================== PUBLIC WHATSAPP ACTIONS ==================
def send_whatsapp_message(name: str, message: str, phone: str | None = None) -> str:
    """
    Opens WhatsApp chat for the contact with pre-filled text and sends it safely.
    Never presses Enter outside the verified WhatsApp window.
    """
    msg_text = str(message or "").strip()
    if not msg_text:
        return "The message is empty, sir. Please speak your message first."

    resolved_name = name
    resolved_phone = normalize_phone(phone) if phone else None
    if not resolved_phone:
        resolved_name, resolved_phone = find_contact(name)
    if not resolved_phone:
        return f"Contact {name} not found in your Firebase contacts, sir."

    encoded = urllib.parse.quote(msg_text)
    url = f"whatsapp://send?phone={resolved_phone}&text={encoded}"
    print(f"[WhatsApp] Opening chat for {resolved_name} ({resolved_phone}) to send message...")

    try:
        webbrowser.open(url)
        hwnd = _focus_whatsapp_main(wait_timeout=8.0)
        if not hwnd:
            return "WhatsApp Desktop window did not open. Please make sure WhatsApp is installed and logged in, sir."

        # Wait briefly for WhatsApp chat & prefilled text box to finish loading
        time.sleep(2.4)
        _bring_to_front(hwnd)

        # 1. Preferred: click real Send button via UI Automation
        if _find_and_click_uia_button(hwnd, SEND_BUTTON_LABELS, exclude_terms=SEND_EXCLUDE):
            return f"Message sent to {resolved_name}, sir."

        # 2. Safe fallback: press Enter ONLY if WhatsApp is verified foreground window
        if _is_whatsapp_foreground():
            pyautogui.press('enter')
            time.sleep(0.4)
            return f"Message sent to {resolved_name}, sir."

        return f"Opened chat with {resolved_name}, but WhatsApp was not in focus so I did not press send, sir."
    except pyautogui.FailSafeException:
        return "WhatsApp action aborted by user, sir."
    except Exception as e:
        print(f"[WhatsApp] Send message error: {e}")
        return f"Sorry sir, I could not send the message. Error: {e}"


def make_whatsapp_call(name: str, video: bool = False) -> str:
    """
    Initiates a WhatsApp voice or video call using Win32 focus + UI Automation button lookup,
    with safe foreground-verified keyboard shortcut fallback (Ctrl+Shift+C / Ctrl+Shift+V).
    Never uses fragile hardcoded pixel coordinates.
    """
    resolved_name, resolved_phone = find_contact(name)
    if not resolved_phone:
        return f"Contact {name} not found in your Firebase contacts, sir."

    call_type = "Video" if video else "Voice"
    target_labels = VIDEO_CALL_LABELS if video else VOICE_CALL_LABELS
    print(f"[WhatsApp] Initiating {call_type.lower()} call to {resolved_name} ({resolved_phone})...")

    try:
        webbrowser.open(f"whatsapp://send?phone={resolved_phone}")
        hwnd = _focus_whatsapp_main(wait_timeout=9.0)
        if not hwnd:
            return "WhatsApp window not found. Please make sure WhatsApp Desktop is installed and logged in, sir."

        # Allow chat header & call buttons to render inside the WebView2/UWP shell
        time.sleep(2.8)
        _bring_to_front(hwnd)

        # 1. Preferred: click the real Voice/Video call button via UI Automation
        excl = VIDEO_CALL_EXCLUDE if video else VOICE_CALL_EXCLUDE
        if _find_and_click_uia_button(hwnd, target_labels, exclude_terms=excl):
            return f"{call_type} call started with {resolved_name}, sir."

        # 2. Safe fallback: try WhatsApp Desktop shortcuts ONLY while WhatsApp is foreground
        if _is_whatsapp_foreground():
            shortcut = ('ctrl', 'shift', 'v') if video else ('ctrl', 'shift', 'c')
            print(f"[WhatsApp] UIA button not matched; trying safe shortcut {shortcut} in foreground WhatsApp.")
            pyautogui.hotkey(*shortcut)
            time.sleep(0.8)
            return f"Opened chat with {resolved_name} and triggered the {call_type.lower()} call shortcut, sir."

        return f"Opened chat with {resolved_name}, but WhatsApp could not be focused safely to start the call, sir."
    except pyautogui.FailSafeException:
        return "WhatsApp call aborted by user, sir."
    except Exception as e:
        print(f"[WhatsApp] Call error: {e}")
        return f"Sorry sir, I could not start the {call_type.lower()} call. Error: {e}"


def reject_call() -> str:
    """
    Safely scans ALL WhatsApp windows (including separate incoming/active call popups)
    and clicks Decline / Reject / End call via UI Automation.
    """
    wins = find_whatsapp_windows()
    if not wins:
        return "No active WhatsApp call window found, sir."

    # Check floating call popup windows first (titles often differ from plain "WhatsApp")
    wins_sorted = sorted(wins, key=lambda item: (item[1].strip().lower() == "whatsapp",))

    for hwnd, title in wins_sorted:
        print(f"[WhatsApp] Checking window '{title}' (hwnd={hwnd}) for Decline/End call button...")
        _bring_to_front(hwnd)
        if _find_and_click_uia_button(hwnd, REJECT_CALL_LABELS, exclude_terms=REJECT_EXCLUDE):
            return "Call declined and ended, sir."

    # Safe fallback: press Esc only if a WhatsApp window is genuinely in the foreground
    if _is_whatsapp_foreground():
        pyautogui.press('esc')
        return "Attempted to close the call prompt in WhatsApp, sir."

    return "Could not find a Decline or End Call button in WhatsApp right now, sir."


if __name__ == "__main__":
    print("WhatsApp Windows:", find_whatsapp_windows())
    print("Cached contacts count:", len(_load_contacts()))
