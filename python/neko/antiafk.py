"""
NekojomHuB - anti-AFK.

Roblox kicks idle players. This periodically injects a tiny, harmless input
(a 1px mouse wiggle or a momentary key tap) to reset the idle timer without
interrupting auto-farm / auto-hatch. Uses pynput when present.
"""
import threading
import time

try:
    from pynput.mouse import Controller as MouseController
    from pynput.keyboard import Controller as KeyController, Key
    HAS_PYNPUT = True
except Exception:  # pragma: no cover
    HAS_PYNPUT = False

from neko.config import log


class AntiAFK:
    def __init__(self):
        self.running = False
        self.interval = 30
        self.mode = "mouse"   # "mouse" or "key"
        self._thread = None
        self._stop = threading.Event()
        self._mc = None
        self._kc = None

    def start(self):
        if not HAS_PYNPUT or self.running:
            return False
        self._mc = MouseController()
        self._kc = KeyController()
        self.running = True
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self.running = False
        self._stop.set()

    def _loop(self):
        while self.running and not self._stop.is_set():
            if self._stop.wait(self.interval):
                break
            if not self.running:
                break
            try:
                if self.mode == "mouse":
                    x, y = self._mc.position
                    self._mc.move(1, 0)
                    self._mc.move(-1, 0)
                else:
                    self._kc.press(Key.shift)
                    self._kc.release(Key.shift)
            except Exception as e:
                log("antiafk input error:", e)

    def is_available(self):
        return HAS_PYNPUT


def available() -> bool:
    return HAS_PYNPUT
