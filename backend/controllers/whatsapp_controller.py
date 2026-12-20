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
    "video and voice call",
)
VIDEO_CALL_LABELS = (
    "video call",
    "start video call",
)
COMBINED_CALL_LABELS = (
    "call",
    "calls menu",
    "start a call",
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
    "cancel call",
    "disconnect",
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
def find_whatsapp_windows(include_hidden_main: bool = False) -> list[tuple[int, str]]:
    """Returns list of top-level (hwnd, title) windows belonging to WhatsApp."""
    hits: list[tuple[int, str]] = []
    if HAS_WIN32:
        def _cb(hwnd, _):
            try:
                title = win32gui.GetWindowText(hwnd) or ""
                if not title or "whatsapp" not in title.lower():
                    return
                if win32gui.IsWindowVisible(hwnd):
                    hits.append((hwnd, title))
                elif include_hidden_main and (win32gui.GetClassName(hwnd) or "") == "WinUIDesktopWin32WindowClass":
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


def find_whatsapp_process_windows() -> list[tuple[int, str, str]]:
    """
    Finds ALL real top-level windows belonging to WhatsApp.Root.exe AND its child
    WebView2 processes — even when the floating Voice/Video Call popup title does
    NOT contain 'WhatsApp' (e.g. 'Voice call', 'Video call', or the contact name),
    and even if minimized.
    """
    results: list[tuple[int, str, str]] = []
    skip_classes = (
        "IME",
        "MSCTFIME UI",
        "GDI+ Hook Window Class",
        ".NET-BroadcastEventWindow",
        "H.NotifyIcon_",
        "ForegroundStaging",
        "ApplicationFrameInputSinkWindow",
    )

    if HAS_WIN32:
        pids: set[int] = set()
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name']):
                name = (proc.info.get('name') or '').lower()
                if 'whatsapp' in name:
                    pids.add(proc.info['pid'])
                    try:
                        for child in proc.children(recursive=True):
                            pids.add(child.pid)
                    except Exception:
                        pass
        except Exception as e:
            print(f"[WhatsApp] Process scan warning: {e}")

        def _cb(hwnd, _):
            try:
                cls = win32gui.GetClassName(hwnd) or ""
                if any(cls.startswith(sc) or sc in cls for sc in skip_classes):
                    return
                title = (win32gui.GetWindowText(hwnd) or "").strip()
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                is_wa_pid = pid in pids
                is_wa_title = "whatsapp" in title.lower()
                is_call_title = any(k in title.lower() for k in ("voice call", "video call", "incoming call", "group call"))

                if is_wa_pid or is_wa_title or is_call_title:
                    if win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
                        results.append((hwnd, title, cls))
            except Exception:
                pass

        try:
            win32gui.EnumWindows(_cb, None)
        except Exception:
            pass
    else:
        for hwnd, title in find_whatsapp_windows():
            results.append((hwnd, title, ""))

    # Deduplicate by hwnd
    seen = set()
    unique = []
    for item in results:
        if item[0] not in seen:
            seen.add(item[0])
            unique.append(item)
    return unique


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
    """Safely brings a WhatsApp window (even hidden in tray) to foreground WITHOUT blind mouse clicks."""
    try:
        if HAS_WIN32:
            if not win32gui.IsWindowVisible(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
                time.sleep(0.25)
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.35)
            try:
                win32gui.SetForegroundWindow(hwnd)
            except Exception:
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
    """Polls until a visible WhatsApp window appears (falls back to tray-hidden WinUI3 main window)."""
    deadline = time.time() + timeout
    start = time.time()
    while time.time() < deadline:
        wins = find_whatsapp_windows(include_hidden_main=(time.time() - start > 1.5))
        if wins:
            return wins
        time.sleep(0.4)
    return []


def _focus_whatsapp_main(wait_timeout: float = 8.0) -> int | None:
    """Waits for WhatsApp main window and safely brings it to foreground."""
    wins = _wait_for_whatsapp_window(timeout=wait_timeout)
    if not wins:
        return None
    wins_sorted = sorted(wins, key=lambda item: (item[1].strip().lower() != "whatsapp", len(item[1])))
    hwnd = wins_sorted[0][0]
    _bring_to_front(hwnd)
    return hwnd


# ================== UI AUTOMATION HELPERS (WinUI3 + WebView2) ==================
def _get_webview_handles(hwnd: int) -> list[int]:
    """
    Finds nested Chromium/WebView2 child handles inside WhatsApp's WinUIDesktopWin32WindowClass.
    Essential on WhatsApp Desktop 2.26xx where ControlFromHandle(top_hwnd) stops above WebView2.
    """
    handles: list[int] = []
    if HAS_WIN32:
        def _ccb(ch, _):
            try:
                cls = win32gui.GetClassName(ch) or ""
                if cls in ("Chrome_WidgetWin_0", "Chrome_WidgetWin_1", "Chrome_RenderWidgetHostHWND"):
                    handles.append(ch)
            except Exception:
                pass
            return True
        try:
            win32gui.EnumChildWindows(hwnd, _ccb, None)
        except Exception:
            pass
    # Fallback: include top-level hwnd itself for native WinUI3 call popups
    handles.append(hwnd)
    return handles


def _find_descendant_by_id(root_control, target_id: str, skip_ids: tuple[str, ...] = (), max_depth: int = 24, max_nodes: int = 600):
    """Finds a WebView2 DOM element by AutomationId (e.g., 'main', 'wa-popovers-bucket', 'RootWebArea')."""
    queue = [(root_control, 0)]
    visited = 0
    while queue and visited < max_nodes:
        ctrl, depth = queue.pop(0)
        visited += 1
        try:
            aid = (ctrl.AutomationId or "").strip()
            if aid in skip_ids:
                continue
            if aid == target_id:
                return ctrl
            if depth < max_depth:
                for ch in ctrl.GetChildren():
                    queue.append((ch, depth + 1))
        except Exception:
            continue
    return None


def _iter_buttons(root_control, max_depth: int = 26, max_nodes: int = 1200, skip_ids: tuple[str, ...] = ()):
    """Breadth-first traversal over UI Automation controls looking for interactive buttons."""
    queue = [(root_control, 0)]
    visited = 0
    while queue and visited < max_nodes:
        ctrl, depth = queue.pop(0)
        visited += 1
        try:
            aid = (ctrl.AutomationId or "").strip()
            if aid in skip_ids:
                continue
            ctype = ctrl.ControlTypeName
            if ctype in ("ButtonControl", "SplitButtonControl", "MenuItemControl", "ToggleButtonControl"):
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
SEND_EXCLUDE = ("voice", "video", "audio", "emoji", "attach", "sticker", "gif", "document")
REJECT_EXCLUDE = ("send", "end-to-end", "encrypted", "invite", "calendar", "window", "friend", "chats")


def _search_and_click_in_scope(scope_ctrl, target_labels: tuple[str, ...], exclude_terms: tuple[str, ...] = (), skip_ids: tuple[str, ...] = ()) -> tuple[bool, list[str]]:
    """Searches a specific UIA control scope for a matching button. Returns (clicked, discovered_names)."""
    discovered: list[str] = []
    exact_matches = []
    partial_matches = []
    labels_lower = tuple(lbl.lower() for lbl in target_labels)
    excl_lower = tuple(x.lower() for x in exclude_terms)

    for btn in _iter_buttons(scope_ctrl, skip_ids=skip_ids):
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
            return True, discovered

    partial_matches.sort(key=lambda item: len(item[1]))
    for btn, name, auto_id in partial_matches:
        print(f"[WhatsApp UIA] Matched button '{name}' (id='{auto_id}')")
        if _invoke_button(btn):
            return True, discovered

    return False, discovered


def _find_and_click_uia_button(
    hwnd: int,
    target_labels: tuple[str, ...],
    exclude_terms: tuple[str, ...] = (),
    prefer_main_panel: bool = False,
    allow_call_menu: bool = False,
) -> bool:
    """
    Reaches inside WhatsApp's WebView2 child HWND (Chrome_WidgetWin_0) as well as native WinUI3 HWND.
    When prefer_main_panel=True, focuses search inside id='main' (skipping sidebar id='side'/'pane-side')
    so chat header call/send buttons are found quickly without touching sidebar icons.
    """
    if not HAS_UIA:
        print("[WhatsApp UIA] uiautomation not installed.")
        return False

    try:
        with auto.UIAutomationInitializerInThread():
            all_discovered: list[str] = []
            for target_hwnd in _get_webview_handles(hwnd):
                root = auto.ControlFromHandle(target_hwnd)
                if not root:
                    continue

                if prefer_main_panel:
                    doc = _find_descendant_by_id(root, "RootWebArea", max_depth=12, max_nodes=80)
                    if doc:
                        main_panel = _find_descendant_by_id(doc, "main", skip_ids=("side", "pane-side"), max_depth=18, max_nodes=400)
                        if main_panel:
                            clicked, disc = _search_and_click_in_scope(main_panel, target_labels, exclude_terms)
                            all_discovered.extend(disc)
                            if clicked:
                                return True

                            # Handle WhatsApp Desktop unified "Call" dropdown button -> wa-popovers-bucket
                            if allow_call_menu:
                                menu_clicked, _ = _search_and_click_in_scope(
                                    main_panel,
                                    COMBINED_CALL_LABELS,
                                    exclude_terms=("end", "decline", "reject", "missed", "history", "tab", "link"),
                                )
                                if menu_clicked:
                                    time.sleep(0.6)
                                    popover = _find_descendant_by_id(doc, "wa-popovers-bucket", max_depth=14, max_nodes=250)
                                    scope = popover if popover else doc
                                    p_clicked, p_disc = _search_and_click_in_scope(scope, target_labels, exclude_terms, skip_ids=("side", "pane-side"))
                                    all_discovered.extend(p_disc)
                                    if p_clicked:
                                        return True

                        # Fallback inside WebView2 doc while still skipping the sidebar!
                        clicked, disc = _search_and_click_in_scope(doc, target_labels, exclude_terms, skip_ids=("side", "pane-side"))
                        all_discovered.extend(disc)
                        if clicked:
                            return True
                        continue

                # Native WinUI3 / floating call popup fallback
                clicked, disc = _search_and_click_in_scope(root, target_labels, exclude_terms, skip_ids=("side", "pane-side"))
                all_discovered.extend(disc)
                if clicked:
                    return True

            if all_discovered:
                unique_names = list(dict.fromkeys(all_discovered))[:30]
                print(f"[WhatsApp UIA] No match for {target_labels}. Visible buttons: {unique_names}")
            else:
                print(f"[WhatsApp UIA] No buttons exposed for hwnd={hwnd} (targets={target_labels}).")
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

        # 1. Preferred: click real Send button inside active chat panel via UI Automation
        if _find_and_click_uia_button(hwnd, SEND_BUTTON_LABELS, exclude_terms=SEND_EXCLUDE, prefer_main_panel=True):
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
    Initiates a WhatsApp voice or video call by navigating into the chat's WebView2 DOM
    (id='main'), finding the real Voice/Video call button (or unified Call menu popover),
    and clicking it via UI Automation. Never falsely reports success if the button isn't clicked.
    """
    resolved_name, resolved_phone = find_contact(name)
    if not resolved_phone:
        return f"Contact {name} not found in your Firebase contacts, sir."

    call_type = "Video" if video else "Voice"
    target_labels = VIDEO_CALL_LABELS if video else VOICE_CALL_LABELS
    excl = VIDEO_CALL_EXCLUDE if video else VOICE_CALL_EXCLUDE
    print(f"[WhatsApp] Initiating {call_type.lower()} call to {resolved_name} ({resolved_phone})...")

    try:
        webbrowser.open(f"whatsapp://send?phone={resolved_phone}")
        hwnd = _focus_whatsapp_main(wait_timeout=10.0)
        if not hwnd:
            return "WhatsApp window not found. Please make sure WhatsApp Desktop is installed and logged in, sir."

        # Retry UIA lookup across a short window while the WebView2 chat header finishes rendering
        deadline = time.time() + 6.5
        time.sleep(1.8)
        while time.time() < deadline:
            _bring_to_front(hwnd)
            if _find_and_click_uia_button(
                hwnd,
                target_labels,
                exclude_terms=excl,
                prefer_main_panel=True,
                allow_call_menu=True,
            ):
                return f"{call_type} call started with {resolved_name}, sir."
            time.sleep(1.0)

        return f"Opened chat with {resolved_name}, but I could not find the {call_type.lower()} call button inside WhatsApp, sir."
    except pyautogui.FailSafeException:
        return "WhatsApp call aborted by user, sir."
    except Exception as e:
        print(f"[WhatsApp] Call error: {e}")
        return f"Sorry sir, I could not start the {call_type.lower()} call. Error: {e}"


def reject_call() -> str:
    """
    Safely scans ALL windows in the WhatsApp process tree (including floating Voice/Video
    Call popup windows whose title does NOT contain 'WhatsApp', even if minimized),
    and clicks Decline / Reject / End call via UI Automation.
    Never presses Esc blindly in the main chat window (which only closes the chat).
    """
    wins = find_whatsapp_process_windows()
    if not wins:
        return "No active WhatsApp call window found, sir."

    # Prioritize floating call popup windows over the main "(1) WhatsApp" / "WhatsApp" chat window
    def _sort_key(item):
        _, title, _ = item
        tl = title.lower()
        is_call_title = any(k in tl for k in ("call", "ringing", "calling", "incoming"))
        is_main_wa = bool(re.fullmatch(r'(?:\(\d+\)\s*)?whatsapp', tl))
        return (0 if is_call_title else (2 if is_main_wa else 1), len(title))

    wins_sorted = sorted(wins, key=_sort_key)

    for hwnd, title, cls in wins_sorted:
        print(f"[WhatsApp] Checking window '{title}' (hwnd={hwnd}, cls={cls}) for Decline/End call button...")
        # Restore only if minimized so UIA can reach the call buttons cleanly
        if HAS_WIN32 and win32gui.IsIconic(hwnd):
            try:
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
                time.sleep(0.35)
            except Exception:
                pass
        if _find_and_click_uia_button(hwnd, REJECT_CALL_LABELS, exclude_terms=REJECT_EXCLUDE):
            return "Call declined and ended, sir."

    return "Could not find an active Decline or End Call button in WhatsApp right now, sir."


if __name__ == "__main__":
    print("WhatsApp Windows:", find_whatsapp_windows())
    print("Cached contacts count:", len(_load_contacts()))
