"""
NekojomHuB - macro recorder / player.

Records mouse and keyboard events (with timing) and replays them, similar to
the "tiny task" style macro in the original hub. Uses pynput when available;
reports unavailable otherwise so the UI can disable the controls.
"""
import json
import os
import threading
import time

try:
    from pynput import mouse, keyboard
    HAS_PYNPUT = True
except Exception:  # pragma: no cover
    HAS_PYNPUT = False

from neko.config import MACRO_DIR, log


class MacroRecorder:
    def __init__(self):
        self.events = []
        self.recording = False
        self._mouse = None
        self._kb = None
        self._start = 0.0

    def start(self):
        if not HAS_PYNPUT or self.recording:
            return False
        self.events = []
        self._start = time.time()
        self.recording = True
        self._mouse = mouse.Listener(on_click=self._on_click, on_move=self._on_move)
        self._kb = keyboard.Listener(on_press=self._on_press, on_release=self._on_release)
        self._mouse.start()
        self._kb.start()
        return True

    def stop(self):
        if not self.recording:
            return
        self.recording = False
        if self._mouse:
            self._mouse.stop()
        if self._kb:
            self._kb.stop()

    def _now(self):
        return time.time() - self._start

    def _on_click(self, x, y, button, pressed):
        self.events.append({"t": self._now(), "type": "click",
                            "x": x, "y": y, "button": str(button), "pressed": pressed})

    def _on_move(self, x, y):
        # Throttle move events to keep files small.
        if self.events and self.events[-1].get("type") == "move" \
           and (time.time() - self._start) - self.events[-1]["t"] < 0.05:
            return
        self.events.append({"t": self._now(), "type": "move", "x": x, "y": y})

    def _on_press(self, key):
        self.events.append({"t": self._now(), "type": "key_down", "key": str(key)})

    def _on_release(self, key):
        self.events.append({"t": self._now(), "type": "key_up", "key": str(key)})

    def save(self, name: str):
        path = os.path.join(MACRO_DIR, f"{name}.json")
        with open(path, "w") as fh:
            json.dump(self.events, fh)
        return path

    @staticmethod
    def list_macros():
        if not os.path.isdir(MACRO_DIR):
            return []
        return [f[:-5] for f in os.listdir(MACRO_DIR) if f.endswith(".json")]


class MacroPlayer:
    def __init__(self):
        self._thread = None
        self._stop = threading.Event()

    def play(self, name: str, repeat: int = 1):
        if not HAS_PYNPUT:
            return False
        path = os.path.join(MACRO_DIR, f"{name}.json")
        if not os.path.exists(path):
            return False
        with open(path) as fh:
            events = json.load(fh)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, args=(events, repeat),
                                       daemon=True)
        self._thread.start()
        return True

    def _run(self, events, repeat):
        mc = mouse.Controller()
        kc = keyboard.Controller()
        for _ in range(max(1, repeat)):
            if self._stop.is_set():
                break
            last = 0.0
            for ev in events:
                if self._stop.is_set():
                    break
                wait = ev["t"] - last
                if wait > 0:
                    time.sleep(wait)
                last = ev["t"]
                try:
                    self._apply(mc, kc, ev)
                except Exception as e:
                    log("macro event error:", e)

    @staticmethod
    def _apply(mc, kc, ev):
        t = ev["type"]
        if t == "move":
            mc.position = (ev["x"], ev["y"])
        elif t == "click":
            mc.position = (ev["x"], ev["y"])
            btn = mouse.Button.left if "left" in ev["button"] else mouse.Button.right
            if ev["pressed"]:
                mc.press(btn)
            else:
                mc.release(btn)
        elif t == "key_down":
            kc.press(ev["key"])
        elif t == "key_up":
            kc.release(ev["key"])

    def stop(self):
        self._stop.set()


def available() -> bool:
    return HAS_PYNPUT
