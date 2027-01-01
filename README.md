<p align="right"><a href="README.tr.md">🇹🇷 Türkçe</a> · <b>🇬🇧 English</b></p>

<p align="center">
  <img src="docs/kapak.jpg" alt="Night palace" width="100%">
</p>

<h1 align="center">OpenCode Failover Dashboard</h1>

<p align="center"><i>Switches model only on a real quota error.</i></p>

<p align="center">
  <a href="https://github.com/balyiyen/opencode-failover-dashboard/releases/latest"><img alt="" src="https://img.shields.io/badge/Windows-EXE-0078D4?logo=windows&logoColor=white&style=flat-square"></a>
  <a href="https://github.com/balyiyen/opencode-failover-dashboard/releases/latest"><img alt="" src="https://img.shields.io/badge/Android-APK-3DDC84?logo=android&logoColor=white&style=flat-square"></a>
  <img alt="" src="https://img.shields.io/badge/runs%20locally-c9a24a?style=flat-square">
</p>

<p align="center"><img src="docs/ayrac.svg" alt="" width="360"></p>

A local dashboard for [OpenCode](https://opencode.ai) that watches your chats and
automatically moves them to the next working model **only when a quota/limit
error is confirmed** (HTTP 402/429 or an explicit free-usage/credit message).
Timeouts, network drops and other provider errors never change your model.

Everything runs on your own machine. The dashboard talks only to the local
OpenCode server and never sends your data to a third-party service.

![Dashboard view](docs/dashboard.jpeg)

> **Status:** experimental. The OpenCode HTTP API it uses is still marked
> experimental upstream, so endpoints may change between OpenCode releases.

## ✨ Features

- 🔁 **Automatic failover** – watches every recent chat. When a model hits a
  quota/limit, the next model that has not failed today is applied directly to
  the chat that failed (even if you picked the model manually); no separate test
  chat is opened. The chat's response confirms whether that model has quota.
  Your model is never changed before sending or when there is no error. A new
  candidate is never marked "quota exhausted" because of a transient/server/abort
  error.
- 📨 **Real retry, not a duplicate** – on a quota/limit error the last
  *unanswered* user message is reverted and re-sent with the new model.
  Completed messages are never re-sent. If you send a newer message while a
  failover is running, the old message is not re-sent.
- 🖼️ **Media-aware failover** – when the failed message contains an image,
  audio, or video attachment, only media-capable models are considered. Your
  model is not switched before you press send; the model you picked is tried
  first.
- 🏷️ **Quality scores, pinning and auto-sort** – each model shows an estimated 0–100
  coding quality score. Drag and drop to change the failover order or click 📌 to
  pin a model; **Auto sort** sorts the rest by score while pinned models stay in
  place. Optionally set your own JSON score source URL and enable daily auto-sort.
- ✅ **Chat-proven models count as working** – a model that replies in normal use
  is marked as working in the panel without waiting for a separate test (unless
  there is same-day quota evidence, which is preserved).
- 🧠 **Daily quota reset** – failure/quota marks are day-scoped: with no record
  for the current day, every model is treated as having quota again. A model
  that failed today is skipped; if the whole list is exhausted, today's marks
  are reset once and the list is tried again.
- ⚡ **Instant next model** – models without a failure record today are assumed
  available and applied directly, without a probe in a separate chat. Errors are
  scanned about every 3 seconds and a cooldown never delays a new error in
  another chat.
- 🌐 **TR / EN interface** – 🇹🇷/🇬🇧 buttons at the top of the dashboard switch
  every visible text; your choice is remembered in the browser. Error labels
  (quota, rate limit, API key, access, missing model, server error, timeout) are
  plain and localized.
- 🔎 **Search and smart filters** – search models or chats; show only free or
  media-capable models. 📊 A KPI strip and a switch timeline make the state
  readable at a glance.
- 📱 **Mobile layout** – tabbed navigation on phones, ▲/▼ or ☰ reordering with
  large touch targets. 🌙/☀️ theme switcher and short toast notifications are
  included; preferences are stored in the browser. The dashboard follows the
  system theme by default; a manual choice persists across restarts.
- 🪟 **Desktop window and tray** – the EXE opens its own window. Closing it keeps
  the app running in the system tray while monitoring continues; only tray →
  **Exit** quits. Windows shutdown/logoff is never blocked. It reopens at its last position, fills the screen after
  15 seconds without a click (taskbar stays visible), and background commands
  never flash a console window.
- 🚀 **Starts with Windows** – the EXE adds itself to the Windows startup list.
  You can disable it any time from Task Manager → Startup and the app respects
  that choice. Launching it a second time just brings the existing window to
  the front instead of opening another one.
- 📱 **Phone/LAN access (optional)** – start with `--lan` to open the dashboard
  from another device on your network.
- 📦 **No extra dependencies** – Python standard library only.
- 🔄 **Automatic updates** – the Windows EXE checks for a new version shortly after launch and every hour, downloads and installs it silently, and restarts itself; a short toast/tray notice shows it is updating. Turn it off with the **Auto-update** switch in the Update dialog, or press **Update** to do it in one click. In the phone app's update dialog, **Update PC** and **Update phone** let you update the PC and the phone app separately by hand; the phone button downloads the APK and opens the installer.
- 🔑 **Add API (new)** – open **Add API** in the sidebar and enter only the base URL and API key. Model lists of known providers are fetched from their `/models` endpoint and picked from a dropdown (no typos); you can also type a model by hand. **Save** makes the panel open a chat in OpenCode, add the provider to the config through that chat, test it with `selamün aleyküm, sen kimsin?` and show the result. If the test fails, the same chat asks the panel's last working model to explain the cause and fix in 1–2 sentences. Added APIs are listed on the right; **Test** and **Delete** also run through a chat, which is deleted when the job finishes.

![Add API page](docs/api-add.jpeg)

## Requirements

- Windows 10/11
- Microsoft Edge WebView2 Runtime (preinstalled on Windows 10/11; if missing, the panel opens in your default browser automatically with no extra install; you can still install it from the tray's **WebView2 setup** item)
- Python 3.10 or newer
- OpenCode desktop app (the dashboard reads the local OpenCode server)

The paths and the process handling are Windows-specific. The core API logic
could be ported, but that is not supported out of the box.

## Quick start

1. Install and start OpenCode. Open at least one chat once so the local server
   and `~/.config/opencode/service.json` exist.
2. Download or clone this repository.
3. Run:

   ```bat
   python opencode_dashboard.py
   ```

4. Open <http://localhost:8089>.

### 🖱️ One-click Windows (EXE)

Download the [latest EXE](https://github.com/balyiyen/opencode-failover-dashboard/releases/latest) and **double-click it**. The file name includes the version (e.g. `OpenCode.Dashboard-1.6.2.exe`), and the same version appears in the EXE's **Properties → Details**. No Python,
terminal, or dependencies are needed: it opens its own window, starts
OpenCode if it is closed, and enables LAN access. Its state and window position are stored in `%LOCALAPPDATA%\OpenCodeDashboard`, not on the Desktop.
Closing the window leaves the app running in the tray; use tray → **Exit** to quit.

To rebuild from source: `python -m PyInstaller "OpenCode Dashboard.spec"` (the spec embeds the version from `APP_VERSION`).

### 📲 Phone (APK)

Download the [latest APK](https://github.com/balyiyen/opencode-failover-dashboard/releases/latest) to your phone, open it, allow installation
from unknown sources, and install. On first launch the app scans the local
network (and the Tailscale network, if active) for the dashboard and saves the
address automatically; when the PC's IP changes, a connection error triggers a
fresh scan. Use **Find server** in the menu to scan manually or **Address** to
enter it by hand (e.g. `http://192.168.1.50:8089` or a Tailscale address such as
`http://100.64.0.10:8089`). Keep the dashboard running and use the same Wi-Fi or
Tailscale.

Screens from the phone layout (390×844):

| Dashboard | Menu | Chats |
|:---:|:---:|:---:|
| <img src="docs/android-home.png" width="230" alt="Phone dashboard"> | <img src="docs/android-menu.png" width="230" alt="Phone menu"> | <img src="docs/android-chats.png" width="230" alt="Phone chats"> |

The APK is debug-signed (a release signature is needed for Play Store). If you
prefer no install, scan the QR from **📲 Open on phone** and use **Add to Home
screen** in the browser instead.

The dashboard finds the OpenCode CLI automatically:

1. `OPENCODE_CLI` environment variable
2. `%LOCALAPPDATA%\Programs\ai.opencode.desktop\resources\opencode-cli.exe`
3. `opencode-cli` on `PATH`

To start without a console window, use `pythonw.exe`:

```bat
start "" pythonw opencode_dashboard.py
```

## 📖 How it works

1. The watcher polls the local OpenCode server (`http://127.0.0.1:<port>`) and
   reads sessions and messages. It uses the Basic-auth password from
   `~/.config/opencode/service.json`; the password is read locally and is never
   displayed or transmitted anywhere else.
2. When an error is detected, the failing model is marked and the next models
   are tested one by one in an empty temporary session (small token cost).
3. The first working model is applied to the affected chat. If the last user
   message was not answered, it is reverted and re-sent with the new model.
4. Temporary test sessions are deleted afterwards. Leftover empty
   `dashboard-test` sessions under the probe directory are also swept at startup
   and every 5 minutes, so no test chats pile up in the sidebar.

The dashboard only deletes the temporary sessions it creates itself. It does
not delete your chats.

## Media and model selection

The dashboard does **not** change your model while you are sending a message. A
model is only replaced when a quota/limit error is confirmed; timeouts, network
drops and other errors leave the model you picked untouched.

If the failed message contains an image/audio/video attachment, failover only
considers media-capable models. If the chosen model rejects the attachment as
well, the dashboard immediately moves to the next media-capable model in the
same run instead of getting stuck.

If you pick another model while failover is running, that choice is kept and no
automatic change is made. An error from an older turn never overrides the model
of a newly sent message.

## 🔒 Network exposure and security

- By default the dashboard listens on **127.0.0.1 only**.
- Start with `--lan` (or set `DASHBOARD_HOST=0.0.0.0`) to allow phone/LAN
  access. The dashboard has **no authentication**; anyone who can reach the
  port can control it. Only use this on a trusted private network (or
  Tailscale), and use the included firewall script if you need to open the port
  (it allows the local network plus Tailscale `100.64.0.0/10` only).
- **Remote access — OpenTunnel (no setup):** when the EXE starts, the dashboard
  publishes itself over HTTPS through [OpenTunnel](https://opentunnel.xyz) (the
  same tunnel used by the official OpenCode mobile app). If OpenCode mobile is
  already set up on the server, its tunnel identity is shared; otherwise one is
  created automatically on first launch. The **Connect from the internet**
  section in the phone dialog shows a QR/address with a random route name plus an
  auto-generated access token (`?k=...`); tunnel requests without the token get
  HTTP 403. Save the address/QR once in the phone app. When the Android app opens
  the dashboard on Wi-Fi it stores the OpenTunnel address automatically and uses
  it on mobile data instead of the Wi-Fi address (no white screen wait). To
  connect from another phone/friend, copy the OpenTunnel address from the phone
  dialog and paste it into the app's **Address** dialog; the in-app **How to get
  the address?** guide explains the steps. Even when the dashboard cannot be
  reached, the Android app checks GitHub releases: **Update app** in the menu and
  automatic update on launch download the new APK and open Android's own installer
  at the bottom of the screen; just tap **Update** / **Install** there (the app
  and its update dialogs explain the button before opening it).
  Disable with `DASHBOARD_TUNNEL=0`.
- **Remote access — Tailscale (fallback):** install
  [Tailscale](https://tailscale.com/download) on the server/PC and on the phone,
  and sign in with the same account. The dashboard detects the Tailscale IP
  automatically and shows a **Remote via Tailscale** address + QR in the phone
  dialog. On launch or on a connection error the APK scans both the local Wi-Fi
  and the Tailscale network and finds the server by itself. No port forwarding
  or paid plan is needed (Tailscale Personal is free). Never expose the panel
  directly to the public internet without authentication.
- No telemetry, analytics, or external requests. The only network traffic is to
  the local OpenCode server.
- Credentials are read from your local OpenCode config; nothing is hard-coded.
- The local state file contains chat IDs and session metadata. It is listed in
  `.gitignore` and must not be committed.

## Configuration

| Setting | Default | Description |
| --- | --- | --- |
| `--lan` | off | Listen on all interfaces for phone/LAN access |
| `DASHBOARD_HOST` | `127.0.0.1` | Override the bind address |
| `DASHBOARD_PUBLIC_URL` | empty | Custom address shown in the phone QR/URL (e.g. `https://panel.example.com`) |
| `OPENCODE_CLI` | auto | Path to the OpenCode CLI executable |

The port is `8089`.

## Files

| File | Purpose |
| --- | --- |
| `opencode_dashboard.py` | Dashboard, watcher, failover logic, web UI |
| `OpenCode-Dashboard-Opener.bat` | Starts the dashboard and OpenCode without a console |
| `dashboard_firewall.bat` / `.ps1` | Optional Windows Firewall rule for LAN access |
| `LICENSE` | MIT license |

## Limitations

- Model quality scores are estimates, not official benchmarks.
- Automatic failover can consume a small number of tokens while testing models.
- The OpenCode HTTP API is experimental and may change.
- The dashboard controls OpenCode; review the code before running it.

## 📄 License

MIT. See [LICENSE](LICENSE).

<p align="center"><img src="docs/ayrac.svg" alt="" width="360"></p>

<p align="center">
  <b>balyiyen</b> · <a href="https://t.me/yeb_dbm">Telegram</a> · <a href="https://github.com/balyiyen?tab=repositories">More tools</a>
</p>

<p align="center"><sub>Built with vibecoding.</sub></p>

<p align="center"><sub>Cover photo: Topkapı Palace Harem — <a href="https://commons.wikimedia.org/wiki/File:Topkapi_Palace_Harem_Interior_Rococo_Room.jpg">Emirrnk1</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></sub></p>
