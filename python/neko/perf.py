"""
NekojomHuB - performance helpers.

Optional process helpers used by the Performance tab:
  * set CPU priority for running Roblox clients (Windows)
  * minimise every Roblox window
  * report total working-set (RAM) of Roblox processes

Optional dependency: psutil. If it is not installed the helpers report
that they are unavailable instead of crashing.
"""
import os
import sys

from neko.config import IS_WINDOWS, log

try:
    import psutil
    HAS_PSUTIL = True
except Exception:  # pragma: no cover
    HAS_PSUTIL = False

ROBLOX_PROCESS_NAMES = (
    "robloxplayerbeta.exe",
    "robloxccterminal.exe",
    "windows10universal.exe",
)


def _roblox_procs():
    if not HAS_PSUTIL:
        return []
    out = []
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            name = (p.info.get("name") or "").lower()
            if name in ROBLOX_PROCESS_NAMES or "roblox" in name:
                out.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return out


def roblox_memory_mb():
    """Total RAM (MB) used by Roblox processes, or None if unavailable."""
    if not HAS_PSUTIL:
        return None
    total = 0
    for p in _roblox_procs():
        try:
            total += p.info["memory_info"].rss
        except Exception:
            pass
    return total / (1024 * 1024)


def set_priority(level="normal"):
    """Set CPU priority of Roblox processes. Returns count changed."""
    if not IS_WINDOWS or not HAS_PSUTIL:
        return 0
    prio_map = {
        "low": psutil.BELOW_NORMAL_PRIORITY_CLASS,
        "normal": psutil.NORMAL_PRIORITY_CLASS,
        "high": psutil.HIGH_PRIORITY_CLASS,
    }
    prio = prio_map.get(level, psutil.NORMAL_PRIORITY_CLASS)
    changed = 0
    for p in _roblox_procs():
        try:
            p.nice(prio)
            changed += 1
        except Exception as e:
            log("set_priority failed:", e)
    return changed


def minimise_all():
    """Minimise all Roblox windows (Windows only). Returns count."""
    if not IS_WINDOWS:
        return 0
    try:
        import win32con
        import win32gui
        count = 0

        def cb(hwnd, _):
            nonlocal count
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd).lower()
                cls = win32gui.GetClassName(hwnd).lower()
                if "roblox" in title or "roblox" in cls:
                    win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)
                    count += 1
        win32gui.EnumWindows(cb, None)
        return count
    except Exception as e:
        log("minimise_all failed:", e)
        return 0


def close_all_roblox():
    """Terminate all running Roblox clients. Returns count closed."""
    closed = 0
    if HAS_PSUTIL:
        for p in _roblox_procs():
            try:
                p.terminate()
                closed += 1
            except Exception as e:
                log("terminate failed:", e)
        return closed
    if IS_WINDOWS:
        import subprocess
        for name in ROBLOX_PROCESS_NAMES:
            try:
                subprocess.run(["taskkill", "/IM", name, "/F"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=10)
                closed += 1
            except Exception:
                pass
    return closed


def roblox_cpu_percent(interval=None):
    """Total CPU % used by Roblox processes, or None if unavailable.

    Non-blocking by default (interval=None): psutil compares against the
    previous call, so this never stalls the UI thread. The first call for
    a process returns 0.0.
    """
    if not HAS_PSUTIL:
        return None
    total = 0.0
    procs = _roblox_procs()
    for p in procs:
        try:
            total += p.cpu_percent(interval=interval)
        except Exception:
            pass
    return total


def available():
    return HAS_PSUTIL
