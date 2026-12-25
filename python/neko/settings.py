"""
NekojomHuB - settings.

App settings (theme, grid, launch, anti-afk, ...) are stored as plain JSON in
the user profile. A master-password flag is persisted here too, but the actual
account encryption key is managed by the Vault.
"""
import json
import os

from neko.config import SETTINGS_FILE, DEFAULT_SETTINGS, IS_WINDOWS, APP_NAME, log


def load_settings() -> dict:
    s = dict(DEFAULT_SETTINGS)
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as fh:
                s.update(json.load(fh))
    except Exception as e:
        log("Could not load settings:", e)
    return s


def save_settings(settings: dict):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as fh:
            json.dump(settings, fh, indent=2)
    except Exception as e:
        log("Could not save settings:", e)


def set_start_with_windows(enable: bool) -> bool:
    """Add/remove a startup shortcut (Windows only)."""
    if not IS_WINDOWS:
        return False
    try:
        import winshell
        from win32com.client import Dispatch
        startup = winshell.startup()
        link = os.path.join(startup, f"{APP_NAME}.lnk")
        if enable:
            target = os.path.abspath(os.path.join(
                os.path.dirname(__file__), "..", "NekojomHuB.pyw"))
            shell = Dispatch("WScript.Shell")
            shortcut = shell.CreateShortCut(link)
            shortcut.Targetpath = target
            shortcut.WorkingDirectory = os.path.dirname(target)
            shortcut.save()
        else:
            if os.path.exists(link):
                os.remove(link)
        return True
    except Exception as e:
        log("start-with-windows failed:", e)
        return False
