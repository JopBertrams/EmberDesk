"""Small, local settings file and optional Windows startup registration."""
import json
import os
from pathlib import Path
import subprocess
import sys

DATA = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "EmberDesk"
SETTINGS = DATA / "settings.json"


def load():
    try:
        data = json.loads(SETTINGS.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(data):
    DATA.mkdir(parents=True, exist_ok=True)
    temp = SETTINGS.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temp.replace(SETTINGS)


def startup_enabled():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            winreg.QueryValueEx(key, "EmberDesk")
        return True
    except OSError:
        return False


def set_startup(enabled):
    if sys.platform != "win32":
        return
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            if getattr(sys, "frozen", False):
                args = [sys.executable, "--hidden"]
            else:
                pythonw = Path(sys.executable).with_name("pythonw.exe")
                args = [str(pythonw if pythonw.exists() else sys.executable), str(Path(__file__).resolve().parents[1] / "main.py"), "--hidden"]
            winreg.SetValueEx(key, "EmberDesk", 0, winreg.REG_SZ, subprocess.list2cmdline(args))
        else:
            try:
                winreg.DeleteValue(key, "EmberDesk")
            except FileNotFoundError:
                pass
