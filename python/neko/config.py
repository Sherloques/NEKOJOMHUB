"""
NekojomHuB - configuration & paths.

Central place for branding, version, and the on-disk locations used by the
app. Everything the original "MultiHub" kept inside the user profile
(accounts, settings, backups, the machine key) is mirrored here.
"""
import os
import sys

APP_NAME = "NekojomHuB"
APP_VERSION = "1.0.0"
APP_AUTHOR = "NekojomHuB contributors"
GITHUB = "https://github.com/NekojomHuB/NekojomHuB"

# Platform flag. Roblox window management + the roblox-player:// protocol
# only exist on Windows; other platforms run in a limited "preview" mode.
IS_WINDOWS = os.name == "nt"

# ---------------------------------------------------------------------------
# Data directory (per user). Mirrors the original which installs into the
# Windows user profile.
# ---------------------------------------------------------------------------
if IS_WINDOWS:
    _base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~"))
    DATA_DIR = os.path.join(_base, APP_NAME)
else:
    DATA_DIR = os.path.expanduser(os.path.join("~", "." + APP_NAME.lower()))

os.makedirs(DATA_DIR, exist_ok=True)

ACCOUNTS_FILE = os.path.join(DATA_DIR, "accounts.dat")
KEY_FILE = os.path.join(DATA_DIR, "neko.key")
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
MACRO_DIR = os.path.join(DATA_DIR, "macros")
os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(MACRO_DIR, exist_ok=True)

# Roblox endpoints used by the launcher.
AUTH_TICKET_URL = "https://auth.roblox.com/v1/authentication-ticket"
ROBLOX_GAMES_URL = "https://www.roblox.com/games"

# Default grid / launch settings.
DEFAULT_SETTINGS = {
    "theme": "dark",
    "grid_rows": 2,
    "grid_cols": 2,
    "scale": 100,          # percent
    "gap": 4,              # pixels
    "margin": 0,           # pixels
    "always_on_top": False,
    "borderless": False,
    "launch_delay_ms": 800,
    "max_windows": 0,      # 0 = unlimited
    "auto_close_previous": False,
    "use_master_password": False,
    "antiafk_enabled": False,
    "antiafk_interval_s": 30,
    "antiafk_mode": "mouse",  # "mouse" or "key"
    "start_with_windows": False,
    "beta_auto_relaunch": False,
    "beta_arrange_on_change": False,
    "beta_fps_cap": "Off",
    "beta_watch_interval_s": 30,
}


def log(*args):
    """Lightweight logger that also prints (kept simple, no external deps)."""
    try:
        msg = " ".join(str(a) for a in args)
        print(f"[NekojomHuB] {msg}", file=sys.stderr)
    except Exception:
        pass
