"""
NekojomHuB - presets.

A preset is a snapshot of the whole setup: accounts (encrypted with the
same vault), settings and layout. Save the current setup under a name and
restore it later with one click, or auto-apply one at startup.

Preset files live in DATA_DIR/presets and are encrypted blobs (they may
contain cookies), so never share them.
"""
import json
import os
import time
from dataclasses import asdict

from neko.config import DATA_DIR, log
from neko.crypto import Vault

PRESET_DIR = os.path.join(DATA_DIR, "presets")
os.makedirs(PRESET_DIR, exist_ok=True)


def _path(name):
    safe = "".join(c for c in name if c.isalnum() or c in "-_ ").strip()
    return os.path.join(PRESET_DIR, f"{safe or 'preset'}.neko")


class PresetManager:
    def __init__(self, vault=None):
        self.vault = vault or Vault()

    def list_presets(self):
        if not os.path.isdir(PRESET_DIR):
            return []
        return sorted(f[:-5] for f in os.listdir(PRESET_DIR) if f.endswith(".neko"))

    def save(self, name, accounts, settings, password=None):
        data = {
            "name": name,
            "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            "version": 1,
            "accounts": [asdict(a) for a in accounts],
            "settings": settings,
        }
        blob = self.vault.encrypt(json.dumps(data, ensure_ascii=False), password)
        path = _path(name)
        with open(path, "wb") as fh:
            fh.write(blob)
        return path

    def load(self, name, password=None):
        path = _path(name)
        if not os.path.exists(path):
            log("preset not found:", name)
            return None
        with open(path, "rb") as fh:
            blob = fh.read()
        try:
            return json.loads(self.vault.decrypt(blob, password))
        except Exception as e:
            log("failed to load preset:", e)
            return None

    def delete(self, name):
        path = _path(name)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
