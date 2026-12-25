"""
NekojomHuB - main window (modern, lightweight UI).

Design goals: modern look, low RAM, no UI lag.
  * Lazy pages: only the Home page is built at startup; every other page
    is constructed the first time it is opened.
  * One Listbox renders the whole account list (no per-account widgets);
    rows are updated in place instead of being rebuilt.
  * All slow work (status checks, launching, server fetch, CPU/RAM
    sampling) runs on background threads and reports back through a
    queue that the UI drains 5x/second - the Tk loop never blocks.
  * Search, layout preview and stats are debounced/non-blocking.

Backend systems are unchanged: encrypted vault, roblox-player launching
with auth tickets, window grid arranging, performance tools, anti-AFK,
macro recorder, presets and master password. Windows is required for
actual launching / window arranging.
"""
import os
import queue
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, simpledialog
from tkinter.font import Font as TkFont

try:  # Pillow: used only to render Roblox avatar headshots (optional)
    from PIL import Image as PILImage, ImageTk as PILImageTk
except Exception:  # pragma: no cover
    PILImage = PILImageTk = None

from neko import config as C
from neko import antiafk as antiafk_mod
from neko import launcher, macro as macro_mod, perf, windowmgr
from neko.accounts import Account, AccountStore, COOKIE_RE
from neko.config import log
from neko.presets import PresetManager
from neko.settings import load_settings, save_settings, set_start_with_windows

THEMES = {
    "dark": {
        "bg": "#0a0a0c", "rail": "#0e0e11", "panel": "#131316",
        "card": "#1a1a1f", "card2": "#232329", "entry": "#0c0c0f",
        "fg": "#f5f5f7", "muted": "#9c9ca6", "accent": "#e11d2e",
        "accent2": "#ff5a3c", "danger": "#ff6b74", "border": "#2a2a33",
        "green": "#34d399", "amber": "#fbbf24",
    },
    "light": {
        "bg": "#f5f1f1", "rail": "#ede7e7", "panel": "#ffffff",
        "card": "#ffffff", "card2": "#f6eaea", "entry": "#ffffff",
        "fg": "#17171c", "muted": "#6e6e78", "accent": "#d31027",
        "accent2": "#ff5a3c", "danger": "#d31027", "border": "#e4d7d7",
        "green": "#059669", "amber": "#b45309",
    },
}

STATUS_TEXT = {
    "ingame": "In game", "online": "Online", "offline": "Offline",
    "signed-out": "Signed out", "no-cookie": "No cookie",
    "error": "Error", "unknown": "Unknown",
}
STATUS_COLOR_DARK = {
    "ingame": "#34d399", "online": "#60a5fa", "offline": "#9aa3b8",
    "signed-out": "#fb7185", "no-cookie": "#fbbf24", "error": "#fb7185",
    "unknown": "#9aa3b8",
}
STATUS_DOT = {"ingame": "●", "online": "●", "offline": "○",
              "signed-out": "✕", "no-cookie": "?", "error": "!", "unknown": "○"}

# (label, icon) - page index order
NAV = [("Home", "⌂"), ("Launch", "🚀"), ("Servers", "▦"), ("Layout", "▤"),
       ("Monitor", "◉"), ("Presets", "💾"), ("Perf", "⚡"), ("Beta", "🧪"),
       ("Settings", "⚙"), ("Help", "?"), ("Macro", "●")]


