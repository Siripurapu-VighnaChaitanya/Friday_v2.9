import re
from urllib.parse import quote_plus

WEBSITE_MAP = {
    "youtube": ("YouTube", "https://www.youtube.com"),
    "google": ("Google", "https://www.google.com"),
    "facebook": ("Facebook", "https://www.facebook.com"),
    "instagram": ("Instagram", "https://www.instagram.com"),
    "twitter": ("Twitter / X", "https://x.com"),
    "x": ("X (Twitter)", "https://x.com"),
    "github": ("GitHub", "https://github.com"),
    "stackoverflow": ("Stack Overflow", "https://stackoverflow.com"),
    "stack overflow": ("Stack Overflow", "https://stackoverflow.com"),
    "gmail": ("Gmail", "https://mail.google.com"),
    "linkedin": ("LinkedIn", "https://www.linkedin.com"),
    "whatsapp": ("WhatsApp Web", "https://web.whatsapp.com"),
    "openai": ("OpenAI", "https://www.openai.com"),
    "chatgpt": ("ChatGPT", "https://chat.openai.com"),
    "vercel": ("Vercel", "https://vercel.com"),
    "render": ("Render", "https://render.com"),
    "reddit": ("Reddit", "https://www.reddit.com"),
    "amazon": ("Amazon", "https://www.amazon.in"),
    "netflix": ("Netflix", "https://www.netflix.com"),
    "spotify": ("Spotify", "https://open.spotify.com"),
    "wikipedia": ("Wikipedia", "https://www.wikipedia.org"),
    "leetcode": ("LeetCode", "https://leetcode.com"),
    "hackerrank": ("HackerRank", "https://www.hackerrank.com"),
    "geeksforgeeks": ("GeeksforGeeks", "https://www.geeksforgeeks.org"),
    "portfolio": ("Chaitanya's Portfolio", "https://chaitanya-portfolio-flame-chi.vercel.app/"),
    "chaitanya portfolio": ("Chaitanya's Portfolio", "https://chaitanya-portfolio-flame-chi.vercel.app/"),
    "chaitanya's portfolio": ("Chaitanya's Portfolio", "https://chaitanya-portfolio-flame-chi.vercel.app/"),
    "chaitanya github": ("Chaitanya's GitHub", "https://github.com/Siripurapu-VighnaChaitanya"),
    "chaitanya linkedin": ("Chaitanya's LinkedIn", "https://www.linkedin.com/in/vighna-chaitanya-siripurapu-64963a338/"),
}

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
    "వాట్సప్": "whatsapp",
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
    "व्हाट्स ऐप": "whatsapp",
    "चैटजीपीटी": "chatgpt",
    "चैट जीपीटी": "chatgpt",
    "ओपनएआई": "openai",
}

_STRIP_PREFIXES = (
    "open ", "launch ", "visit ", "go to ", "browse ", "show me ",
    "ఓపెన్ ", "తెరువు ", "खोलो ", "ओपन "
)

_STRIP_SUFFIXES = (
    " website", " site", " page", " app", " web",
    " open చేయి", " ఓపెన్ చేయి", " ఓపెన్ చెయ్", " తెరువు",
    " వెబ్‌సైట్", " వెబ్ సైట్", " వెబ్సైట్",
    " वेबसाइट", " वेब साईट", " वेब साइट",
    " खोलो", " खोल दो", " ओपन करो"
)


def _clean_site_query(raw: str) -> str:
    q = raw.lower().strip().strip(".!?,\"'")
    for zw in ("\u200c", "\u200d", "\u200b"):
        q = q.replace(zw, "")
    for prefix in _STRIP_PREFIXES:
        if q.startswith(prefix):
            q = q[len(prefix):].strip()
            break
    for prefix in ("the ", "a ", "my "):
        if q.startswith(prefix):
            q = q[len(prefix):].strip()
    for _ in range(2):
        for suffix in _STRIP_SUFFIXES:
            if q.endswith(suffix):
                q = q[:-len(suffix)].strip()
                break
    if q in LOCAL_WEBSITE_MAP:
        return LOCAL_WEBSITE_MAP[q]
    for local_name, eng_key in LOCAL_WEBSITE_MAP.items():
        if local_name in q:
            return eng_key
    return q


