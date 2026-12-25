"""
NekojomHuB - window layout manager.

Arranges the running Roblox clients into a tidy grid (or custom rows/cols),
optionally scales them, adds gaps/margins, pins them always-on-top and can
make them borderless. This talks directly to the Win32 window manager and
therefore only does real work on Windows; elsewhere it reports that it is
unavailable so the UI can show a friendly note.
"""
import sys

try:
    import win32gui
    import win32con
    import win32api
    HAS_WIN32 = True
except Exception:  # pragma: no cover - non-Windows
    HAS_WIN32 = False

from neko.config import log

ROBLOX_CLASSES = ("Roblox", "WINDOWSCLIENT", "RobloxPlayerBeta", "Qt5152QWindowIcon")
ROBLOX_TITLE_HINTS = ("roblox",)


def find_roblox_windows():
    """Return a list of (hwnd, title) for visible Roblox client windows."""
    if not HAS_WIN32:
        return []
    results = []

    def cb(hwnd, _):
        if not win32gui.IsWindowVisible(hwnd):
            return
        title = win32gui.GetWindowText(hwnd)
        cls = win32gui.GetClassName(hwnd)
        if any(c.lower() in cls.lower() for c in ROBLOX_CLASSES) or \
           any(h in title.lower() for h in ROBLOX_TITLE_HINTS):
            results.append((hwnd, title))
    win32gui.EnumWindows(cb, None)
    return results


def _monitor_rect():
    if HAS_WIN32:
        w = win32api.GetSystemMetrics(win32con.SM_CXSCREEN)
        h = win32api.GetSystemMetrics(win32con.SM_CYSCREEN)
        return 0, 0, w, h
    return 0, 0, 1920, 1080


def arrange_grid(rows=2, cols=2, scale=100, gap=4, margin=0,
                 always_on_top=False, borderless=False):
    """Tile all Roblox windows into a rows x cols grid."""
    wins = find_roblox_windows()
    if not wins:
        log("arrange_grid: no Roblox windows found")
        return 0
    rows = max(1, rows)
    cols = max(1, cols)
    mx, my, mw, mh = _monitor_rect()
    cell_w = (mw - 2 * margin - (cols - 1) * gap) // cols
    cell_h = (mh - 2 * margin - (rows - 1) * gap) // rows
    scale = max(20, min(100, scale)) / 100.0
    used = 0
    for i, (hwnd, _title) in enumerate(wins):
        if i >= rows * cols:
            break
        r, c = divmod(i, cols)
        x = mx + margin + c * (cell_w + gap)
        y = my + margin + r * (cell_h + gap)
        w = int(cell_w * scale)
        h = int(cell_h * scale)
        if borderless:
            set_borderless(hwnd, True)
        if always_on_top:
            set_always_on_top(hwnd, True)
        if HAS_WIN32:
            flags = win32con.SWP_NOZORDER if not always_on_top else 0
            win32gui.SetWindowPos(hwnd, win32con.HWND_TOPMOST if always_on_top
                                  else win32con.HWND_NOTOPMOST,
                                  x, y, w, h, win32con.SWP_SHOWWINDOW | flags)
        used += 1
    return used


def set_always_on_top(hwnd, on: bool):
    if not HAS_WIN32:
        return
    win32gui.SetWindowPos(hwnd,
                          win32con.HWND_TOPMOST if on else win32con.HWND_NOTOPMOST,
                          0, 0, 0, 0,
                          win32con.SWP_NOMOVE | win32con.SWP_NOSIZE)


def set_borderless(hwnd, on: bool):
    if not HAS_WIN32:
        return
    style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
    if on:
        new = style & ~(win32con.WS_CAPTION | win32con.WS_THICKFRAME)
        new |= win32con.WS_POPUP
    else:
        new = style | win32con.WS_CAPTION | win32con.WS_THICKFRAME
        new &= ~win32con.WS_POPUP
    win32gui.SetWindowLong(hwnd, win32con.GWL_STYLE, new)
    win32gui.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                          win32con.SWP_NOMOVE | win32con.SWP_NOSIZE
                          | win32con.SWP_FRAMECHANGED)


def available() -> bool:
    return HAS_WIN32
