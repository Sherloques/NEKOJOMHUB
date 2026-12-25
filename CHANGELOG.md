# Changelog

## [NEKOJOMHUB build 1.4.8.1] - launch fixes
## [NEKOJOMHUB build 1.4.8.2] - one-click launch
## [NEKOJOMHUB build 1.4.8.3] - rejoin, anti-AFK, duplicate accounts
## [NEKOJOMHUB build 1.4.8.4] - Thai language
## [NEKOJOMHUB build 1.4.8.5] - quick on/off toggles
## [NEKOJOMHUB build 1.4.8.6] - closing the app leaves games running
## [NEKOJOMHUB build 1.4.8.7] - red & black theme + logo
## [NEKOJOMHUB build 1.4.8.8] - renamed to NEKOJOMHUB
## [NEKOJOMHUB build 1.4.8.9] - Home logo layout fix
## [NEKOJOMHUB build 1.4.8.10] - new logo + shop Discord
## [NEKOJOMHUB build 1.4.8.11] - Thai explanations everywhere + Ko-fi
## [NEKOJOMHUB build 1.4.8.12] - developer coffee button + smoother UI
- The coffee button in Settings is renamed to "ค่ากาแฟผู้พัฒนา" (it still opens https://ko-fi.com/nekojom).
- Smoother UI: the activity-log expand/collapse now runs on the shared animation clock instead of a 15ms timer (even frames, no judder); the whole window and the macro recorder are double-buffered, so sliding pages/cards repaint without tearing or flicker; the 2-second live refresh now only repaints list rows / account cards / status labels whose value actually changed (and no longer re-measures unchanged pills), so many-account lists stop hitching every refresh.
- Every round (i) tooltip explanation is translated to Thai when Thai is selected (148 long explanations that previously fell back to English). The Help page body text (59 paragraphs and headings) is translated to Thai too - body text now goes through the same language table.
- Coffee/donation link changed everywhere to https://ko-fi.com/nekojom - Settings button is now "ค่ากาแฟผู้พัฒนา", and site/index.html, README.md and README.txt point there. The previous coffee-page links are gone.
- The old upstream program name is replaced by NEKOJOMHUB in all user-visible text and bundled files (the only remaining occurrences are the original project's GitHub URLs kept as credit). The FPS-cap/volume backup file next to Roblox's settings is renamed to the .nekojomhub-backup suffix (a backup file with the old suffix, if present, is harmless and can be deleted or kept for manual restore).
- Site page Discord links (3 places that still pointed at the upstream server) now point to the shop: https://discord.gg/nexplaygamestore99.
- Logo replaced with the new NEKOJOMHUB artwork (title bar, Home page, exe icon, embedded resource rebuilt from it).
- All Discord links now point to the shop: https://discord.gg/nexplaygamestore99 (top-bar Discord icon, Settings button, Rich Presence button). New "ร้านเติมโร" button on the Home page opens the shop Discord in one click.

- The Home page logo no longer overlaps the three step cards: it sits in the header band above them (cards moved down), with a transparent background so no rectangle shows around the artwork. The three welcome steps are translated to Thai as well.

- The program is renamed from NekojomHuB to NEKOJOMHUB everywhere it is displayed: window title, top bar, welcome texts, dialogs, Discord presence/webhooks, assembly title, exe file name (NEKOJOMHUB.exe), installer and zip names.
- Deliberately NOT renamed (internal compatibility): the DPAPI entropy bytes and the macro file header keep their legacy "NekojomHuB" values, so existing accounts.dat files and .rmacro files keep working. The %APPDATA% data folder name is case-only, so no account data moves.

- Whole UI recoloured red & black (light theme: red & white): accent #E11D2E, near-black backgrounds, red selection tint, red/grey avatar fallback colours.
- The NEKOJOM logo is now in the app: top-left of the title bar, large on the Home page, and as the exe icon (app.ico regenerated from the logo). The logo is embedded in the exe (/resource:logo.png,NEKOJOMHUB.logo.png) with logo.png next to the exe as fallback.

- Closing NEKOJOMHUB no longer closes the Roblox windows: games keep running and stay logged in (previously every close killed all Roblox processes). Opt back into the old clean-slate behaviour with Settings > "Close the Roblox windows when NEKOJOMHUB closes" (off by default).

- Home page now has "Quick on/off:" checkboxes for Auto-Rejoin and Anti-AFK - flip them without opening Settings. They stay in sync with the Settings page checkboxes and save immediately.

- Full Thai UI: 427 translations covering every page (Home, Launch, Servers, Layout, Monitor, Presets, Perf, Beta, Settings, Help headings, dialogs and menus). Label/checkbox/radio/menu factories now translate centrally, like buttons always did.
- Thai is the default language now (new installs, and a one-time switch for installs still on English). Switch back any time in Settings > Language. Long hover explanations (i) and Help body text still fall back to English where untranslated.

- Auto-Rejoin ON by default: when a client closes/crashes or the account is kicked out (or lands in the wrong place/server), the watcher closes it and relaunches into the same game/server (same Job ID).
- Anti-AFK ON by default (mouse nudge every 10 min).
- Duplicate launches ON by default: the same account can be opened again and again - every launch gets a fresh ticket + tracker, so a second window never closes/reuses the first.
- Existing installs get these switched on once (FeaturesDefaultsV3 migration); all can be turned off in Settings.

- Launch with no Place ID now opens the Roblox app directly, logged into the account (no game needs to be typed first). Pressing Launch with nothing selected launches the first listed account automatically.
- New "OPEN GAME - One Click Launch.bat" starts the app with --launch and opens the first account's game (or the Roblox app) immediately.

- Activity log now opens automatically when a launch starts, and a failed launch shows a warning dialog instead of failing silently in the collapsed log.
- Cookies pasted as ".ROBLOSECURITY=<value>" (whole header) are normalized automatically.
- Falls back to launching RobloxPlayerBeta.exe directly when the roblox-player: handler is missing/legacy; clearer errors when Roblox is not installed.

All notable changes to NEKOJOMHUB. Newest first. Versions link to their release.

## [v1.4.8](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.8)

Mostly a stability update — logging in and launching are smoother, and your account list is much better protected.

**New**
- **Update shield (Beta, off by default).** Keeps its own Roblox copy per version and blocks the installer, so a Roblox update can't disturb your setup.
- **Pick your login browser** — Edge, Chrome or your default browser (Firefox isn't supported).
- **Discord bot improvements** — clearer guidance on the Message Content Intent, a test button, `@bot` commands, channel links are now allowed, and old commands are no longer re-run.

**Login & accounts**
- **403 errors now show the right reason** instead of almost always saying "locked".
- **More retries and a bit more time between login requests**, so fewer logins fail.

**Launching**
- Starting two accounts at once **no longer breaks each other's download**.
- **TLS 1.2 is set right at startup** — fixes connection / SSL errors (including the in-app update check).

**Account list safety**
- If your account list is empty or corrupted, the app now offers to **restore it from a backup**.
- Empty lists are **no longer saved as a backup**, and the largest backup is kept.
- **Safer saving** via `accounts.dat.bak`.
- A clearer message when the list **starts empty**.

## [v1.4.7](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.7)

- **Lower CPU use while idle.** The GPU usage meter used to keep a background sampler polling Windows' performance counters every few seconds for as long as NEKOJOMHUB was open — even with no Roblox running — which showed up as steady CPU use when the app was just sitting in the tray. It now runs only while you actually have Roblox clients open and shuts down when the last one closes, so an idle NEKOJOMHUB drops back to near-zero CPU. No change to the numbers shown while accounts are running.

## [v1.4.6](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.6)

- **New: control your whole farm from Discord — even from your phone.** The Discord bot is now a full remote-control console, not just screenshots. Type `!status` (who's running), `!launch <name|all>`, `!stop <name|all>`, `!relaunch <name|all>`, `!cap <MB|off>`, `!shot` or `!help` in the channel the bot watches, and NEKOJOMHUB does it and replies. Unlike other tools' remote control, it drives NEKOJOMHUB itself (nothing is injected into Roblox) and never exposes your cookies. Use a **private** channel — anyone who can post there can launch/stop your accounts. Settings → Discord bot (remote control).

## [v1.4.5](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.5)

- **Much better behaviour when Roblox auto-updates.** When Roblox installs an update it closes the old clients and has no window for a while, which used to look like a crash: the watcher relaunched into the half-installed update, launches "failed" after 60s, and the crash breaker gave up. Now NEKOJOMHUB detects an update in progress and (1) pauses the watcher until it finishes, then brings your accounts back, (2) keeps waiting for a launching client instead of failing at 60s, and (3) holds the next account in a batch until the update is done — so one update no longer takes your whole farm down.
- **New (Beta): set the in-game volume on every launch.** Works like the FPS cap — NEKOJOMHUB writes Roblox's master volume into its settings file right before each account starts, so every window opens at the volume you pick (0 = muted, great for a wall of alts). Find it under Beta → In-game volume.

## [v1.4.4](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.4)

- **Fixed per-account private servers with new Roblox share links.** Roblox now hands out new-style share links (`roblox.com/share?code=...&type=Server`) that contain no place ID. A share link saved on an account is now resolved with that account's own login at launch, converted to the classic link and saved, so the account joins its own private server instead of silently falling back to the Launch page's game.
- If an account's share link can't be opened (the account isn't the owner and wasn't invited), that account is now skipped with a clear reason in the log instead of being sent to the wrong game.
- An account's own saved game / private server now always takes priority over the Launch page choice (when "use saved game per account" is on), including when the page is set to Private server or Follow player.
- The account card no longer warns "No Place ID found" for a valid share link.

## [v1.4.3](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.3)

- Updated the donate link to the project's Ko-fi page (ko-fi.com/nekojom in NEKOJOMHUB builds).

## [v1.4.2](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.2)

- **Run lighter when minimized** — while minimized to the taskbar NEKOJOMHUB lowers its own process priority, releases unused memory and skips on-screen refreshes. The watcher/auto-relaunch, Discord alerts, live status and screenshots keep running. On by default (Settings → Interface).
- **Account screenshots to Discord** — post a labelled grid of all running account windows:
  - **Every X minutes** (off by default), with a *Send one now* button.
  - **On demand via a Discord bot command** — type `!shot` (or `!screenshot` / `!accounts`) in a channel and the bot replies with the screenshot. Polls the REST API; no "Message Content" intent needed.
- **Privacy fix** — the support bundle now correctly masks the webhook URL (an old check never matched) and the new bot token.

## [v1.4.0](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.4.2)

- Merged community features (PR #1 by curv3ball): **Beta tab**, **per-window RAM cap** with an auto-prober that measures the lowest safe cap, **GPU metering**, **live Discord status embed** with a CPU/RAM chart, **one-click support bundle**, layout sorting and a borderless draggable window.
- Clearer messages: the "could not start Roblox" error now hints to install Roblox; the multi-instance chip suggests restarting the PC.
- The support bundle reports the real app version.

## v1.3.8

- Simpler UI: vertical sidebar with Settings/Help pinned at the bottom, collapsible activity log. Fixed the accounts filter/footer clipping and Home card sizing.

## v1.3.7

- Anti-AFK moves the cursor to the window centre before the nudge, then restores it.

## v1.3.6

- Identify the Roblox client by its account tracker id (command line); added launch diagnostics.

## v1.3.5

- Re-attach to a reused background Roblox process, so a relaunch after you close a window manually registers correctly.

## v1.3.4

- Fixed an instance-tracking race (the new Roblox PID is now polled on the UI thread).

## v1.3.3

- Discord Rich Presence, a welcome Home tab, smooth button animations and a wrapping tab bar.

## v1.1.4

- Launch PID detection runs fully off the UI thread — fixes preset/launch stalls.

## v1.1.3

- Update check (notify-only), at startup and on demand.

## v1.1.2

- Presets no longer overwrite your settings. Fixed a launch pump stall, a wheel-scroll trap, the RAM-clean prompt and toolbar overflow.

## [v1.1.0](https://github.com/Roblox-MultiHub/Roblox-MultiHub/releases/tag/v1.1.0)

- First public release line: Discord alerts, Max alts, Monitor, crash breaker, installer, translations (i18n) and a CI build.
