# controllers/system_controller.py
import os
import subprocess
import re
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

def _get_volume_interface():
    """Helper to get the pycaw volume interface across pycaw 2024 and 2025+ APIs."""
    try:
        devices = AudioUtilities.GetSpeakers()
        if devices is None:
            return None
        if hasattr(devices, "EndpointVolume"):
            return devices.EndpointVolume
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return cast(interface, POINTER(IAudioEndpointVolume))
    except Exception as e:
        print(f"[System] Volume interface error: {e}")
        return None


def set_volume(percent: int) -> bool:
    """Sets system volume directly."""
    try:
        volume = _get_volume_interface()
        if volume:
            percent = max(0, min(100, int(percent)))
            volume.SetMasterVolumeLevelScalar(percent / 100.0, None)
            return True
    except Exception as e:
        print(f"[System] set_volume error: {e}")
    return False


def volume_up() -> bool:
    """Increase volume by 10%."""
    try:
        volume = _get_volume_interface()
        if volume:
            current = volume.GetMasterVolumeLevelScalar()
            volume.SetMasterVolumeLevelScalar(min(1.0, current + 0.1), None)
            return True
    except Exception as e:
        print(f"[System] volume_up error: {e}")
    return False


def volume_down() -> bool:
    """Decrease volume by 10%."""
    try:
        volume = _get_volume_interface()
        if volume:
            current = volume.GetMasterVolumeLevelScalar()
            volume.SetMasterVolumeLevelScalar(max(0.0, current - 0.1), None)
            return True
    except Exception as e:
        print(f"[System] volume_down error: {e}")
    return False


def get_current_volume():
    """Returns current volume as 0-100."""
    try:
        volume = _get_volume_interface()
        if volume:
            return int(round(volume.GetMasterVolumeLevelScalar() * 100))
    except Exception:
        pass
    return 50


# ================== NETWORK ==================
def _get_wifi_interface():
    try:
        output = subprocess.check_output(
            "netsh interface show interface",
            shell=True,
            text=True,
            errors="ignore",
        )
        for line in output.splitlines():
            if "Wi-Fi" in line or "Wireless" in line:
                match = re.search(r"\w+\s+\w+\s+\w+\s+(.*)", line)
                if match:
                    return match.group(1).strip()
    except Exception:
        pass
    return "Wi-Fi"


def wifi(on: bool = True) -> tuple[bool, str]:
    """Toggles Wi-Fi adapter via netsh and reports real success or Admin permission block."""
    interface = _get_wifi_interface()
    state = "enabled" if on else "disabled"
    try:
        res = subprocess.run(
            f'netsh interface set interface "{interface}" {state}',
            shell=True,
            capture_output=True,
            text=True,
            timeout=8,
        )
        if res.returncode == 0:
            return True, ""
        err = (res.stderr or res.stdout or "").strip()
        print(f"[System] netsh Wi-Fi failed (code={res.returncode}): {err}")
        return False, "Windows requires Administrator permission to turn Wi-Fi on or off, sir."
    except Exception as e:
        print(f"[System] Wi-Fi error: {e}")
        return False, "I could not change the Wi-Fi state right now, sir."

def bluetooth():
    os.system("start ms-settings:bluetooth")

def hotspot():
    os.system("start ms-settings:network-mobilehotspot")