def resolve_website(raw_query: str) -> tuple[str, str]:
    """
    Safely resolves a spoken/typed site name or domain into (display_label, https_url).
    Never emits javascript:/data: or unsafe URIs.
    """
    cleaned = _clean_site_query(raw_query)
    if not cleaned:
        return "Google", "https://www.google.com"

    # Reject dangerous schemes outright
    if any(cleaned.startswith(bad) for bad in ("javascript:", "data:", "vbscript:", "file:")):
        return "Google", "https://www.google.com"

    # 1. Exact known site match
    if cleaned in WEBSITE_MAP:
        return WEBSITE_MAP[cleaned]

    # 2. Partial match on multi-word alias (e.g., "chaitanya's portfolio site")
    for key, val in WEBSITE_MAP.items():
        if key in cleaned and len(key) >= 4:
            return val

    # 3. Direct URL or domain with dot
    if cleaned.startswith(("http://", "https://")):
        label = cleaned.split("://", 1)[1].split("/", 1)[0]
        return label, cleaned

    if "." in cleaned and " " not in cleaned:
        safe_domain = re.sub(r'[^a-zA-Z0-9.\-_/=?&%]', '', cleaned)
        if safe_domain:
            label = safe_domain.split("/", 1)[0]
            return label, f"https://{safe_domain}"

    # 4. Treat spoken name as <name>.com
    slug = re.sub(r'[^a-z0-9]', '', cleaned)
    if not slug:
        return "Google", "https://www.google.com"

    label = cleaned.title()
    return label, f"https://www.{slug}.com"


def build_search_url(query: str) -> tuple[str, str]:
    """Builds a safe Google Search URL and display label."""
    q = query.strip()
    if not q:
        return "Google", "https://www.google.com"
    url = f"https://www.google.com/search?q={quote_plus(q)}"
    return f"Search: {q}", url


_CLOSE_STRIP_PREFIXES = (
    "close ", "shut ", "exit ",
    "క్లోజ్ ", "మూసేయి ", "बंद करो ", "बंद ", "क्लोज "
)


def parse_close_target(raw_query: str) -> tuple[str, str, str | None]:
    """
    Parses a close-tab/website request into (mode, display_label, target_url_or_None).
    mode is one of: 'all', 'last', 'match'.
    """
    q = raw_query.lower().strip().strip(".!?\"'")
    for zw in ("\u200c", "\u200d", "\u200b"):
        q = q.replace(zw, "")
    for prefix in _CLOSE_STRIP_PREFIXES:
        if q.startswith(prefix):
            q = q[len(prefix):].strip()
            break

    for filler in ("the ", "that ", "my ", "current ", "active "):
        if q.startswith(filler):
            q = q[len(filler):].strip()

    if q in ("all", "all tabs", "all websites", "all sites", "everything"):
        return "all", "all opened tabs", None

    if q in ("", "tab", "website", "site", "page", "last tab", "last website", "recent tab", "browser tab"):
        return "last", "the last opened tab", None

    # Remove trailing close verbs and 'tab'/'website' words before resolving site name
    for _ in range(2):
        for suffix in (
            " క్లోజ్ చేయి", " క్లోజ్ చెయ్", " మూసేయి", " బంద్ చేయి",
            " बंद करो", " बंद कर दो", " क्लोज करो", " बंद",
            " tab", " website", " site", " page", " వెబ్‌సైట్", " వెబ్ సైట్", " వెబ్సైట్", " वेबसाइट"
        ):
            if q.endswith(suffix):
                q = q[:-len(suffix)].strip()
                break

    if not q:
        return "last", "the last opened tab", None

    if q in LOCAL_WEBSITE_MAP:
        q = LOCAL_WEBSITE_MAP[q]
    label, url = resolve_website(q)
    return "match", label, url