def _rr_points(x0, y0, x1, y1, r):
    """Polygon points for a rounded rectangle (for Canvas drawing)."""
    import math
    r = max(0.0, min(r, (x1 - x0) / 2.0, (y1 - y0) / 2.0))
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
               (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, start in corners:
        for i in range(5):
            ang = math.radians(start + i * 22.5)
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts


class RoundedButton(tk.Canvas):
    """Flat button with rounded corners, drawn on a single Canvas widget.

    API-compatible with the parts of tk.Button this app uses:
    pack/grid, configure(bg=, fg=, activebackground=, activeforeground=,
    text=, font=), winfo geometry and mouse bindings.
    """

    def __init__(self, parent, text, command=None, kind="dark", font=None,
                 padx=10, pady=6, anchor="center", **kw):
        self._text = str(text)
        self._command = command
        self._kind = kind
        self._font = font
        self._padx = padx
        self._pady = pady
        self._anchor = anchor
        self._hover = False
        self._pressed = False
        self._nav_active = False
        self._bgc = "#2a2a33"
        self._fgc = "#ffffff"
        self._abgc = self._bgc
        self._last_w = self._last_h = -1
        lines = self._text.split("\n") if self._text else [""]
        if font is not None:
            try:
                tw = max([font.measure(t) for t in lines] or [0])
                th = font.metrics("linespace") * len(lines)
            except Exception:
                tw, th = 80, 20
        else:
            tw, th = 80, 20
        self._req_w = int(tw + padx * 2)
        self._req_h = int(th + pady * 2)
        try:
            self._corner_bg = parent.cget("bg")
        except Exception:
            self._corner_bg = "#131316"
        super().__init__(parent, width=self._req_w, height=self._req_h,
                         highlightthickness=0, bd=0, cursor="hand2", takefocus=0,
                         bg=self._corner_bg)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", self._on_configure)
        self._draw()

    # -- drawing -----------------------------------------------------------
    def _draw(self):
        try:
            w = self.winfo_width()
            h = self.winfo_height()
        except Exception:
            return
        if w < 10 or h < 10:
            w, h = self._req_w, self._req_h
        self._last_w, self._last_h = w, h
        try:
            self.delete("all")
            fill = self._abgc if (self._hover or self._pressed) else self._bgc
            r = min(14, h // 2)
            self.create_polygon(_rr_points(1, 1, w - 1, h - 1, r),
                                fill=fill, outline=fill, width=1)
            lines = self._text.split("\n") if self._text else [""]
            lh = 18
            if self._font is not None:
                try:
                    lh = self._font.metrics("linespace")
                except Exception:
                    pass
            y0 = (h - lh * len(lines)) / 2.0 + lh / 2.0
            for i, line in enumerate(lines):
                if self._anchor == "w":
                    x, anch = self._padx + 2, "w"
                elif self._anchor == "e":
                    x, anch = w - self._padx - 2, "e"
                else:
                    x, anch = w / 2.0, "center"
                self.create_text(x, y0 + i * lh, text=line, fill=self._fgc,
                                 font=self._font, anchor=anch)
        except Exception:
            pass

    # -- events ------------------------------------------------------------
    def _on_enter(self, e):
        self._hover = True
        self._draw()

    def _on_leave(self, e):
        self._hover = False
        self._pressed = False
        self._draw()

    def _on_press(self, e):
        self._pressed = True
        self._draw()
        return "break"

    def _on_release(self, e):
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            if self._command:
                self._command()
        return "break"

    def _on_configure(self, e):
        if e.widget is self and (e.width != self._last_w or e.height != self._last_h):
            self._draw()

    # -- tk.Button-compatible configure -------------------------------------
    def configure(self, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw.update(cnf)
        if "bg" in kw:
            self._bgc = kw.pop("bg")
        if "fg" in kw:
            self._fgc = kw.pop("fg")
        if "activebackground" in kw:
            self._abgc = kw.pop("activebackground")
        kw.pop("activeforeground", None)
        if "text" in kw:
            self._text = str(kw.pop("text"))
        if "font" in kw:
            self._font = kw.pop("font")
        passthrough = {k: v for k, v in kw.items()
                       if k in ("takefocus", "width", "height")}
        if passthrough:
            try:
                super().configure(**passthrough)
            except Exception:
                pass
        self._draw()
        return ""

    def set_corner_bg(self, color):
        """Background shown in the rounded corners (must match the surface
        the button sits on, e.g. rail/panel/card, so corners blend in)."""
        self._corner_bg = color
        try:
            super().configure(bg=color)
        except Exception:
            pass
        self._draw()


def used_short(acc):
    if not acc.last_used:
        return "never"
    s = max(0, int(time.time() - acc.last_used))
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{s // 60}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


def used_rel(acc):
    if not acc.last_used:
        return "never launched"
    s = max(0, int(time.time() - acc.last_used))
    if s < 60:
        return "used just now"
    if s < 3600:
        return f"used {s // 60} min ago"
    if s < 86400:
        return f"used {s // 3600} h ago"
    return f"used {s // 86400} d ago"


class NekojomHuBApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{C.APP_NAME} v{C.APP_VERSION}")
        self.geometry("1180x720")
        self.minsize(920, 560)

        # shared fonts (created once, reused by every widget)
        self.f_font = TkFont(family="Segoe UI", size=10)
        self.f_bold = TkFont(family="Segoe UI", size=10, weight="bold")
        self.f_title = TkFont(family="Segoe UI", size=16, weight="bold")
        self.f_big = TkFont(family="Segoe UI", size=13, weight="bold")
        self.f_small = TkFont(family="Segoe UI", size=8)
        self.f_logo = TkFont(family="Segoe UI", size=18)
        self.f_mono = TkFont(family="Consolas", size=9)

        self.theme_name = "dark"
        self.t = THEMES["dark"]
        self._reg_frames, self._reg_labels, self._reg_btns = [], [], []
        self._reg_entries, self._reg_texts, self._reg_checks = [], [], []
        self._reg_canvas, self._reg_options, self._reg_lists = [], [], []

        self.settings = load_settings()
        self.store = AccountStore()
        self.presets = PresetManager()
        self.antiafk = antiafk_mod.AntiAFK()
        self.recorder = macro_mod.MacroRecorder()
        self.player = macro_mod.MacroPlayer()
        self.master_password = None

        # lightweight UI state
        self._events = queue.Queue()
        self._sampling = False
        self._selected_ids = set()
        self._visible = []
        self._id_to_index = {}
        self._acc_by_id = {}
        self._acc_first = 0          # first visible row of the card canvas
        self._row_h = 58
        self._row_gap = 6
        self._row_pad = 2
        self._avatar_cache = {}      # user_id -> PhotoImage
        self._avatar_pending = set()
        self._avatar_tried = set()
        self._servers_data = []
        self._pages = [None] * len(NAV)
        self._current = 0
        self._debounce = {}
        self._last_running = 0
        self._last_win_count = 0
        self._launched = []
        self._launched_expected = 0
        self._last_watch_launch = 0.0
        self._multi_text = None

        if self.settings.get("use_master_password"):
            pw = simpledialog.askstring(
                f"{C.APP_NAME} — Master password",
                "Enter your master password to decrypt your accounts:",
                show="*", parent=self)
            if pw is None:
                self.destroy()
                return
            self.master_password = pw

        self.store.load(password=self.master_password)
        self._acc_by_id = {id(a): a for a in self.store.accounts}
        self.theme_name = self.settings.get("theme", "dark")
        if self.theme_name not in THEMES:
            self.theme_name = "dark"
        self.t = THEMES[self.theme_name]

        self._make_vars()
        self._build_chrome()
        self._build_home_lazy()
        self.apply_theme(self.theme_name)
        self.refresh_tree()
        self.show_page(0)

        startup_preset = self.settings.get("startup_preset", "")
        if startup_preset:
            self._apply_preset(startup_preset, silent=True)

        self.bind("<Control-f>", lambda e: self.search_entry.focus_set())
        self.bind("<Control-o>", lambda e: self.show_import())
        self.bind("<Control-l>", lambda e: self.launch_selected())
        self.bind("<F5>", lambda e: self.refresh_all_status())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(250, self._poll_events)
        self.after(600, self._tick)
        self.set_status(f"{C.APP_NAME} ready — {len(self.store.accounts)} account(s) loaded.")

    # ------------------------------------------------------------ widget kit
    def _frame(self, parent, key="panel", **kw):
        w = tk.Frame(parent, bg=self.t[key], **kw)
        self._reg_frames.append((w, key))
        return w

    def _label(self, parent, text="", kind="fg", bgkey="panel", **kw):
        fgmap = {"fg": self.t["fg"], "muted": self.t["muted"],
                 "accent": self.t["accent"], "accent2": self.t["accent2"],
                 "green": self.t["green"], "amber": self.t["amber"],
                 "danger": self.t["danger"]}
        fonts = {"bold": self.f_bold, "title": self.f_title, "big": self.f_big,
                 "small": self.f_small, "logo": self.f_logo}
        kw.setdefault("font", fonts.get(kind, self.f_font))
        w = tk.Label(parent, text=text, bg=self.t[bgkey],
                     fg=fgmap.get(kind, self.t["fg"]), **kw)
        self._reg_labels.append((w, kind, bgkey))
        return w

    def _btn_colors(self, kind, b):
        t = self.t
        if kind in ("accent", "launch"):
            return t["accent"], "#ffffff", t["accent2"]
        if kind == "danger":
            return t["card2"], t["danger"], t["card"]
        if kind == "ghost":
            return t["panel"], t["muted"], t["card2"]
        if kind == "rail":
            if getattr(b, "_nav_active", False):
                return t["accent"], "#ffffff", t["accent2"]
            return t["rail"], t["muted"], t["card"]
        return t["card2"], t["fg"], t["card"]  # dark

    def _btn(self, parent, text, kind, command, **kw):
        font = kw.pop("font", self.f_bold if kind in ("accent", "launch") else self.f_font)
        padx = kw.pop("padx", 10)
        pady = kw.pop("pady", 6)
        anchor = kw.pop("anchor", "center")
        b = RoundedButton(parent, text, command, kind=kind, font=font,
                          padx=padx, pady=pady, anchor=anchor)
        b._nav_active = False
        bg, fg, abg = self._btn_colors(kind, b)
        b.configure(bg=bg, fg=fg, activebackground=abg, activeforeground=fg)
        self._reg_btns.append((b, kind))
        return b

    def _entry(self, parent, var, width=20, show="", **kw):
        e = tk.Entry(parent, textvariable=var, width=width, show=show,
                     bg=self.t["entry"], fg=self.t["fg"],
                     insertbackground=self.t["fg"], relief="flat",
                     highlightthickness=1, highlightbackground=self.t["border"],
                     highlightcolor=self.t["accent"], font=self.f_font, **kw)
        self._reg_entries.append(e)
        return e

    def _spin(self, parent, label, var, bgkey="card", frm=0, to=10000):
        row = self._frame(parent, bgkey)
        row.pack(fill="x", padx=12, pady=3)
        self._label(row, label, "fg", bgkey).pack(side="left")
        sp = tk.Spinbox(row, from_=frm, to=to, textvariable=var, width=12,
                        bg=self.t["entry"], fg=self.t["fg"],
                        buttonbackground=self.t["card2"], relief="flat",
                        highlightthickness=1, highlightbackground=self.t["border"],
                        font=self.f_font, increment=1)
        sp.pack(side="left", padx=8)
        self._reg_entries.append(sp)
        return sp

    def _opt(self, parent, var, values, width=14, bgkey="card"):
        om = tk.OptionMenu(parent, var, *values)
        om.configure(bg=self.t["card2"], fg=self.t["fg"], activebackground=self.t["accent"],
                     activeforeground="#ffffff", relief="flat", bd=0,
                     highlightthickness=1, highlightbackground=self.t["border"],
                     font=self.f_font, width=width)
        m = om["menu"]
        m.configure(bg=self.t["card2"], fg=self.t["fg"],
                    activebackground=self.t["accent"], activeforeground="#ffffff",
                    bd=0, relief="flat", font=self.f_font)
        self._reg_options.append((om, m, bgkey))
        return om

    def _check(self, parent, text, var, bgkey="panel", command=None, **kw):
        c = tk.Checkbutton(parent, text=text, variable=var, command=command,
                           bg=self.t[bgkey], fg=self.t["fg"],
                           selectcolor=self.t["entry"],
                           activebackground=self.t[bgkey],
                           activeforeground=self.t["fg"],
                           highlightthickness=0, bd=0, font=self.f_font, **kw)
        self._reg_checks.append((c, bgkey))
        return c

    def _text(self, parent, **kw):
        kw.setdefault("bg", self.t["entry"])
        kw.setdefault("fg", self.t["fg"])
        kw.setdefault("font", self.f_mono)
        w = tk.Text(parent, relief="flat", highlightthickness=1,
                    highlightbackground=self.t["border"],
                    insertbackground=self.t["fg"], **kw)
        self._reg_texts.append(w)
        return w

    def _listbox(self, parent, mode="browse", height=10):
        lb = tk.Listbox(parent, height=height, selectmode=mode,
                        bg=self.t["entry"], fg=self.t["fg"], relief="flat",
                        highlightthickness=1, highlightbackground=self.t["border"],
                        selectbackground=self.t["accent"], selectforeground="#ffffff",
                        activestyle="none", font=self.f_mono, bd=0, exportselection=False)
        self._reg_lists.append(lb)
        return lb

    def _card(self, parent, title=None):
        # Rounded card: a Canvas behind the content draws the rounded
        # silhouette; the host frame stays panel-coloured so the square
        # frame corners are invisible against the page background.
        card = self._frame(parent, "panel")
        card.pack(fill="x", padx=12, pady=8)
        bg = tk.Canvas(card, bg=self.t["panel"], highlightthickness=0, bd=0)
        bg.place(x=0, y=0, relwidth=1, relheight=1)
        self.__dict__.setdefault("_reg_card_bg", []).append(bg)
        bg.bind("<Configure>", lambda e, b=bg: self._draw_card_bg(b))
        if title:
            self._label(card, title.upper(), "small", "card",
                        font=self.f_bold).pack(anchor="w", padx=12, pady=(10, 4))
        return card

    def _draw_card_bg(self, bg):
        try:
            w, h = bg.winfo_width(), bg.winfo_height()
            if w < 12 or h < 12:
                return
            bg.delete("all")
            bg.create_polygon(_rr_points(1, 1, w - 1, h - 1, 12),
                              fill=self.t["card"], outline=self.t["border"], width=1)
        except Exception:
            pass

    def _schedule(self, key, ms, fn):
        old = self._debounce.pop(key, None)
        if old:
            try:
                self.after_cancel(old)
            except Exception:
                pass
        self._debounce[key] = self.after(ms, fn)

    # ------------------------------------------------------------------ vars
    def _make_vars(self):
        s = self.settings
        v, iv, bv = tk.StringVar, tk.IntVar, tk.BooleanVar

        def pick(key, valid, default):
            val = s.get(key, default)
            return val if val in valid else default

        self.search_var = v(value="")
        self.place_var = v(value="")
        self.job_var = v(value="")
        self.link_var = v(value="")
        self.delay_var = iv(value=int(s.get("launch_delay_ms", 800)))
        self.maxwin_var = iv(value=int(s.get("max_windows", 0)))
        self.rows_var = iv(value=int(s.get("grid_rows", 2)))
        self.cols_var = iv(value=int(s.get("grid_cols", 2)))
        self.scale_var = iv(value=int(s.get("scale", 100)))
        self.gap_var = iv(value=int(s.get("gap", 4)))
        self.margin_var = iv(value=int(s.get("margin", 0)))
        self.aot_var = bv(value=bool(s.get("always_on_top", False)))
        self.borderless_var = bv(value=bool(s.get("borderless", False)))
        self.arrange_after_var = bv(value=True)
        self.gfx_var = v(value=pick("gfx_preset", ["Performance", "Balanced", "Quality", "Custom"], "Balanced"))
        self.priority_var = v(value=pick("cpu_priority", ["low", "normal", "high"], "normal"))
        self.antiafk_var = bv(value=bool(s.get("antiafk_enabled", False)))
        self.antiafk_interval_var = iv(value=int(s.get("antiafk_interval_s", 30)))
        self.antiafk_mode_var = v(value=pick("antiafk_mode", ["mouse", "key"], "mouse"))
        self.macro_name_var = v(value="macro1")
        self.theme_var = v(value=pick("theme", ["dark", "light"], "dark"))
        self.startup_var = bv(value=bool(s.get("start_with_windows", False)))
        self.masterpw_var = bv(value=bool(s.get("use_master_password", False)))
        self.masterpw_entry_var = v(value="")
        self.preset_name_var = v(value="")
        self.startup_preset_var = v(value=s.get("startup_preset", ""))
        self.server_place_var = v(value="")
        self.server_status_var = v(value="Fetch public servers of a game, pick one, and launch selected accounts into that exact server.")
        self.beta_relaunch_var = bv(value=bool(s.get("beta_auto_relaunch", False)))
        self.beta_arrange_var = bv(value=bool(s.get("beta_arrange_on_change", False)))
        self.beta_fps_var = v(value=pick("beta_fps_cap", ["Off", "30", "60", "120", "240", "Unlimited"], "Off"))
        self.beta_interval_var = iv(value=int(s.get("beta_watch_interval_s", 30)))

    def _sync_vars_to_settings(self):
        s = self.settings
        varmap = {
            "theme": self.theme_var, "grid_rows": self.rows_var,
            "grid_cols": self.cols_var, "scale": self.scale_var,
            "gap": self.gap_var, "margin": self.margin_var,
            "always_on_top": self.aot_var, "borderless": self.borderless_var,
            "launch_delay_ms": self.delay_var, "max_windows": self.maxwin_var,
            "gfx_preset": self.gfx_var, "cpu_priority": self.priority_var,
            "antiafk_enabled": self.antiafk_var,
            "antiafk_interval_s": self.antiafk_interval_var,
            "antiafk_mode": self.antiafk_mode_var,
            "start_with_windows": self.startup_var,
            "use_master_password": self.masterpw_var,
            "startup_preset": self.startup_preset_var,
            "beta_auto_relaunch": self.beta_relaunch_var,
            "beta_arrange_on_change": self.beta_arrange_var,
            "beta_fps_cap": self.beta_fps_var,
            "beta_watch_interval_s": self.beta_interval_var,
        }
        for key, var in varmap.items():
            try:
                s[key] = var.get()
            except Exception:
                pass
        save_settings(s)

    def _load_vars_from_settings(self):
        s = self.settings
        pairs = [
            (self.theme_var, s.get("theme", "dark")), (self.rows_var, s.get("grid_rows", 2)),
            (self.cols_var, s.get("grid_cols", 2)), (self.scale_var, s.get("scale", 100)),
            (self.gap_var, s.get("gap", 4)), (self.margin_var, s.get("margin", 0)),
            (self.aot_var, bool(s.get("always_on_top", False))),
            (self.borderless_var, bool(s.get("borderless", False))),
            (self.delay_var, s.get("launch_delay_ms", 800)),
            (self.maxwin_var, s.get("max_windows", 0)),
            (self.gfx_var, s.get("gfx_preset", "Balanced")),
            (self.priority_var, s.get("cpu_priority", "normal")),
            (self.antiafk_interval_var, s.get("antiafk_interval_s", 30)),
            (self.antiafk_mode_var, s.get("antiafk_mode", "mouse")),
            (self.startup_preset_var, s.get("startup_preset", "")),
            (self.beta_relaunch_var, bool(s.get("beta_auto_relaunch", False))),
            (self.beta_arrange_var, bool(s.get("beta_arrange_on_change", False))),
            (self.beta_fps_var, s.get("beta_fps_cap", "Off")),
            (self.beta_interval_var, s.get("beta_watch_interval_s", 30)),
        ]
        for var, val in pairs:
            try:
                var.set(val)
            except Exception:
                pass
        self.apply_theme(self.theme_var.get())
        if self._pages[3] is not None:
            self._draw_layout_preview()

    # ----------------------------------------------------------------- theme
    def apply_theme(self, name):
        self.theme_name = name if name in THEMES else "dark"
        self.t = THEMES[self.theme_name]
        t = self.t
        self.configure(bg=t["bg"])
        fgmap = {"fg": t["fg"], "muted": t["muted"], "accent": t["accent"],
                 "accent2": t["accent2"], "green": t["green"], "amber": t["amber"],
                 "danger": t["danger"]}
        for w, key in self._reg_frames:
            try:
                w.configure(bg=t[key])
            except Exception:
                pass
        for w, kind, bgkey in self._reg_labels:
            try:
                w.configure(bg=t[bgkey], fg=fgmap.get(kind, t["fg"]))
            except Exception:
                pass
        for b, kind in self._reg_btns:
            try:
                bg, fg, abg = self._btn_colors(kind, b)
                b.configure(bg=bg, fg=fg, activebackground=abg, activeforeground=fg)
                if isinstance(b, RoundedButton):
                    b.set_corner_bg(b.master.cget("bg"))
            except Exception:
                pass
        for e in self._reg_entries:
            try:
                e.configure(bg=t["entry"], fg=t["fg"], insertbackground=t["fg"],
                            highlightbackground=t["border"])
            except Exception:
                pass
        for w in self._reg_texts:
            try:
                w.configure(bg=t["entry"], fg=t["fg"], insertbackground=t["fg"])
            except Exception:
                pass
        for lb in self._reg_lists:
            try:
                lb.configure(bg=t["entry"], fg=t["fg"], selectbackground=t["accent"],
                             highlightbackground=t["border"])
            except Exception:
                pass
        for c, bgkey in self._reg_checks:
            try:
                c.configure(bg=t[bgkey], fg=t["fg"], selectcolor=t["entry"],
                            activebackground=t[bgkey], activeforeground=t["fg"])
            except Exception:
                pass
        for om, m, _bgkey in self._reg_options:
            try:
                acc = self.t["accent"]
                om.configure(bg=t["card2"], fg=t["fg"], activebackground=acc,
                             highlightbackground=t["border"])
                m.configure(bg=t["card2"], fg=t["fg"], activebackground=acc)
            except Exception:
                pass
        for bg in getattr(self, "_reg_card_bg", []):
            try:
                bg.configure(bg=t["panel"])
                self._draw_card_bg(bg)
            except Exception:
                pass
        for w, key in self._reg_canvas:
            try:
                w.configure(bg=t[key])
            except Exception:
                pass
        if self._pages[0] is not None:
            self._rebuild_list()
        if self._pages[3] is not None:
            self._draw_layout_preview()

    # ------------------------------------------------------------ chrome/layout
    def _build_chrome(self):
        # top bar
        top = self._frame(self, "panel")
        top.pack(side="top", fill="x")
        self._label(top, "🐱", "logo", "panel").pack(side="left", padx=(12, 2), pady=8)
        bt = self._frame(top, "panel")
        bt.pack(side="left", padx=(2, 22))
        self._label(bt, C.APP_NAME, "bold", "panel", font=self.f_big).pack(anchor="w")
        self._label(bt, "Multi-account launcher", "small", "panel").pack(anchor="w")

        def stat(caption, sub=None):
            f = self._frame(top, "panel")
            f.pack(side="left", padx=10)
            self._label(f, caption.upper(), "small", "panel").pack(anchor="w")
            val = self._label(f, "—", "big", "panel")
            val.pack(anchor="w")
            s = None
            if sub is not None:
                s = self._label(f, sub, "small", "panel")
                s.pack(anchor="w")
            self._frame(top, "border", width=1, height=32).pack(side="left", padx=4, pady=8)
            return val, s

        self.stat_running, self.stat_running_sub = stat("Running", "nothing running")
        self.stat_cpu, _ = stat("Roblox CPU")
        self.stat_mem, _ = stat("Roblox memory")
        self._btn(top, "✕", "danger", self.on_close, padx=10, pady=2).pack(side="right", padx=(4, 10), pady=8)
        self._btn(top, "—", "ghost", self.iconify, padx=10, pady=2).pack(side="right", pady=8)
        self.multi_label = self._label(top, "Multi-instance: ACTIVE", "green", "panel",
                                       font=self.f_bold, justify="right")
        self.multi_label.pack(side="right", padx=12)

        # status bar FIRST (bottom of root) so the body never squeezes it
        status = self._frame(self, "panel")
        status.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(value="Ready")
        self._label(status, "", "fg", "panel", textvariable=self.status_var).pack(side="left", padx=10, pady=5)
        self.count_var = tk.StringVar(value="")
        self._label(status, "", "small", "panel", textvariable=self.count_var).pack(side="right", padx=10)

        # body: slim icon rail + content
        body = self._frame(self, "bg")
        body.pack(side="top", fill="both", expand=True)
        sidebar = self._frame(body, "rail", width=176)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        self._nav_btns = []
        for idx, (label, icon) in enumerate(NAV):
            if idx == 8:  # spacer + separator before the Settings group
                self._frame(sidebar, "rail").pack(fill="both", expand=True)
                self._frame(sidebar, "border", height=1).pack(fill="x", padx=14, pady=8)
            b = self._btn(sidebar, f"{icon}   {label}", "rail",
                          lambda i=idx: self.show_page(i), pady=7, anchor="w")
            b.pack(fill="x", padx=10, pady=2)
            self._nav_btns.append(b)
        self._label(sidebar, f"v{C.APP_VERSION}", "small", "rail").pack(side="bottom", pady=8)
        self._content = self._frame(body, "panel")
        self._content.pack(side="left", fill="both", expand=True)

    def _new_page(self, idx):
        page = self._frame(self._content, "panel")
        page.place(x=0, y=0, relwidth=1, relheight=1)
        self._pages[idx] = page
        return page

    def _build_home_lazy(self):
        if self._pages[0] is None:
            self._page_home()

    _BUILDERS = None  # filled below (lazy page construction)

    def show_page(self, idx):
        self._current = idx
        if self._pages[idx] is None:
            builder = self._BUILDERS[idx]
            builder(self)
        self._pages[idx].lift()
        for i, b in enumerate(self._nav_btns):
            b._nav_active = (i == idx)
            try:
                bg, fg, abg = self._btn_colors("rail", b)
                b.configure(bg=bg, fg=fg, activebackground=abg, activeforeground=fg)
            except Exception:
                pass
        if idx == 0:
            self._sample_stats_async()
        elif idx == 3:
            self._schedule("layout", 30, self._draw_layout_preview)
        elif idx == 4:
            self.refresh_monitor()

    def _page_title(self, tab, title, sub):
        self._label(tab, title, "title", "panel").pack(anchor="w", padx=14, pady=(12, 1))
        self._label(tab, sub, "muted", "panel").pack(anchor="w", padx=14)

    # -------------------------------------------------------------- HOME page
    def _page_home(self):
        tab = self._new_page(0)
        main = self._frame(tab, "panel")
        main.pack(fill="both", expand=True)

        left = self._frame(main, "panel", width=392)
        left.pack(side="left", fill="y", padx=(12, 6), pady=12)
        left.pack_propagate(False)

        bar = self._frame(left, "panel")
        bar.pack(fill="x", pady=(0, 6))
        self.add_btn = self._btn(bar, "+ Add ▾", "accent", self._popup_add_menu)
        self.add_btn.pack(side="left", padx=(0, 3))
        self._btn(bar, "Edit", "dark", self.show_edit_dialog).pack(side="left", padx=2)
        self._btn(bar, "Remove", "danger", self.delete_selected).pack(side="left", padx=2)
        self._btn(bar, "Check", "dark", self.refresh_all_status).pack(side="left", padx=2)
        self.more_btn = self._btn(bar, "More ▾", "dark", self._popup_more_menu)
        self.more_btn.pack(side="left", padx=2)

        self.search_entry = self._entry(left, self.search_var, width=42)
        self.search_entry.pack(fill="x", pady=2, ipady=4)
        self.search_var.trace_add("write", lambda *a: self._schedule("search", 180, self._rebuild_list))

        hint = self._frame(left, "panel")
        hint.pack(fill="x", pady=(2, 4))
        self._label(hint, "Click = select · Ctrl+Click = multi · Del = delete", "small", "panel").pack(side="left")
        self.count_label = self._label(hint, "", "small", "panel")
        self.count_label.pack(side="right")

        list_wrap = self._frame(left, "panel")
        list_wrap.pack(fill="both", expand=True, pady=4)
        # Virtualised account cards: one Canvas draws only the visible rows
        # (no per-account widgets), so hundreds of accounts stay smooth.
        self.acc_canvas = tk.Canvas(list_wrap, bg=self.t["panel"],
                                    highlightthickness=0, bd=0)
        self._reg_canvas.append((self.acc_canvas, "panel"))
        self.acc_scrollbar = tk.Scrollbar(list_wrap, orient="vertical",
                                          command=self._on_acc_scrollbar,
                                          bg=self.t["card2"], troughcolor=self.t["panel"],
                                          activebackground=self.t["accent"], width=10,
                                          relief="flat", bd=0)
        self.acc_scrollbar.pack(side="right", fill="y")
        self.acc_canvas.pack(side="left", fill="both", expand=True)
        self.acc_canvas.bind("<Button-1>", self._on_acc_click)
        self.acc_canvas.bind("<Double-Button-1>", lambda e: self.show_edit_dialog())
        self.acc_canvas.bind("<MouseWheel>", self._on_acc_wheel)
        self.acc_canvas.bind("<Button-4>", self._on_acc_wheel)
        self.acc_canvas.bind("<Button-5>", self._on_acc_wheel)
        self.acc_canvas.bind("<Delete>", lambda e: self.delete_selected())
        self.acc_canvas.bind("<Control-a>", lambda e: self._select_all_visible())
        self.acc_canvas.bind("<Up>", lambda e: self._acc_move_selection(-1))
        self.acc_canvas.bind("<Down>", lambda e: self._acc_move_selection(1))
        self.acc_canvas.bind("<Configure>", lambda e: self._draw_acc_rows())

        bottomrow = self._frame(left, "panel")
        bottomrow.pack(fill="x", pady=(6, 0))
        self._btn(bottomrow, "🚀 Launch selected", "launch", self.launch_selected).pack(side="left", expand=True, fill="x", padx=(0, 3))
        self._btn(bottomrow, "Launch all", "dark", self.launch_all).pack(side="left", expand=True, fill="x", padx=(3, 0))

        right = self._frame(main, "panel")
        right.pack(side="left", fill="both", expand=True, padx=(6, 12), pady=12)
        self._label(right, f"Welcome to {C.APP_NAME}", "title", "panel",
                    font=TkFont(family="Segoe UI", size=20, weight="bold")).pack(anchor="w", pady=(2, 2))
        self._label(right, "Run all your Roblox accounts at once. Three steps to your first game.",
                    "muted", "panel").pack(anchor="w")

        cards = self._frame(right, "panel")
        cards.pack(fill="x", pady=14)
        steps = [
            ("1", "Add your accounts",
             "Sign in with a browser, or paste cookies. They're encrypted and stay on this PC."),
            ("2", "Pick a game",
             "Paste a game link, a place ID or a private server on the Launch page."),
            ("3", "Press Launch",
             "Launch as many accounts as you want, then line the windows up on the Layout page."),
        ]
        for num, title, desc in steps:
            c = self._frame(cards, "panel")
            c.pack(side="left", fill="both", expand=True, padx=4)
            bgc = tk.Canvas(c, bg=self.t["panel"], highlightthickness=0, bd=0)
            bgc.place(x=0, y=0, relwidth=1, relheight=1)
            self.__dict__.setdefault("_reg_card_bg", []).append(bgc)
            bgc.bind("<Configure>", lambda e, b=bgc: self._draw_card_bg(b))
            self._label(c, num, "accent", "card", font=self.f_big).pack(anchor="w", padx=12, pady=(10, 3))
            self._label(c, title, "bold", "card", wraplength=170, justify="left").pack(anchor="w", padx=12)
            self._label(c, desc, "small", "card", wraplength=158, justify="left").pack(anchor="w", padx=12, pady=(3, 12))

        btnrow = self._frame(right, "panel")
        btnrow.pack(fill="x", pady=(0, 4))
        self._btn(btnrow, "+  Add account", "accent", self.show_add_dialog).pack(side="left", padx=(0, 8))
        self._btn(btnrow, "Go to Launch", "dark", lambda: self.show_page(1)).pack(side="left")

        ahead = self._frame(right, "panel")
        ahead.pack(fill="x", pady=(12, 4))
        self.act_toggle_btn = self._btn(ahead, "▸  Activity log", "ghost",
                                        self._toggle_activity, pady=2, padx=8)
        self.act_toggle_btn.pack(side="left")
        self._btn(ahead, "Clear", "ghost", self.clear_activity, pady=2, padx=8).pack(side="right")
        self.activity_text = self._text(right, height=6, wrap="word")
        self._activity_open = False

    def _on_wheel(self, e):
        try:
            lb = e.widget
            if e.num == 4 or getattr(e, "delta", 0) > 0:
                lb.yview_scroll(-3, "units")
            else:
                lb.yview_scroll(3, "units")
        except Exception:
            pass

    def _select_all_visible(self):
        if not self._visible:
            return "break"
        self._selected_ids = {id(a) for a in self._visible}
        self._on_selection_changed()
        self._draw_acc_rows()
        return "break"

    def _menu(self):
        t = self.t
        return tk.Menu(self, tearoff=0, bg=t["card2"], fg=t["fg"],
                       activebackground=t["accent"], activeforeground="#ffffff",
                       bd=0, relief="flat", font=self.f_font)

    def _browser_login(self):
        """Open roblox.com/login in the default browser, then open the
        add-account dialog focused on the cookie field so the user can
        paste the .ROBLOSECURITY value they copy from the browser."""
        try:
            webbrowser.open("https://www.roblox.com/login")
        except Exception:
            pass
        self.set_status("Browser opened — log in there, copy the .ROBLOSECURITY "
                        "cookie (F12 → Application → Cookies), then paste it here.",
                        log_it=False)
        self._account_form(focus_cookie=True)

    def _popup_add_menu(self):
        m = self._menu()
        m.add_command(label="Log in with a browser (Edge / Chrome)…", command=self._browser_login)
        m.add_command(label="Add several with username:password…", command=self.show_import)
        m.add_command(label="Paste cookie(s)…", command=self.show_import)
        m.add_command(label="Import cookies from a file…", command=self.import_from_file)
        m.add_separator()
        m.add_command(label="Tip: you can also drag a text file or text onto the accounts",
                      state="disabled")
        b = self.add_btn
        m.post(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height() + 2)

    def _popup_more_menu(self):
        m = self._menu()
        m.add_command(label="Export accounts…", command=self.show_export)
        m.add_command(label="Account details", command=self.show_details)
        m.add_separator()
        m.add_command(label="Refresh status (Check)", command=self.refresh_all_status)
        m.add_command(label="Launch all accounts", command=self.launch_all)
        m.add_command(label="Stop all Roblox", command=self.stop_all)
        b = self.more_btn
        m.post(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height() + 2)

    def import_from_file(self):
        path = filedialog.askopenfilename(
            title="Import accounts from a text file",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        except Exception as e:
            messagebox.showerror(C.APP_NAME, str(e))
            return
        n = self.store.import_text(text)
        self._acc_by_id = {id(a): a for a in self.store.accounts}
        self.store.save(password=self.master_password)
        self.refresh_tree()
        self.set_status(f"Imported/updated {n} account(s) from file.")
        messagebox.showinfo(C.APP_NAME, f"Imported {n} account(s).")

    # ---- account list (single Listbox, updated in place) -------------------
    def _filtered_accounts(self):
        q = self.search_var.get().strip().lower()
        out = []
        for a in self.store.accounts:
            if q and q not in " ".join([a.username, a.alias, a.group, a.note]).lower():
                continue
            out.append(a)
        return out

    def _selected_accounts(self):
        return [a for a in self.store.accounts if id(a) in self._selected_ids]

    def _row_text(self, acc):
        dot = STATUS_DOT.get(acc.status, "○")
        name = (acc.display or "?")[:13]
        user = (acc.username or "—")[:13]
        st = {"ingame": "In game", "online": "Online", "offline": "Offline",
              "signed-out": "Signed", "no-cookie": "NoCookie",
              "error": "Error", "unknown": ""}.get(acc.status, "")
        return f"{dot} {name:<13} @{user:<13} {used_short(acc):<8} {st}"

    def _row_color(self, acc):
        if self.theme_name == "dark":
            return STATUS_COLOR_DARK.get(acc.status, self.t["muted"])
        return {"ingame": "#059669", "online": "#2563eb", "offline": "#5d6376",
                "signed-out": "#e11d48", "no-cookie": "#b45309",
                "error": "#e11d48", "unknown": "#5d6376"}.get(acc.status, self.t["muted"])

    # ---- virtualised account cards (Canvas, visible rows only) ----------
    def _visible_count(self):
        h = self.acc_canvas.winfo_height() if self._pages[0] is not None else 400
        if not h or h < 50:
            h = 400
        return max(1, h // (self._row_h + self._row_gap))

    def _clamp_first(self):
        total = len(self._visible)
        vis = self._visible_count()
        self._acc_first = max(0, min(self._acc_first, max(0, total - vis)))
        return vis

    def _rebuild_list(self):
        if self._pages[0] is None:
            return
        self._selected_ids = {i for i in self._selected_ids if i in self._acc_by_id}
        self._visible = self._filtered_accounts()
        self._id_to_index = {id(a): i for i, a in enumerate(self._visible)}
        self._clamp_first()
        try:
            self.count_label.configure(text=f"{len(self._visible)} shown")
            self.count_var.set(f"{len(self._visible)} shown / {len(self.store.accounts)} total")
        except Exception:
            pass
        self._draw_acc_rows()
        self._queue_avatar_fetches()
        if self._pages[4] is not None:
            self._fill_monitor_list()

    def _update_row(self, acc):
        # Canvas rows are cheap to redraw (only the visible slice).
        if self._pages[0] is not None:
            self._draw_acc_rows()

    def _on_selection_changed(self):
        sel = self._selected_accounts()
        if len(sel) == 1:
            a = sel[0]
            self.status_var.set(
                f"{a.display} · {STATUS_TEXT.get(a.status, '')} · Robux {a.robux} · "
                f"Premium {'Yes' if a.premium else 'No'} · cookie {'saved' if a.cookie else 'missing'}")
        elif len(sel) > 1:
            self.status_var.set(f"{len(sel)} accounts selected")

    @staticmethod
    def _rr_points(x0, y0, x1, y1, r):
        import math
        pts = []
        corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                   (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
        for cx, cy, start in corners:
            for i in range(5):
                ang = math.radians(start + i * 22.5)
                pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        return pts

    def _draw_acc_rows(self):
        if self._pages[0] is None:
            return
        cv = self.acc_canvas
        try:
            W = cv.winfo_width() if cv.winfo_width() > 50 else 380
        except Exception:
            return
        cv.delete("all")
        vis = self._clamp_first()
        total = len(self._visible)
        if total == 0:
            cv.create_text(W // 2, 90, text="No accounts yet.\nPress  + Add  to get started.",
                           fill=self.t["muted"], font=self.f_font, justify="center")
        palette = ("#e11d2e", "#ff5a3c", "#8b8b93", "#5c5c66",
                   "#b91c1c", "#73737d", "#dc2626", "#52525b")
        for vi in range(vis):
            idx = self._acc_first + vi
            if idx >= total:
                break
            acc = self._visible[idx]
            y0 = self._row_pad + vi * (self._row_h + self._row_gap)
            y1 = y0 + self._row_h
            selected = id(acc) in self._selected_ids
            fill = self.t["card2"] if selected else self.t["card"]
            outline = self.t["accent"] if selected else self.t["border"]
            cv.create_polygon(self._rr_points(6, y0, W - 6, y1, 10),
                              fill=fill, outline=outline,
                              width=2 if selected else 1)
            ax, ay = 16, y0 + 9
            img = self._avatar_cache.get(acc.user_id) if acc.user_id else None
            if img is not None:
                cv.create_image(ax + 20, ay + 20, image=img, anchor="center")
            else:
                color = palette[sum(ord(c) for c in (acc.username or acc.display)) % len(palette)]
                cv.create_oval(ax, ay, ax + 40, ay + 40, fill=color, outline="")
                initial = (acc.username or acc.display or "?")[0].upper()
                cv.create_text(ax + 20, ay + 21, text=initial, fill="#ffffff",
                               font=self.f_big)
            cv.create_text(66, y0 + 17, text=acc.display, anchor="w",
                           fill=self.t["fg"], font=self.f_bold)
            sub = f"@{acc.username or '—'}"
            if acc.group:
                sub += f" · {acc.group}"
            sub += f"   {used_rel(acc)}"
            cv.create_text(66, y0 + 39, text=sub, anchor="w",
                           fill=self.t["muted"], font=self.f_small)
            cv.create_text(W - 18, y0 + self._row_h // 2,
                           text=STATUS_TEXT.get(acc.status, acc.status), anchor="e",
                           fill=self._row_color(acc), font=self.f_bold)
        t = max(1, total)
        try:
            self.acc_scrollbar.set(self._acc_first / t,
                                   min(1.0, (self._acc_first + vis) / t) if total > vis else 1.0)
        except Exception:
            pass

    def _acc_index_at(self, y):
        rel = y - self._row_pad
        if rel < 0:
            return None
        vi = rel // (self._row_h + self._row_gap)
        if rel % (self._row_h + self._row_gap) >= self._row_h:
            return None
        idx = self._acc_first + int(vi)
        return idx if 0 <= idx < len(self._visible) else None

    def _on_acc_click(self, e):
        try:
            self.acc_canvas.focus_set()
        except Exception:
            pass
        idx = self._acc_index_at(e.y)
        if idx is None:
            return
        acc = self._visible[idx]
        if e.state & 0x4:  # Ctrl -> toggle in multi-selection
            if id(acc) in self._selected_ids:
                self._selected_ids.discard(id(acc))
            else:
                self._selected_ids.add(id(acc))
        else:
            self._selected_ids = {id(acc)}
        self._on_selection_changed()
        self._draw_acc_rows()

    def _acc_move_selection(self, delta):
        if not self._visible:
            return
        sel_idx = [self._id_to_index[i] for i in self._selected_ids if i in self._id_to_index]
        cur = max(sel_idx) if sel_idx else self._acc_first
        nxt = max(0, min(len(self._visible) - 1, cur + delta))
        self._selected_ids = {id(self._visible[nxt])}
        vis = self._visible_count()
        if nxt < self._acc_first:
            self._acc_first = nxt
        elif nxt >= self._acc_first + vis:
            self._acc_first = nxt - vis + 1
        self._on_selection_changed()
        self._draw_acc_rows()
        return "break"

    def _on_acc_wheel(self, e):
        up = e.num == 4 or getattr(e, "delta", 0) > 0
        self._acc_first += -3 if up else 3
        self._clamp_first()
        self._draw_acc_rows()

    def _on_acc_scrollbar(self, *args):
        if not args:
            return
        total = len(self._visible)
        if args[0] == "moveto":
            self._acc_first = int(float(args[1]) * max(1, total))
        elif args[0] == "scroll":
            step = int(args[1]) * (3 if len(args) > 2 and args[2] == "units"
                                   else self._visible_count())
            self._acc_first += step
        self._clamp_first()
        self._draw_acc_rows()

    def _queue_avatar_fetches(self):
        if PILImage is None or PILImageTk is None:
            return
        batch = []
        for a in self._visible:
            uid = (a.user_id or "").strip()
            if uid.isdigit() and uid not in self._avatar_cache \
                    and uid not in self._avatar_pending and uid not in self._avatar_tried \
                    and uid not in batch:
                batch.append(uid)
        if not batch:
            return
        self._avatar_pending.update(batch)
        ev = self._events

        def worker():
            import requests
            try:
                url = ("https://thumbnails.roblox.com/v1/users/avatar-headshot"
                       f"?userIds={','.join(batch[:100])}&size=150x150&format=Png&isCircular=true")
                r = requests.get(url, headers={"User-Agent": f"{C.APP_NAME}/{C.APP_VERSION}"}, timeout=12)
                data = r.json().get("data", []) if r.status_code == 200 else []
                got = set()
                for item in data:
                    uid = str(item.get("targetId", ""))
                    img_url = item.get("imageUrl")
                    if not uid or not img_url:
                        continue
                    try:
                        ir = requests.get(img_url, timeout=12)
                        if ir.status_code == 200 and ir.content:
                            ev.put(("avatar", uid, ir.content))
                            got.add(uid)
                    except Exception:
                        pass
                for uid in batch:
                    if uid not in got:
                        ev.put(("avatar", uid, None))
            except Exception:
                for uid in batch:
                    ev.put(("avatar", uid, None))

        threading.Thread(target=worker, daemon=True).start()

    def refresh_tree(self):
        self._acc_by_id = {id(a): a for a in self.store.accounts}
        self._rebuild_list()
        if self._pages[4] is not None:
            self._fill_monitor_list()

    # ------------------------------------------------------------- LAUNCH page
    def _page_launch(self):
        tab = self._new_page(1)
        self._page_title(tab, "Launch accounts into a game",
                         "Pick a target, select accounts on Home, then launch them all at once.")
        card = self._card(tab, "Target game / server")
        r1 = self._frame(card, "card"); r1.pack(fill="x", padx=12, pady=3)
        self._label(r1, "Place ID:", "fg", "card").pack(side="left")
        self._entry(r1, self.place_var, width=18).pack(side="left", padx=6)
        self._label(r1, "Job ID (optional):", "fg", "card").pack(side="left", padx=(14, 6))
        self._entry(r1, self.job_var, width=42).pack(side="left")
        r2 = self._frame(card, "card"); r2.pack(fill="x", padx=12, pady=3)
        self._label(r2, "Paste link:", "fg", "card").pack(side="left")
        self._entry(r2, self.link_var, width=64).pack(side="left", padx=6)
        self._btn(r2, "Parse link", "dark", self._parse_link).pack(side="left")
        self._label(card, "Leave Place ID empty to use each account's own game. "
                          "A Job ID puts many accounts into the SAME server.",
                    "small", "card").pack(anchor="w", padx=12, pady=(4, 10))

        card2 = self._card(tab, "Launch")
        r3 = self._frame(card2, "card"); r3.pack(fill="x", padx=12, pady=6)
        self._btn(r3, "🚀 Launch selected", "launch", self.launch_selected).pack(side="left", padx=(0, 6))
        self._btn(r3, "🚀 Launch all", "dark", self.launch_all).pack(side="left", padx=3)
        self._btn(r3, "⏹ Stop all", "danger", self.stop_all).pack(side="left", padx=3)
        self._check(r3, "Arrange windows after launch", self.arrange_after_var, "card").pack(side="left", padx=14)
        self._spin(card2, "Delay between accounts (ms):", self.delay_var)
        self._spin(card2, "Max windows (0 = unlimited):", self.maxwin_var)
        self._label(card2, "Launching requires Windows with the Roblox app installed. "
                           "The Servers page can fill a Job ID for you.",
                    "small", "card").pack(anchor="w", padx=12, pady=(6, 12))

    # ------------------------------------------------------------ SERVERS page
    def _page_servers(self):
        tab = self._new_page(2)
        self._page_title(tab, "Server browser",
                         "Get many accounts into the exact same server: fetch public servers, pick one, launch.")
        card = self._card(tab, "Find servers")
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=4)
        self._label(r, "Place ID or game link:", "fg", "card").pack(side="left")
        self._entry(r, self.server_place_var, width=44).pack(side="left", padx=8)
        self._btn(r, "Fetch servers", "accent", self.fetch_servers).pack(side="left", padx=4)
        self._btn(r, "Random server", "dark", self.use_random_server).pack(side="left", padx=4)
        self._label(card, "", "small", "card", textvariable=self.server_status_var,
                    wraplength=920, justify="left").pack(anchor="w", padx=12, pady=(4, 10))

        card2 = self._card(tab, "Public servers")
        wrap = self._frame(card2, "card")
        wrap.pack(fill="x", padx=12, pady=6)
        self.server_list = self._listbox(wrap, mode="browse", height=10)
        vsb = tk.Scrollbar(wrap, orient="vertical", command=self.server_list.yview,
                           bg=self.t["card2"], troughcolor=self.t["entry"],
                           activebackground=self.t["accent"], width=10,
                           relief="flat", bd=0)
        self.server_list.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.server_list.pack(side="left", fill="both", expand=True)
        self.server_list.bind("<Double-Button-1>", lambda e: self.use_selected_server())
        r2 = self._frame(card2, "card"); r2.pack(fill="x", padx=12, pady=(4, 12))
        self._btn(r2, "Use selected server for launch", "accent", self.use_selected_server).pack(side="left")

    def fetch_servers(self):
        raw = (self.server_place_var.get() or "").strip() or self.place_var.get().strip()
        place = raw
        if "/" in raw or "roblox.com" in raw:
            p, _j, _pr = launcher.parse_game_link(raw)
            place = p or place
        if not place.isdigit():
            messagebox.showwarning(C.APP_NAME, "Enter a numeric Place ID or a game link first.")
            return
        self.place_var.set(place)
        self.server_status_var.set(f"Fetching public servers for place {place}…")
        url = f"https://games.roblox.com/v1/games/{place}/servers/Public?sortOrder=Asc&limit=25"

        def worker():
            try:
                import requests
                r = requests.get(url, headers={"User-Agent": f"{C.APP_NAME}/{C.APP_VERSION}"}, timeout=12)
                if r.status_code != 200:
                    raise RuntimeError(f"Roblox returned HTTP {r.status_code} (the API may require a signed-in session).")
                data = r.json().get("data", []) or []
                self._events.put(("servers", data))
            except Exception as e:
                self._events.put(("servers_error", str(e)))

        threading.Thread(target=worker, daemon=True).start()

    def _fill_servers(self, data):
        self._servers_data = data
        lb = self.server_list
        lb.delete(0, "end")
        if data:
            lb.insert("end", *[f"{s.get('playing', '?'):>3}/{s.get('maxPlayers', '?'):<3} players   "
                                f"{s.get('fps', '—')} FPS   {s.get('averagePing', '—')}ms   {s.get('id', '')}"
                                for s in data])
        self.server_status_var.set(
            f"Found {len(data)} server(s). Select one, then “Use selected server for launch”."
            if data else "No public servers returned for this place.")

    def use_random_server(self):
        if not self._servers_data:
            self.fetch_servers()
            self.set_status("Fetch servers first, then press Random again.", log_it=False)
            return
        import random as _r
        s = _r.choice(self._servers_data)
        self.job_var.set(str(s.get("id", "")))
        self.server_status_var.set(f"Random server chosen: {s.get('id', '')}")
        self.set_status("Random server Job ID copied to the Launch page.")

    def use_selected_server(self):
        sel = self.server_list.curselection()
        if not sel or sel[0] >= len(self._servers_data):
            messagebox.showinfo(C.APP_NAME, "Select a server first (Fetch servers if the list is empty).")
            return
        job = str(self._servers_data[sel[0]].get("id", ""))
        self.job_var.set(job)
        self.show_page(1)
        self.set_status(f"Job ID set. Select accounts on Home and launch everyone into this server.")

    # ------------------------------------------------------------- LAYOUT page
    def _page_layout(self):
        tab = self._new_page(3)
        self._page_title(tab, "Window layout",
                         "Tile all Roblox windows into a grid: rows × columns, scale, gaps and margins.")
        card = self._card(tab, "Grid")
        for label, var in [("Rows:", self.rows_var), ("Columns:", self.cols_var),
                           ("Scale (%):", self.scale_var), ("Gap (px):", self.gap_var),
                           ("Margin (px):", self.margin_var)]:
            self._spin(card, label, var)
            var.trace_add("write", lambda *a: self._schedule("layout", 150, self._draw_layout_preview))
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=6)
        self._check(r, "Always on top", self.aot_var, "card").pack(side="left", padx=(0, 18))
        self._check(r, "Borderless windows", self.borderless_var, "card").pack(side="left")
        self.preview_var = tk.StringVar(value="")
        self._label(card, "", "small", "card", textvariable=self.preview_var,
                    wraplength=920, justify="left").pack(anchor="w", padx=12, pady=(2, 10))

        card2 = self._card(tab, "Preview")
        self._layout_canvas = tk.Canvas(card2, height=220, bg=self.t["entry"],
                                        highlightthickness=1,
                                        highlightbackground=self.t["border"], bd=0)
        self._reg_canvas.append((self._layout_canvas, "entry"))
        self._layout_canvas.pack(fill="x", padx=12, pady=8)
        self._layout_canvas.bind("<Configure>",
                                 lambda e: self._schedule("layout", 120, lambda w=e.width: self._draw_layout_preview(w)))
        r2 = self._frame(card2, "card"); r2.pack(fill="x", padx=12, pady=(2, 8))
        self._btn(r2, "🪟 Arrange windows now", "accent", self.arrange_now).pack(side="left")
        self._btn(r2, "Redraw preview", "dark", self._draw_layout_preview).pack(side="left", padx=8)
        self._label(card2, "Filled cells = your saved accounts (up to grid capacity).",
                    "small", "card").pack(anchor="w", padx=12, pady=(0, 12))

    def _update_preview_text(self):
        try:
            rows = max(1, int(self.rows_var.get())); cols = max(1, int(self.cols_var.get()))
            scale = max(20, min(100, int(self.scale_var.get()))) / 100.0
            gap = int(self.gap_var.get()); margin = int(self.margin_var.get())
        except Exception:
            return ""
        sw = self.winfo_screenwidth() or 1920
        sh = self.winfo_screenheight() or 1080
        cw = max(1, (sw - 2 * margin - (cols - 1) * gap) // cols)
        ch = max(1, (sh - 2 * margin - (rows - 1) * gap) // rows)
        return (f"Screen {sw}×{sh}: grid {rows}×{cols} → each window ≈ "
                f"{int(cw * scale)}×{int(ch * scale)} px, capacity {rows * cols}.")

    def _draw_layout_preview(self, width=None):
        if self._pages[3] is None or self._current != 3:
            return
        self.preview_var.set(self._update_preview_text())
        try:
            rows = max(1, int(self.rows_var.get())); cols = max(1, int(self.cols_var.get()))
            gap = min(24, max(0, int(self.gap_var.get())))
        except Exception:
            rows, cols, gap = 2, 2, 4
        cv = self._layout_canvas
        cv.delete("all")
        W = width if width and width > 50 else (cv.winfo_width() if cv.winfo_width() > 50 else 700)
        H = 220
        m = 12
        cw = max(10.0, (W - 2 * m - (cols - 1) * gap) / cols)
        ch = max(10.0, (H - 2 * m - (rows - 1) * (gap + 2)) / rows)
        occupied = min(len(self.store.accounts), rows * cols)
        idx = 0
        for rr in range(rows):
            for cc in range(cols):
                x0 = m + cc * (cw + gap); y0 = m + rr * (ch + gap + 2)
                fill = self.t["accent"] if idx < occupied else self.t["card2"]
                cv.create_polygon(self._rr_points(x0, y0, x0 + cw, y0 + ch, 10),
                                  fill=fill, outline=self.t["border"], width=1)
                idx += 1

    # ------------------------------------------------------------ MONITOR page
    def _page_monitor(self):
        tab = self._new_page(4)
        self._page_title(tab, "Monitor",
                         "Live overview: how many clients are running and what every account is doing.")
        row = self._frame(tab, "panel")
        row.pack(fill="x", padx=12, pady=10)
        self.mon_cards = {}
        for key, caption in [("running", "RUNNING NOW"), ("ingame", "IN GAME"),
                             ("online", "ONLINE"), ("signedout", "SIGNED OUT")]:
            c = self._frame(row, "panel")
            c.pack(side="left", fill="both", expand=True, padx=4)
            bgc = tk.Canvas(c, bg=self.t["panel"], highlightthickness=0, bd=0)
            bgc.place(x=0, y=0, relwidth=1, relheight=1)
            self.__dict__.setdefault("_reg_card_bg", []).append(bgc)
            bgc.bind("<Configure>", lambda e, b=bgc: self._draw_card_bg(b))
            self._label(c, caption, "small", "card").pack(anchor="w", padx=12, pady=(10, 0))
            v = self._label(c, "0", "bold", "card", font=TkFont(family="Segoe UI", size=20, weight="bold"))
            v.pack(anchor="w", padx=12, pady=(0, 10))
            self.mon_cards[key] = v

        card = self._card(tab, "Accounts")
        wrap = self._frame(card, "card")
        wrap.pack(fill="x", padx=12, pady=6)
        self.monitor_list = self._listbox(wrap, mode="browse", height=12)
        vsb = tk.Scrollbar(wrap, orient="vertical", command=self.monitor_list.yview,
                           bg=self.t["card2"], troughcolor=self.t["entry"],
                           activebackground=self.t["accent"], width=10,
                           relief="flat", bd=0)
        self.monitor_list.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.monitor_list.pack(side="left", fill="both", expand=True)
        self.monitor_list.bind("<MouseWheel>", self._on_wheel)
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=(4, 12))
        self._btn(r, "↻ Refresh status of all", "accent", self.refresh_all_status).pack(side="left")
        self._btn(r, "Refresh counts", "dark", self.refresh_monitor).pack(side="left", padx=8)

    def _fill_monitor_list(self):
        if self._pages[4] is None:
            return
        lb = self.monitor_list
        lb.delete(0, "end")
        if self.store.accounts:
            lb.insert("end", *[f"{STATUS_DOT.get(a.status, '○')} {a.username or '(no username)':<18} "
                                f"{a.group or '-':<10} Robux {a.robux or 0:<8} "
                                f"{'Premium' if a.premium else '':<8} {a.place_id}"
                                for a in self.store.accounts])
            for i, a in enumerate(self.store.accounts):
                lb.itemconfig(i, fg=self._row_color(a))

    def refresh_monitor(self):
        self._fill_monitor_list()
        if hasattr(self, "mon_cards"):
            self.mon_cards["running"].configure(text=str(self._last_running))
            self.mon_cards["ingame"].configure(text=str(sum(1 for a in self.store.accounts if a.status == "ingame")))
            self.mon_cards["online"].configure(text=str(sum(1 for a in self.store.accounts if a.status == "online")))
            self.mon_cards["signedout"].configure(text=str(sum(1 for a in self.store.accounts if a.status == "signed-out")))
        self._sample_stats_async()

    # ------------------------------------------------------------ PRESETS page
    def _page_presets(self):
        tab = self._new_page(5)
        self._page_title(tab, "Presets",
                         "A preset snapshots everything: accounts + settings + window layout.")
        card = self._card(tab, "Your presets")
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=4)
        self._label(r, "Name:", "fg", "card").pack(side="left")
        self._entry(r, self.preset_name_var, width=26).pack(side="left", padx=8)
        self._btn(r, "💾 Save current setup", "accent", self._save_preset).pack(side="left")
        self.preset_list = self._listbox(card, mode="browse", height=6)
        self.preset_list.pack(fill="x", padx=12, pady=8)
        self.preset_list.bind("<Double-Button-1>", lambda e: self._apply_preset_selected())
        r2 = self._frame(card, "card"); r2.pack(fill="x", padx=12, pady=4)
        self._btn(r2, "Apply selected", "dark", self._apply_preset_selected).pack(side="left", padx=(0, 6))
        self._btn(r2, "Delete", "danger", self._delete_preset).pack(side="left", padx=4)
        self._label(r2, "Auto-apply at startup:", "fg", "card").pack(side="left", padx=(16, 6))
        names = [""] + self.presets.list_presets()
        if self.startup_preset_var.get() not in names:
            names.append(self.startup_preset_var.get())
        self.startup_preset_opt = self._opt(r2, self.startup_preset_var, names, width=18)
        self._label(card, "Preset files are encrypted like your accounts — never share them.",
                    "small", "card").pack(anchor="w", padx=12, pady=(4, 12))
        self._refresh_preset_list()

    def _refresh_preset_list(self):
        if self._pages[5] is None:
            return
        names = self.presets.list_presets()
        self.preset_list.delete(0, "end")
        if names:
            self.preset_list.insert("end", *names)
        try:
            m = self.startup_preset_opt["menu"]
            m.delete(0, "end")
            for n in [""] + names:
                m.add_command(label=n or "(none)",
                              command=lambda v=n: self.startup_preset_var.set(v))
        except Exception:
            pass

    def _save_preset(self):
        name = self.preset_name_var.get().strip()
        if not name:
            messagebox.showwarning(C.APP_NAME, "Give the preset a name first.")
            return
        self._sync_vars_to_settings()
        self.presets.save(name, self.store.accounts, self.settings, self.master_password)
        self._refresh_preset_list()
        self.set_status(f"Preset '{name}' saved.")

    def _apply_preset_selected(self):
        sel = self.preset_list.curselection()
        if not sel:
            messagebox.showinfo(C.APP_NAME, "Select a preset first.")
            return
        self._apply_preset(self.preset_list.get(sel[0]))

    def _apply_preset(self, name, silent=False):
        data = self.presets.load(name, self.master_password)
        if not data:
            if not silent:
                messagebox.showerror(C.APP_NAME, f"Could not load preset '{name}'.")
            return False
        try:
            self.store.accounts = [Account(**a) for a in data.get("accounts", [])]
            self._selected_ids = set()
            self._acc_by_id = {id(a): a for a in self.store.accounts}
            self.settings.update(data.get("settings", {}))
            save_settings(self.settings)
            self.store.save(password=self.master_password)
            self._load_vars_from_settings()
            self.refresh_tree()
            if not silent:
                self.set_status(f"Preset '{name}' applied.")
            return True
        except Exception as e:
            if not silent:
                messagebox.showerror(C.APP_NAME, f"Failed to apply preset: {e}")
            log("preset apply failed:", e)
            return False

    def _delete_preset(self):
        sel = self.preset_list.curselection()
        if not sel:
            return
        name = self.preset_list.get(sel[0])
        if messagebox.askyesno(C.APP_NAME, f"Delete preset '{name}'?"):
            self.presets.delete(name)
            self._refresh_preset_list()
            self.set_status(f"Preset '{name}' deleted.")

    # --------------------------------------------------------------- PERF page
    def _page_perf(self):
        tab = self._new_page(6)
        self._page_title(tab, "Performance",
                         "Keep many windows smooth on weaker PCs: priority, minimising and anti idle-kick.")
        card = self._card(tab, "Performance")
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=3)
        self._label(r, "Graphics preference:", "fg", "card").pack(side="left")
        self._opt(r, self.gfx_var, ["Performance", "Balanced", "Quality", "Custom"], width=15).pack(side="left", padx=8)
        self._label(card, "Roblox controls graphics in-client (Shift+F5 shows FPS) — saved with your presets.",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 4))
        r2 = self._frame(card, "card"); r2.pack(fill="x", padx=12, pady=3)
        self._label(r2, "CPU priority for Roblox:", "fg", "card").pack(side="left")
        self._opt(r2, self.priority_var, ["low", "normal", "high"], width=11).pack(side="left", padx=8)
        self._btn(r2, "Apply priority", "dark", self._apply_priority).pack(side="left", padx=4)
        self._btn(r2, "Minimise all Roblox", "dark", self._minimise_all).pack(side="left", padx=4)
        r3 = self._frame(card, "card"); r3.pack(fill="x", padx=12, pady=6)
        self.ram_var = tk.StringVar(value="Roblox RAM: —")
        self._label(r3, "", "fg", "card", textvariable=self.ram_var).pack(side="left")
        self._btn(r3, "Refresh RAM usage", "dark", self._update_ram_label).pack(side="left", padx=8)
        self._label(card, "Full memory trimming needs an admin helper — Minimise / low priority free resources without it.",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))

        card2 = self._card(tab, "Anti-AFK (prevents idle kick)")
        r4 = self._frame(card2, "card"); r4.pack(fill="x", padx=12, pady=4)
        self._check(r4, "Enable anti-AFK", self.antiafk_var, "card", command=self._toggle_antiafk).pack(side="left")
        self._label(r4, "Every (seconds):", "fg", "card").pack(side="left", padx=(16, 6))
        tk.Spinbox(r4, from_=5, to=600, textvariable=self.antiafk_interval_var, width=10,
                   bg=self.t["entry"], fg=self.t["fg"], buttonbackground=self.t["card2"],
                   relief="flat", highlightthickness=1,
                   highlightbackground=self.t["border"], font=self.f_font).pack(side="left")
        self._label(r4, "Mode:", "fg", "card").pack(side="left", padx=(14, 6))
        self._opt(r4, self.antiafk_mode_var, ["mouse", "key"], width=10).pack(side="left", padx=4)
        self._label(card2, "Sends a tiny harmless input periodically, without interrupting auto-farm. Needs 'pynput'.",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))
        self._update_ram_label()

    def _apply_priority(self):
        self._sync_vars_to_settings()
        if not perf.available():
            messagebox.showwarning(C.APP_NAME, "Install 'psutil' for CPU priority control (pip install psutil).")
            return
        n = perf.set_priority(self.priority_var.get())
        self.set_status(f"Set CPU priority '{self.priority_var.get()}' on {n} process(es).")

    def _minimise_all(self):
        if not self._require_windows():
            return
        n = perf.minimise_all()
        self.set_status(f"Minimised {n} Roblox window(s).")

    def _update_ram_label(self):
        if not hasattr(self, "ram_var"):
            return
        mb = perf.roblox_memory_mb()
        self.ram_var.set("Roblox RAM: — (install psutil: pip install psutil)" if mb is None
                         else f"Roblox RAM in use: {mb:,.0f} MB")

    def _toggle_antiafk(self):
        self._sync_vars_to_settings()
        if self.antiafk_var.get():
            self.antiafk.interval = max(5, int(self.antiafk_interval_var.get()))
            self.antiafk.mode = self.antiafk_mode_var.get()
            ok = self.antiafk.start()
            self.set_status("Anti-AFK on." if ok else "Anti-AFK unavailable — install pynput.")
        else:
            self.antiafk.stop()
            self.set_status("Anti-AFK off.")

    # --------------------------------------------------------------- BETA page
    def _page_beta(self):
        tab = self._new_page(7)
        self._page_title(tab, "Beta features",
                         "Experimental helpers that run quietly in the background while the app is open.")
        card = self._card(tab, "Auto-relaunch watcher")
        self._check(card, "Relaunch an account if a Roblox window disappears",
                    self.beta_relaunch_var, "card", command=self._save_beta).pack(anchor="w", padx=12, pady=4)
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=2)
        self._label(r, "Check every (seconds):", "fg", "card").pack(side="left")
        tk.Spinbox(r, from_=10, to=600, textvariable=self.beta_interval_var, width=10,
                   bg=self.t["entry"], fg=self.t["fg"], buttonbackground=self.t["card2"],
                   relief="flat", highlightthickness=1,
                   highlightbackground=self.t["border"], font=self.f_font).pack(side="left", padx=8)
        self._label(card, "Uses a 45-second cooldown so a relaunch never loops. Windows only.",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))

        card2 = self._card(tab, "Window helpers")
        self._check(card2, "Auto-arrange windows when the window count changes",
                    self.beta_arrange_var, "card", command=self._save_beta).pack(anchor="w", padx=12, pady=4)
        r2 = self._frame(card2, "card"); r2.pack(fill="x", padx=12, pady=4)
        self._label(r2, "FPS cap preference:", "fg", "card").pack(side="left")
        self._opt(r2, self.beta_fps_var, ["Off", "30", "60", "120", "240", "Unlimited"], width=13).pack(side="left", padx=8)
        self._btn(r2, "Save beta settings", "accent", self._save_beta).pack(side="left", padx=8)
        self._label(card2, "Saved with your presets. Actual frame limiting happens in the Roblox client (Shift+F5 / graphics mode).",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))

    def _save_beta(self):
        self._sync_vars_to_settings()
        self.set_status("Beta settings saved.")

    # ----------------------------------------------------------- SETTINGS page
    def _page_settings(self):
        tab = self._new_page(8)
        self._page_title(tab, "Settings",
                         "Appearance, startup and how your accounts are encrypted on this PC.")
        card = self._card(tab, "App settings")
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=4)
        self._label(r, "Theme:", "fg", "card").pack(side="left")
        self._opt(r, self.theme_var, ["dark", "light"], width=11).pack(side="left", padx=8)
        self._check(r, "Start with Windows", self.startup_var, "card").pack(side="left", padx=14)
        r2 = self._frame(card, "card"); r2.pack(fill="x", padx=12, pady=4)
        self._check(r2, "Use a master password for accounts", self.masterpw_var, "card").pack(side="left")
        self._label(r2, "Master password:", "fg", "card").pack(side="left", padx=(14, 6))
        self._entry(r2, self.masterpw_entry_var, width=24, show="*").pack(side="left")
        r3 = self._frame(card, "card"); r3.pack(fill="x", padx=12, pady=8)
        self._btn(r3, "💾 Apply & save settings", "accent", self._apply_settings).pack(side="left")
        self._btn(r3, "Open data folder", "dark", self._open_data_dir).pack(side="left", padx=8)
        self._label(card, f"Data folder: {C.DATA_DIR}", "small", "card").pack(anchor="w", padx=12, pady=(2, 2))
        self._label(card, "Accounts are encrypted and stored only on this PC. "
                          "A cookie is a login — never share it or your exported file.",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))

    def _apply_settings(self):
        if self.masterpw_var.get():
            pw = self.masterpw_entry_var.get()
            if len(pw) < 4:
                messagebox.showwarning(C.APP_NAME, "Master password needs at least 4 characters.")
                return
            self.master_password = pw
        else:
            self.master_password = None
        self._sync_vars_to_settings()
        self.store.save(password=self.master_password)
        set_start_with_windows(bool(self.startup_var.get()))
        self.apply_theme(self.theme_var.get())
        self.masterpw_entry_var.set("")
        messagebox.showinfo(C.APP_NAME, "Settings saved.")
        self.set_status("Settings saved.")

    def _open_data_dir(self):
        try:
            if C.IS_WINDOWS:
                os.startfile(C.DATA_DIR)
            else:
                os.system(f'xdg-open "{C.DATA_DIR}" >/dev/null 2>&1 &')
        except Exception as e:
            messagebox.showerror(C.APP_NAME, str(e))

    # --------------------------------------------------------------- HELP page
    def _page_help(self):
        tab = self._new_page(9)
        txt = self._text(tab, wrap="word", padx=14, pady=12, font=self.f_font)
        txt.pack(fill="both", expand=True, padx=12, pady=12)
        txt.insert("1.0", HELP_TEXT)
        txt.configure(state="disabled")

    # -------------------------------------------------------------- MACRO page
    def _page_macro(self):
        tab = self._new_page(10)
        self._page_title(tab, "Macro recorder",
                         "Record mouse + keyboard with timing (TinyTask style) and play it back.")
        card = self._card(tab, "Recorder / player")
        r = self._frame(card, "card"); r.pack(fill="x", padx=12, pady=4)
        self._label(r, "Macro name:", "fg", "card").pack(side="left")
        self._entry(r, self.macro_name_var, width=18).pack(side="left", padx=8)
        self._btn(r, "⏺ Record", "accent", self._macro_record).pack(side="left", padx=4)
        self._btn(r, "⏹ Stop & save", "dark", self._macro_stop_save).pack(side="left", padx=4)
        self._btn(r, "▶ Play", "dark", self._macro_play).pack(side="left", padx=4)
        self._btn(r, "⏹ Stop playback", "danger", self.player.stop).pack(side="left", padx=4)
        self.macro_list = self._listbox(card, mode="browse", height=8)
        self.macro_list.pack(fill="x", padx=12, pady=8)
        self._label(card, "Needs the 'pynput' package (installed by the .bat launchers).",
                    "small", "card").pack(anchor="w", padx=12, pady=(2, 12))
        self._refresh_macro_list()

    def _macro_record(self):
        if self.recorder.start():
            self.set_status(f"Recording macro '{self.macro_name_var.get()}'… press Stop & save when done.")
        else:
            messagebox.showwarning(C.APP_NAME, "Macro recording unavailable — install pynput.")

    def _macro_stop_save(self):
        if not self.recorder.recording:
            return
        self.recorder.stop()
        name = (self.macro_name_var.get().strip() or "macro1")
        self.recorder.save(name)
        self._refresh_macro_list()
        self.set_status(f"Saved macro '{name}' ({len(self.recorder.events)} events).")

    def _macro_play(self):
        sel = self.macro_list.curselection()
        name = self.macro_list.get(sel[0]) if sel else self.macro_name_var.get().strip()
        if name and self.player.play(name):
            self.set_status(f"Playing macro '{name}'…")
        else:
            messagebox.showwarning(C.APP_NAME, "Could not play macro (missing file or pynput not installed).")

    def _refresh_macro_list(self):
        if self._pages[10] is None:
            return
        self.macro_list.delete(0, "end")
        names = macro_mod.MacroRecorder.list_macros()
        if names:
            self.macro_list.insert("end", *names)

    # ------------------------------------------------------------- account CRUD
    def show_add_dialog(self):
        self._account_form()

    def show_edit_dialog(self):
        sel = self._selected_accounts()
        if not sel:
            messagebox.showinfo(C.APP_NAME, "Select an account first (click its row on Home).")
            return
        self._account_form(sel[0])

    def _account_form(self, acc=None, focus_cookie=False):
        acc = acc or Account()
        win = tk.Toplevel(self)
        win.title("Edit account" if acc.username or acc.cookie else "Add account")
        win.geometry("540x380")
        win.configure(bg=self.t["panel"])
        win.transient(self)
        fields = {}
        specs = [("Username", "username", ""), ("Password", "password", "*"),
                 ("Alias", "alias", ""), ("Group", "group", ""),
                 ("Game Place ID", "place_id", ""), ("Note", "note", "")]
        r = 0
        for label, key, show in specs:
            self._label(win, label, "fg", "panel").grid(row=r, column=0, sticky="w", padx=10, pady=5)
            e = self._entry(win, tk.StringVar(value=getattr(acc, key) or ""), width=34, show=show)
            e.grid(row=r, column=1, padx=10, pady=5)
            fields[key] = e
            r += 1
        self._label(win, ".ROBLOSECURITY cookie", "fg", "panel").grid(row=r, column=0, sticky="w", padx=10, pady=5)
        cookie_txt = tk.Text(win, width=34, height=3, bg=self.t["entry"], fg=self.t["fg"],
                             insertbackground=self.t["fg"], relief="flat",
                             highlightthickness=1, highlightbackground=self.t["border"],
                             font=self.f_mono)
        cookie_txt.insert("1.0", acc.cookie or "")
        cookie_txt.grid(row=r, column=1, padx=10, pady=5)
        if focus_cookie:
            cookie_txt.focus_set()
        r += 1
        self._label(win, "Get it: roblox.com → F12 → Application → Cookies → .ROBLOSECURITY.",
                    "small", "panel").grid(row=r, column=0, columnspan=2, padx=10, pady=2)
        r += 1

        def save():
            acc.username = fields["username"].get().strip()
            acc.password = fields["password"].get()
            acc.alias = fields["alias"].get().strip()
            acc.group = fields["group"].get().strip()
            acc.place_id = fields["place_id"].get().strip()
            acc.note = fields["note"].get().strip()
            cookie = cookie_txt.get("1.0", "end").strip()
            if cookie:
                mm = COOKIE_RE.search(cookie)
                acc.cookie = mm.group(1) if mm else cookie.split("=")[-1].strip()
            if not (acc.username or acc.cookie):
                messagebox.showwarning(C.APP_NAME, "Enter a username or a cookie.")
                return
            if acc not in self.store.accounts:
                self.store.add(acc)
                self._acc_by_id[id(acc)] = acc
                if acc.username:
                    self._selected_ids = {id(acc)}
            self.store.save(password=self.master_password)
            win.destroy()
            self.refresh_tree()
            self.set_status(f"Saved account {acc.display}.")

        self._btn(win, "💾 Save", "accent", save).grid(row=r + 1, column=0, padx=10, pady=12, sticky="w")
        self._btn(win, "Cancel", "dark", win.destroy).grid(row=r + 1, column=1, sticky="e", padx=10)

    def show_import(self):
        win = tk.Toplevel(self)
        win.title("Import accounts")
        win.geometry("560x360")
        win.configure(bg=self.t["panel"])
        win.transient(self)
        self._label(win, "Paste one per line — either  username:password  or a  .ROBLOSECURITY  cookie.\n"
                         "Cookies can be bulk-pasted (browser cookie files / lists are fine).",
                    "fg", "panel").pack(padx=10, pady=8, anchor="w")
        txt = self._text(win, height=14)
        txt.pack(fill="both", expand=True, padx=10, pady=4)

        def do_import():
            n = self.store.import_text(txt.get("1.0", "end"))
            self._acc_by_id = {id(a): a for a in self.store.accounts}
            self.store.save(password=self.master_password)
            win.destroy()
            self.refresh_tree()
            self.set_status(f"Imported/updated {n} account(s).")
            messagebox.showinfo(C.APP_NAME, f"Imported {n} account(s).")

        self._btn(win, "📥 Import", "accent", do_import).pack(pady=8)
        txt.focus_set()

    def show_export(self):
        if not self.store.accounts:
            messagebox.showinfo(C.APP_NAME, "Nothing to export.")
            return
        path = filedialog.asksaveasfilename(
            title="Export accounts", defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"{C.APP_NAME.lower()}-accounts.txt")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.store.export_text())
        messagebox.showwarning(C.APP_NAME,
                               "Exported.\n⚠️ This file contains passwords/cookies — keep it private!")

    def delete_selected(self):
        sel = self._selected_accounts()
        if not sel:
            messagebox.showinfo(C.APP_NAME, "Select an account first (click its row on Home).")
            return
        if not messagebox.askyesno(C.APP_NAME, f"Delete {len(sel)} account(s)?"):
            return
        for a in sel:
            self.store.remove(a)
            self._acc_by_id.pop(id(a), None)
        self._selected_ids = set()
        self.store.save(password=self.master_password)
        self.refresh_tree()
        self.set_status(f"Deleted {len(sel)} account(s).")

    def show_details(self):
        sel = self._selected_accounts()
        if not sel:
            return
        lines = []
        for a in sel:
            lines.append(
                f"Username : {a.username}\nAlias    : {a.alias}\nGroup    : {a.group}\n"
                f"Status   : {STATUS_TEXT.get(a.status, a.status)}\nRobux    : {a.robux}\n"
                f"Premium  : {'Yes' if a.premium else 'No'}\nPlace ID : {a.place_id}\n"
                f"Cookie   : {'saved' if a.cookie else '—'}\nPassword : {'saved' if a.password else '—'}\n"
                f"Last used: {used_rel(a)}\nNote     : {a.note}\n" + "-" * 34)
        win = tk.Toplevel(self)
        win.title("Account details")
        win.geometry("430x360")
        win.configure(bg=self.t["panel"])
        txt = self._text(win, wrap="word", padx=10, pady=10)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")

    # ----------------------------------------------------------------- launch
    def _parse_link(self):
        url = self.link_var.get().strip()
        place, job, _private = launcher.parse_game_link(url)
        if place:
            self.place_var.set(place)
            self.server_place_var.set(place)
        if job:
            self.job_var.set(job)
        if place or job:
            self.set_status(f"Parsed link → Place ID {place or '—'}, Job ID {job or '—'}")
        else:
            messagebox.showwarning(C.APP_NAME, "No place/job ID found in that link.")

    def _require_windows(self):
        if not C.IS_WINDOWS:
            messagebox.showwarning(
                C.APP_NAME,
                "Launching & arranging Roblox windows only works on Windows.\n\n"
                "The account manager, import/export, presets and settings all work here.")
            return False
        return True

    def launch_selected(self):
        sel = self._selected_accounts()
        if not sel:
            messagebox.showinfo(C.APP_NAME, "Select at least one account first (click its row on Home; Ctrl+Click for several).")
            return
        self._launch_accounts(sel)

    def launch_all(self):
        if not self.store.accounts:
            messagebox.showinfo(C.APP_NAME, "No accounts saved yet.")
            return
        if not self.place_var.get().strip() and not any(a.place_id for a in self.store.accounts):
            messagebox.showwarning(C.APP_NAME,
                                   "Set a Place ID (or paste a game link) on the Launch page, or give accounts their own game first.")
            return
        self._launch_accounts(list(self._visible) or list(self.store.accounts))

    def _launch_accounts(self, accounts):
        if not self._require_windows():
            return
        self._sync_vars_to_settings()
        try:
            delay = max(0, int(self.delay_var.get())) / 1000.0
            maxwin = int(self.maxwin_var.get())
        except Exception:
            delay, maxwin = 0.8, 0
        if maxwin > 0:
            accounts = accounts[:maxwin]
        place_override = self.place_var.get().strip()
        job = self.job_var.get().strip() or None
        self._launched = list(accounts)
        self.set_status(f"Launching {len(accounts)} account(s)…", log_it=False)
        ev = self._events

        def worker():
            ok = 0
            for i, acc in enumerate(accounts):
                place = place_override or acc.place_id
                if not acc.cookie:
                    ev.put(("msg", f"⚠ {acc.display}: no cookie saved — skipped.", False))
                    continue
                if not place:
                    ev.put(("msg", f"⚠ {acc.display}: no Place ID — skipped.", False))
                    continue
                if launcher.launch(acc.cookie, place, job):
                    ok += 1
                    acc.status = "ingame"
                    acc.last_used = time.time()
                    ev.put(("acc", id(acc)))
                    ev.put(("msg", f"🚀 Launched {acc.display} ({ok}/{len(accounts)})", False))
                else:
                    ev.put(("msg", f"✕ {acc.display}: launch failed (signed out?)", True))
                if i < len(accounts) - 1 and delay:
                    time.sleep(delay)
            self._launched_expected = ok
            self._last_watch_launch = time.time()
            try:
                self.store.save(password=self.master_password)
            except Exception:
                pass
            ev.put(("launch_done", ok, len(accounts)))

        threading.Thread(target=worker, daemon=True).start()

    def _arrange_windows(self, silent=False):
        if not C.IS_WINDOWS:
            if not silent:
                self._require_windows()
            return 0
        n = windowmgr.arrange_grid(
            rows=int(self.rows_var.get()), cols=int(self.cols_var.get()),
            scale=int(self.scale_var.get()), gap=int(self.gap_var.get()),
            margin=int(self.margin_var.get()),
            always_on_top=bool(self.aot_var.get()),
            borderless=bool(self.borderless_var.get()))
        if not silent:
            self.set_status(f"Arranged {n} Roblox window(s) into a "
                            f"{self.rows_var.get()}×{self.cols_var.get()} grid.")
        return n

    def arrange_now(self):
        if not self._require_windows():
            return
        self._sync_vars_to_settings()
        self._arrange_windows(silent=False)

    def stop_all(self):
        if not self._require_windows():
            return
        if not messagebox.askyesno(C.APP_NAME, "Close all running Roblox clients?"):
            return
        n = perf.close_all_roblox()
        self._launched_expected = 0
        self._launched = []
        self.set_status(f"Closed {n} Roblox process(es).")
        self._sample_stats_async()

    # -------------------------------------------------- background work / queue
    def refresh_all_status(self):
        if not self.store.accounts:
            return
        self.set_status("Refreshing account status…", log_it=False)
        ev = self._events
        accounts = list(self.store.accounts)

        def worker():
            for a in accounts:
                self.store.refresh_status(a)
                ev.put(("acc", id(a)))
            try:
                self.store.save(password=self.master_password)
            except Exception:
                pass
            ev.put(("status_done", "Status refresh finished."))

        threading.Thread(target=worker, daemon=True).start()

    def _running_count(self):
        if C.IS_WINDOWS:
            try:
                return len(windowmgr.find_roblox_windows())
            except Exception:
                return 0
        return sum(1 for a in self.store.accounts if a.status == "ingame")

    def _sample_stats_async(self):
        if self._sampling:
            return
        self._sampling = True
        ev = self._events

        def worker():
            try:
                running = self._running_count()
                cpu = perf.roblox_cpu_percent() if perf.available() else 0.0
                mem = perf.roblox_memory_mb() or 0
            except Exception:
                running, cpu, mem = 0, 0.0, 0
            self._sampling = False
            ev.put(("stats", running, cpu or 0.0, mem))

        threading.Thread(target=worker, daemon=True).start()

    # backward-compatible name used by pages
    def update_stats(self):
        self._sample_stats_async()

    def _apply_stats(self, running, cpu, mem):
        self._last_running = running
        total = len(self.store.accounts)
        try:
            self.stat_running.configure(text=f"{running} / {total}")
            self.stat_running_sub.configure(
                text="nothing running" if running == 0 else f"{running} window(s) open")
            self.stat_cpu.configure(text=f"{cpu:.0f}%")
            self.stat_mem.configure(text=f"{mem:,.0f} MB")
        except Exception:
            pass
        # only touch the badge label when its text actually changes
        if C.IS_WINDOWS:
            txt = "Multi-instance: ACTIVE\nLaunch Roblox only from this app."
            kind = "green"
        else:
            txt = "Preview mode\nLaunching works on Windows only."
            kind = "amber"
        if txt != self._multi_text:
            self._multi_text = txt
            try:
                self.multi_label.configure(text=txt, fg=self.t[kind])
            except Exception:
                pass
        if self._current == 4 and hasattr(self, "mon_cards"):
            self.mon_cards["running"].configure(text=str(running))
        if self.beta_arrange_var.get() and running != self._last_win_count \
                and running > 1 and self._launched_expected > 0:
            self._arrange_windows(silent=True)
            self.log_activity(f"Beta watcher: window count changed to {running} — re-arranged grid.")
        if self.beta_relaunch_var.get() and self._launched \
                and running < self._launched_expected \
                and time.time() - self._last_watch_launch > 45 and C.IS_WINDOWS:
            acc = self._launched[0]
            place = self.place_var.get().strip() or acc.place_id
            if acc.cookie and place:
                self._last_watch_launch = time.time()
                self._launched_expected = running + 1
                self.log_activity(f"Beta watcher: a window closed — relaunching {acc.display}.")
                threading.Thread(
                    target=lambda: launcher.launch(acc.cookie, place, self.job_var.get().strip() or None),
                    daemon=True).start()
        self._last_win_count = running

    def _tick(self):
        try:
            if self.winfo_exists():
                self._sample_stats_async()
                self.after(3000, self._tick)
        except Exception:
            pass

    def _poll_events(self):
        try:
            for _ in range(100):
                try:
                    ev = self._events.get_nowait()
                except queue.Empty:
                    break
                kind = ev[0]
                if kind == "stats":
                    self._apply_stats(ev[1], ev[2], ev[3])
                elif kind == "msg":
                    self.set_status(ev[1], log_it=bool(ev[2]) if len(ev) > 2 else True)
                elif kind == "acc":
                    acc = self._acc_by_id.get(ev[1])
                    if acc is not None:
                        self._update_row(acc)
                elif kind == "status_done":
                    self.set_status(ev[1])
                    if self._pages[4] is not None:
                        self._fill_monitor_list()
                    self._sample_stats_async()
                elif kind == "launch_done":
                    self.set_status(f"Done — {ev[1]}/{ev[2]} launched.")
                    self._sync_vars_to_settings()
                    self._sample_stats_async()
                    if self.arrange_after_var.get() and ev[1]:
                        self.after(4000, lambda: self._arrange_windows(silent=True))
                elif kind == "avatar":
                    uid, png = ev[1], ev[2]
                    self._avatar_pending.discard(uid)
                    self._avatar_tried.add(uid)
                    if png and PILImage is not None and PILImageTk is not None:
                        try:
                            import io
                            im = PILImage.open(io.BytesIO(png)).convert("RGBA")
                            im = im.resize((40, 40), PILImage.LANCZOS)
                            self._avatar_cache[uid] = PILImageTk.PhotoImage(im)
                        except Exception:
                            pass
                    if self._pages[0] is not None:
                        self._draw_acc_rows()
                elif kind == "servers":
                    if self._pages[2] is not None:
                        self._fill_servers(ev[1])
                elif kind == "servers_error":
                    self.server_status_var.set(f"Could not fetch servers: {ev[1]}")
                    self.log_activity(f"Server fetch failed: {ev[1]}")
        except Exception as e:
            log("event poll error:", e)
        try:
            if self.winfo_exists():
                self.after(200, self._poll_events)
        except Exception:
            pass

    # ------------------------------------------------------------ status / log
    def set_status(self, msg, log_it=True):
        try:
            self.status_var.set(msg)
        except Exception:
            pass
        if log_it:
            self.log_activity(msg)

    def log_activity(self, msg):
        if self._pages[0] is None or not hasattr(self, "activity_text"):
            return
        try:
            stamp = time.strftime("%H:%M:%S")
            self.activity_text.insert("end", f"[{stamp}]  {msg}\n")
            # hard cap: keep at most ~120 lines so the Text widget stays light
            lines = int(self.activity_text.index("end-1c").split(".")[0])
            if lines > 120:
                self.activity_text.delete("1.0", f"{lines - 120}.0")
            self.activity_text.see("end")
        except Exception:
            pass

    def _toggle_activity(self):
        if self._activity_open:
            self.activity_text.pack_forget()
            self._activity_open = False
            try:
                self.act_toggle_btn.configure(text="▸  Activity log")
            except Exception:
                pass
        else:
            self.activity_text.pack(fill="both", expand=True)
            self._activity_open = True
            try:
                self.act_toggle_btn.configure(text="▾  Activity log")
            except Exception:
                pass

    def clear_activity(self):
        try:
            self.activity_text.delete("1.0", "end")
        except Exception:
            pass

    def on_close(self):
        try:
            self._sync_vars_to_settings()
            self.antiafk.stop()
            self.player.stop()
            if self.recorder.recording:
                self.recorder.stop()
        except Exception:
            pass
        self.destroy()


