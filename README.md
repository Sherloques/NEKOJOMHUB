<p align="center">
  <img src="logo.png" width="340" alt="NEKOJOMHUB logo">
</p>

# NEKOJOMHUB

![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)
<!-- After the first push, add your build badge, e.g.:
![Build](https://github.com/YOUR_USERNAME/NEKOJOMHUB/actions/workflows/build.yml/badge.svg)
-->

**Roblox account manager & multi-instance launcher for Windows** — Thai UI built in
(ภาษาไทยเป็นค่าเริ่มต้น, คู่มือฉบับเต็มภาษาไทยอยู่ที่ [README.th.md](README.th.md)).

Run many Roblox accounts at once from one place: add accounts with a built-in
browser login, launch them into games or private servers, line the windows up in a
grid, and keep them alive with auto-rejoin and anti-AFK — all while your accounts stay
encrypted on your own PC.

## Download (ready to run)

Get the ready-made `NEKOJOMHUB.exe` (or the full zip) from the **Releases** page of
this repository. No installation and nothing else to install — a stock Windows 10/11
already has the .NET Framework the app needs.

> If Windows shows "Windows protected your PC": right-click the ZIP → Properties →
> tick **Unblock** → OK, then extract.

## Build from source

Windows 10/11 (the repo includes the compiler scripts — no .NET SDK needed):

1. Clone or download this repository.
2. Double-click **`START HERE - Build and Run.bat`** (or `Build.bat` to compile only).
   This uses the C# compiler that ships with Windows (`csc.exe`) and produces
   `NEKOJOMHUB.exe` in a few seconds.
3. Run `NEKOJOMHUB.exe`.

GitHub Actions also builds the exe on every push (see the **Actions** tab) — that
build is reproducible from source.

## Features

- **Accounts** — browser login (Edge/Chrome), `username:password` bulk add, paste or
  import cookies, groups, aliases, notes, per-account game/Job ID/FPS cap, live
  online / in-game / expired status, login check at startup.
- **Multi-instance launch** — several Roblox windows at once, one-click launch
  (no Place ID needed to just open the app logged in), private servers, specific
  servers (Job ID), follow-a-player, per-account games, launch delay,
  server browser with player counts / ping / FPS.
- **Window layout** — automatic grids or fixed sizes, tiny windows below Roblox's
  own minimum, gap/scale/margin, pin windows, borderless mode, global hotkeys,
  live preview (Ctrl+Alt+F9/F10/F11).
- **Automation** — auto-rejoin the same game/server when a window dies, anti-AFK
  (mouse-nudge / jump / zoom), duplicate launches of the same account, macro
  recorder with playback options and hotkeys.
- **Performance** — FPS cap, graphics presets and Fast Flags (official allowlist
  only), texture quality, CPU priority, in-game volume, RAM cleaner with optional
  auto-clean, live CPU/RAM monitor per window.
- **Presets** — save and restore a whole setup (accounts, games, window positions,
  settings); run a preset automatically at startup.
- **Discord** — Rich Presence ("Playing NEKOJOMHUB"), optional bot commands and
  webhook alerts/screenshots/status posts — all configured by you, all local.
- **Privacy** — accounts (including logins) are encrypted on your machine (Windows
  DPAPI or your own AES-256 password), automatic backups, and a built-in activity
  log. The auto-updater is disabled in this fork.
- **Languages** — Thai by default; English and Dutch built in, more languages can
  be added as `lang/<code>.json` files in the data folder.
- **Red & black theme** (light theme: red & white) with the NEKOJOMHUB logo, smooth
  animated UI, and a legacy Python/Tkinter version kept in `python/`.

## Support

NEKOJOMHUB is free and stays free. If it saves you time:

- ☕ Ko-fi (ค่ากาแฟผู้พัฒนา): <https://ko-fi.com/nekojom>
- 🛒 Shop Discord (ร้านเติมโร — เติม Robux): <https://discord.gg/nexplaygamestore99>

## Security & warnings

- **A cookie is a password.** Anyone who has it can use the account. Never share
  cookies, never paste them into websites, and keep the app data folder
  (`%APPDATA%\NEKOJOMHUB`) private. See [SECURITY.md](SECURITY.md).
- Running several Roblox clients and automating input **may violate Roblox's Terms
  of Use** and Roblox can change its client at any time. Use your own accounts,
  at your own risk, and enable a verified email + 2-step verification on every
  account.
- This project is not affiliated with Roblox Corporation, Roblox Account Manager,
  or OpenMultiBoxing.

## Credits & license

NEKOJOMHUB is a rebranded fork of
[Roblox-MultiHub](https://github.com/Roblox-MultiHub/Roblox-MultiHub) (v1.4.8):
the C# source in `src/` is the upstream author's work, released under the
**GNU General Public License v3.0** — the full license text is in
[LICENSE](LICENSE) and the upstream changelog/credits are preserved in
[CHANGELOG.md](CHANGELOG.md). Changes in this fork: NEKOJOMHUB branding and logo,
red & black theme, Thai-first UI, shop Discord & Ko-fi links, smoother/double-buffered
UI, and the usability defaults described in the changelog. Under the GPL you may
use, study, share and modify this program — if you redistribute it, keep the license
and this credit.

## Repository layout

```
NEKOJOMHUB/
├── src/                 # C# WinForms source (the app)
├── python/              # legacy Python/Tkinter version, kept alongside
├── installer/           # per-user installer (install.ps1) + Inno Setup script
├── site/                # small project web page (site/index.html)
├── .github/workflows/   # CI build (Windows runner, reproducible exe)
├── Build.bat            # compile NEKOJOMHUB.exe with csc from Windows itself
├── logo.png / app.ico   # branding (embeds into the exe at build time)
└── LICENSE              # GNU GPL-3.0 (upstream, verbatim)
```

Built binaries are **not** committed to this repository — download them from
Releases, or build your own with `Build.bat`.
