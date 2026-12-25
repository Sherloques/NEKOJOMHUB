"""
NekojomHuB - account store.

Mirrors the original hub's account manager: add by username/password or by
pasting cookies, organise into groups, attach aliases/notes, assign a game
per account, and persist everything encrypted on disk. Live status
(online / in game / offline, Robux, Premium) is fetched on demand.
"""
import json
import os
import re
import time
from dataclasses import dataclass, asdict
from typing import List, Optional

import requests

from neko.config import ACCOUNTS_FILE, BACKUP_DIR, log
from neko.crypto import Vault
from neko import config as C

COOKIE_RE = re.compile(r"""\.ROBLOSECURITY\s*[:=]\s*"?([^\s;"']+)""", re.IGNORECASE)


@dataclass
class Account:
    username: str = ""
    password: str = ""
    cookie: str = ""               # raw .ROBLOSECURITY value
    alias: str = ""
    group: str = ""
    note: str = ""
    place_id: str = ""             # preferred game place id
    user_id: str = ""              # Roblox user id (filled by status refresh)
    last_used: float = 0.0         # unix ts of last successful launch
    profile_pic: str = ""
    robux: int = 0
    premium: bool = False
    # runtime status (not persisted)
    status: str = "unknown"        # online / ingame / offline / error
    _last_status_check: float = 0.0

    @property
    def display(self) -> str:
        return self.alias or self.username or "(unnamed)"


class AccountStore:
    def __init__(self, vault: Optional[Vault] = None,
                 file_path: str = ACCOUNTS_FILE):
        self.vault = vault or Vault()
        self.file_path = file_path
        self.accounts: List[Account] = []

    # -- persistence ------------------------------------------------------
    def load(self, password: str = None):
        if not os.path.exists(self.file_path):
            self.accounts = []
            return
        try:
            with open(self.file_path, "rb") as fh:
                blob = fh.read()
            text = self.vault.decrypt(blob, password)
            data = json.loads(text)
            self.accounts = [Account(**a) for a in data]
        except Exception as e:
            log("Failed to load accounts:", e)
            self.accounts = []

    def save(self, password: str = None):
        # Automatic backup before overwriting.
        if os.path.exists(self.file_path):
            ts = time.strftime("%Y%m%d-%H%M%S")
            backup = os.path.join(BACKUP_DIR, f"accounts-{ts}.dat")
            try:
                import shutil
                shutil.copy(self.file_path, backup)
            except Exception:
                pass
        data = [asdict(a) for a in self.accounts]
        blob = self.vault.encrypt(json.dumps(data, ensure_ascii=False), password)
        with open(self.file_path, "wb") as fh:
            fh.write(blob)

    # -- mutations --------------------------------------------------------
    def add(self, acc: Account):
        self.accounts.append(acc)

    def remove(self, acc: Account):
        if acc in self.accounts:
            self.accounts.remove(acc)

    def find(self, username: str) -> Optional[Account]:
        u = username.lower()
        for a in self.accounts:
            if a.username.lower() == u or (a.alias and a.alias.lower() == u):
                return a
        return None

    # -- bulk import ------------------------------------------------------
    def import_text(self, text: str) -> int:
        """Import lines of `user:pass` or `.ROBLOSECURITY` cookies.

        Returns the number of accounts created/updated.
        """
        added = 0
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            cookie = ""
            m = COOKIE_RE.search(line)
            if m:
                cookie = m.group(1)
            user = ""
            pw = ""
            if ":" in line and not line.lower().startswith(".roblosecurity"):
                user, _, pw = line.partition(":")
                user = user.strip()
                pw = pw.strip()
            if not (cookie or user):
                continue
            acc = self.find(user) if user else None
            if acc is None:
                acc = Account()
                self.accounts.append(acc)
                added += 1
            if user:
                acc.username = user
            if pw:
                acc.password = pw
            if cookie:
                acc.cookie = cookie
        return added

    def export_text(self) -> str:
        out = []
        for a in self.accounts:
            if a.username and a.password:
                out.append(f"{a.username}:{a.password}")
            elif a.cookie:
                out.append(f".ROBLOSECURITY:{a.cookie}")
        return "\n".join(out)

    # -- live status ------------------------------------------------------
    def refresh_status(self, acc: Account, timeout: float = 5.0):
        if not acc.cookie:
            acc.status = "no-cookie"
            return
        try:
            s = requests.Session()
            s.cookies.set(".ROBLOSECURITY", acc.cookie, domain=".roblox.com")
            s.headers.update({"User-Agent": "NekojomHuB/1.0"})
            r = s.get("https://users.roblox.com/v1/users/authenticated",
                      timeout=timeout)
            if r.status_code != 200:
                acc.status = "signed-out"
                return
            acc.username = r.json().get("name", acc.username)
            # Presence
            uid = r.json().get("id")
            if uid:
                acc.user_id = str(uid)
            p = s.get(f"https://presence.roblox.com/v1/presence/users",
                      json={"userIds": [uid]}, timeout=timeout)
            if p.status_code == 200:
                states = p.json().get("userPresences", [])
                if states:
                    st = states[0].get("userPresenceType", 0)
                    # 0 none, 1 online, 2 in-game
                    acc.status = {0: "offline", 1: "online", 2: "ingame"}.get(st, "offline")
            # Economy: Robux balance
            try:
                e = s.get(f"https://economy.roblox.com/v1/users/{uid}/currency",
                          timeout=timeout)
                if e.status_code == 200:
                    acc.robux = int(e.json().get("robuxAmount", acc.robux) or 0)
            except Exception:
                pass
            # Premium membership
            try:
                pm = s.get(f"https://premiumfeatures.roblox.com/v1/users/{uid}/validate-membership",
                           timeout=timeout)
                if pm.status_code == 200:
                    acc.premium = bool(pm.json())
            except Exception:
                pass
        except Exception as e:
            acc.status = "error"
            log("status error for", acc.username, e)
        acc._last_status_check = time.time()