# Lazy page builders (only constructed on first visit)
NekojomHuBApp._BUILDERS = [
    NekojomHuBApp._page_home,
    NekojomHuBApp._page_launch,
    NekojomHuBApp._page_servers,
    NekojomHuBApp._page_layout,
    NekojomHuBApp._page_monitor,
    NekojomHuBApp._page_presets,
    NekojomHuBApp._page_perf,
    NekojomHuBApp._page_beta,
    NekojomHuBApp._page_settings,
    NekojomHuBApp._page_help,
    NekojomHuBApp._page_macro,
]

HELP_TEXT = """NekojomHuB — Help
==================

HOME (ACCOUNTS)
• + Add ▾ : add one account, paste many lines (username:password or cookies
  such as .ROBLOSECURITY values), or import cookies from a text file.
• To get a cookie: open roblox.com in your browser while logged in, press F12,
  go to Application/Storage → Cookies → www.roblox.com, copy .ROBLOSECURITY.
• Click a row to select it; Ctrl+Click / Ctrl+A selects several; Delete removes.
• Check refreshes the live status of every account (online / in game /
  signed out, Robux, Premium) in the background — the UI never freezes.
• A cookie is a LOGIN — never share it or your exported file.

LAUNCH & SERVERS
• Select accounts on Home, then Launch selected (or Launch all).
• Paste a game link, or set Place ID / Job ID. A Job ID puts many accounts
  into the SAME server. The Servers page fetches real public servers.
• Delay between accounts avoids hammering Roblox; Max windows caps opens.

LAYOUT
• Rows/columns, scale %, gap and margin tile the Roblox windows. The preview
  draws your grid and how many of your accounts fill it. Windows only.

MONITOR / PERF / BETA
• Monitor shows live counts and every account's status. The top bar always
  shows Running, Roblox CPU % and Roblox memory (sampled in the background).
• Perf: CPU priority, minimise all, RAM usage, anti-AFK (needs pynput).
• Beta: auto-relaunch watcher, auto-arrange on window change, FPS preference.

PRESETS, MACRO, SETTINGS
• A preset snapshots accounts + settings + layout (encrypted — never share).
• Macro records mouse + keyboard with timing and plays it back (TinyTask style).
• Settings: dark/light theme, start with Windows, optional master password.
  Accounts are encrypted and stored only on this PC (%LOCALAPPDATA%\\NekojomHuB).

PERFORMANCE NOTES
• Pages are built lazily (only when first opened), the account list is one
  native widget updated in place, and all network/process work runs on
  background threads — so the app stays light and smooth with many accounts.

SAFETY / WARNING
Running multiple Roblox clients and input automation is against Roblox's
rules and CAN get accounts moderated. Use your own accounts at your own
risk, add a verified email + 2-step verification to every account, and
never share cookies. NekojomHuB is not affiliated with Roblox Corporation.

Shortcuts: Ctrl+F search · Ctrl+A select all · Ctrl+O import · Ctrl+L launch · Del delete · F5 refresh status
"""


def main():
    app = NekojomHuBApp()
    if app.winfo_exists():
        app.mainloop()


if __name__ == "__main__":
    main()
