import requests
from urllib.parse import quote


def get_coordinates(location_name: str):
    """
    Uses OpenStreetMap's Nominatim Geocoding API to resolve coordinates.
    """
    headers = {
        'User-Agent': 'FridayAI-WebAssistant/2.9 (https://github.com/Siripurapu-VighnaChaitanya)'
    }

    url = f"https://nominatim.openstreetmap.org/search?q={quote(location_name)}&format=json&limit=1"

    try:
        response = requests.get(url, headers=headers, timeout=6)
        if response.status_code == 200:
            data = response.json()
            if data:
                lat = data[0]['lat']
                lon = data[0]['lon']
                display = data[0].get('display_name', location_name).split(',')[0]
                return (lon, lat), f"I have located {display}."
            return None, f"I couldn't locate {location_name}, sir."
        return None, "There was an error communicating with the mapping service, sir."
    except Exception as e:
        print(f"Nominatim Error: {e}")
        return None, "There was an error reaching the mapping server, sir."


def locate_place(location_name: str) -> dict:
    """
    Resolves coordinates and returns clean spoken text plus a clickable map URL
    (so TTS never reads raw URLs aloud).
    """
    clean_loc = (location_name or "").strip()
    if not clean_loc:
        return {"text": "Please tell me which location you would like to find, sir."}

    coords, msg = get_coordinates(clean_loc)
    if coords:
        lon, lat = coords
        map_url = f"https://www.google.com/maps/search/?api=1&query={lat},{lon}"
        return {
            "text": f"{msg} You can open the map link on your screen, sir.",
            "action": {
                "type": "open_url",
                "label": f"Open {clean_loc.title()} on Google Maps",
                "url": map_url,
                "auto_open": False
            }
        }
    return {"text": msg}


def open_map(location_name: str) -> str:
    """Backward-compatible string helper."""
    return locate_place(location_name)["text"]
