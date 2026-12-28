"""Tek dosya Windows uygulamasinin giris noktasi.

Bu dosya PyInstaller EXE icindir. Normal kullanimda opencode_dashboard.py
calistirilmaya devam eder. EXE her zaman LAN modunda acilir, kendi penceresini
acar ve sistem tepsisinde calismaya devam eder.
"""
import base64
import io
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

# EXE icin varsayilan: LAN erisimi acik.
sys.argv = [sys.argv[0], "--lan"]


def log_path():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or "."
    return os.path.join(base, "OpenCodeDashboard", "launch.log")


def log(msg):
    """Pencere acilamadiginda sessiz kalmamak icin basit baslangic gunlugu."""
    try:
        path = log_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            if os.path.getsize(path) > 256 * 1024:
                os.replace(path, path + ".1")
        except OSError:
            pass
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


WEBVIEW2_GUID = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def webview2_installed():
    """Edge WebView2 Evergreen Runtime kurulu mu (pywebview icin zorunlu)."""
    try:
        import winreg

        keys = (
            (winreg.HKEY_LOCAL_MACHINE,
             r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients" "\\" + WEBVIEW2_GUID),
            (winreg.HKEY_LOCAL_MACHINE,
             r"SOFTWARE\Microsoft\EdgeUpdate\Clients" "\\" + WEBVIEW2_GUID),
            (winreg.HKEY_CURRENT_USER,
             r"Software\Microsoft\EdgeUpdate\Clients" "\\" + WEBVIEW2_GUID),
        )
        for root, sub in keys:
            try:
                with winreg.OpenKey(root, sub) as k:
                    pv, _ = winreg.QueryValueEx(k, "pv")
                if pv and str(pv) not in ("", "0.0.0.0"):
                    return True
            except OSError:
                pass
        for d in (r"C:\Program Files (x86)\Microsoft\EdgeWebView\Application",
                  r"C:\Program Files\Microsoft\EdgeWebView\Application"):
            try:
                if os.path.isdir(d) and os.listdir(d):
                    return True
            except OSError:
                pass
    except Exception:
        pass
    return False


WEBVIEW2_PAGE = "https://developer.microsoft.com/microsoft-edge/webview2/"
# Microsoft'un resmi Evergreen Bootstrapper'i (mimariyi kendi secer).
WEBVIEW2_DOWNLOAD = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"

WEBVIEW2_GUIDE_HTML = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>WebView2 kurulumu - OpenCode Dashboard</title>
<style>
  :root { --bg:#faf9f7; --card:#fff; --ink:#1f1d1a; --muted:#6b6560; --line:#e7e2dc;
          --accent:#0b6bcb; --accent2:#0a58a8; }
  * { box-sizing: border-box; }
  body { margin:0; background:var(--bg); color:var(--ink);
         font:16px/1.55 "Segoe UI",system-ui,-apple-system,sans-serif; }
  main { max-width: 760px; margin: 0 auto; padding: 40px 24px 56px; }
  .badge { display:inline-block; font-size:12px; font-weight:600; letter-spacing:.04em;
           text-transform:uppercase; color:var(--muted); background:#f0ece6;
           border:1px solid var(--line); border-radius:999px; padding:5px 12px; }
  h1 { font-size: 30px; line-height:1.2; margin: 14px 0 8px; }
  .lead { color:var(--muted); margin: 0 0 28px; font-size: 17px; }
  .step { display:flex; gap:16px; background:var(--card); border:1px solid var(--line);
          border-radius:14px; padding:18px 20px; margin-bottom:12px; }
  .n { flex:0 0 34px; width:34px; height:34px; border-radius:50%; background:var(--accent);
       color:#fff; display:flex; align-items:center; justify-content:center; font-weight:700; }
  .step h2 { font-size:17px; margin:2px 0 4px; }
  .step p { margin:0; color:var(--muted); }
  .btn { display:inline-flex; align-items:center; gap:8px; margin-top:12px;
         background:var(--accent); color:#fff; text-decoration:none; font-weight:600;
         padding:12px 20px; border-radius:10px; }
  .btn:hover { background:var(--accent2); }
  code { background:#f4f1ec; border:1px solid var(--line); border-radius:6px;
         padding:1px 6px; font-size:14px; }
  .note { margin-top:18px; background:#fff8e6; border:1px solid #f0dfae;
          border-radius:12px; padding:14px 16px; color:#5c4a12; font-size:15px; }
  .alt { margin-top:20px; color:var(--muted); font-size:14px; }
  .alt a { color:var(--accent); }
  svg { display:block; margin-top:12px; max-width:420px; width:100%; height:auto; }
</style>
</head>
<body>
<main>
  <span class="badge">OpenCode Dashboard</span>
  <h1>WebView2 kurulumu</h1>
  <p class="lead">Panel penceresinin açılması için <b>Microsoft Edge WebView2 Runtime</b>
     gerekiyor. Toplam 1-2 dakika.</p>

  <div class="step">
    <div class="n">1</div>
    <div>
      <h2>İndir</h2>
      <p>Şu düğmeye basın; Microsoft'un resmi kurulum dosyası inecek.</p>
      <a class="btn" href="__DL__">&#11015; WebView2'yi indir</a>
    </div>
  </div>

  <div class="step">
    <div class="n">2</div>
    <div>
      <h2>Çalıştır ve kur</h2>
      <p>İndirilen <code>MicrosoftEdgeWebview2Setup.exe</code> dosyasına çift tıklayın,
         <b>Kur</b> düğmesine basın.</p>
      <svg viewBox="0 0 420 168" role="img" aria-label="Kurulum penceresinde Kur düğmesi">
        <rect x="1" y="1" width="418" height="166" rx="12" fill="#ffffff" stroke="#e0dbd4"/>
        <rect x="1" y="1" width="418" height="38" rx="12" fill="#f3f0eb"/>
        <circle cx="26" cy="20" r="8" fill="#0b6bcb"/>
        <text x="44" y="25" font-family="Segoe UI,sans-serif" font-size="13"
              fill="#3b3733">Microsoft Edge WebView2 Runtime</text>
        <text x="24" y="72" font-family="Segoe UI,sans-serif" font-size="13"
              fill="#3b3733">Bu bilgisayara WebView2 Runtime kurulsun mu?</text>
        <rect x="238" y="104" width="156" height="38" rx="8" fill="#0b6bcb"/>
        <text x="316" y="128" text-anchor="middle" font-family="Segoe UI,sans-serif"
              font-size="14" font-weight="600" fill="#ffffff">Kur (Install)</text>
        <path d="M200 123 C 214 123, 220 121, 230 122" stroke="#c0392b"
              stroke-width="2.5" fill="none"/>
        <path d="M232 122 l-9 -4 1 8 z" fill="#c0392b"/>
        <text x="24" y="128" font-family="Segoe UI,sans-serif" font-size="12"
              fill="#c0392b">Buraya basın</text>
      </svg>
    </div>
  </div>

  <div class="step">
    <div class="n">3</div>
    <div>
      <h2>Yeniden başlat</h2>
      <p>Kurulum bitince bu sayfayı kapatın ve <b>OpenCode Dashboard</b>'u yeniden açın.</p>
    </div>
  </div>

  <div class="note"><b>Takılırsanız:</b> Windows "bilinmeyen yayıncı" uyarısı gösterirse
     <b>Ek bilgi &rarr; Yine de çalıştır</b> deyin. Dosya doğrudan Microsoft'un resmi
     bağlantısından iner.</div>
  <p class="alt">Resmi sayfa:
     <a href="__PAGE__">developer.microsoft.com/microsoft-edge/webview2</a></p>
</main>
</body>
</html>
"""


def webview2_guide_path():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or "."
    return os.path.join(base, "OpenCodeDashboard", "webview2-kurulum.html")


def open_webview2_guide():
    """Kisa, gorselli kurulum rehberini tarayicida ac (WebView2 gerektirmez)."""
    try:
        path = webview2_guide_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        html = (WEBVIEW2_GUIDE_HTML
                .replace("__DL__", WEBVIEW2_DOWNLOAD)
                .replace("__PAGE__", WEBVIEW2_PAGE))
        with open(path, "w", encoding="utf-8") as f:
            f.write(html)
        import webbrowser
        webbrowser.open("file:///" + path.replace("\\", "/"))
        log("webview2 rehberi acildi: %s" % path)
        return True
    except Exception as e:
        log("webview2 rehberi acilamadi: %s" % e)
        return False


def _messagebox_yes_no_tr(text, title):
    """Yerel MessageBox; dugmelere her sistem dilinde Evet/Hayir yazar."""
    import ctypes
    from ctypes import wintypes

    u = ctypes.windll.user32
    HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int,
                                  wintypes.WPARAM, wintypes.LPARAM)
    labels = {6: "Evet", 7: "Hayır"}  # IDYES, IDNO

    u.GetDlgItem.restype = ctypes.c_void_p
    u.GetDlgItem.argtypes = [ctypes.c_void_p, ctypes.c_int]
    u.SetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
    u.SetWindowsHookExW.restype = ctypes.c_void_p
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC,
                                    ctypes.c_void_p, ctypes.c_uint]
    u.CallNextHookEx.restype = ctypes.c_ssize_t
    u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                 wintypes.WPARAM, wintypes.LPARAM]
    u.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]

    @HOOKPROC
    def hook(nCode, wParam, lParam):
        if nCode == 5:  # HCBT_ACTIVATE
            for cid, label in labels.items():
                h = u.GetDlgItem(wintypes.HWND(wParam), cid)
                if h:
                    u.SetWindowTextW(wintypes.HWND(h), label)
        return u.CallNextHookEx(None, nCode, wParam, lParam)

    hook_handle = u.SetWindowsHookExW(
        5, hook, None, ctypes.windll.kernel32.GetCurrentThreadId())  # WH_CBT
    try:
        return u.MessageBoxW(
            None, text, title,
            0x00000004 | 0x00000040 | 0x00010000)  # YESNO | ICONINFORMATION | SETFOREGROUND
    finally:
        if hook_handle:
            u.UnhookWindowsHookEx(hook_handle)


def webview2_prompt():
    """WebView2 yoksa sessiz kalma: Turkce Evet/Hayir sor, rehberi ac."""
    try:
        res = _messagebox_yes_no_tr(
            "Panel penceresinin açılması için Microsoft Edge WebView2 Runtime "
            "kurulu olmalı.\n\n"
            "Bu bilgisayarda kurulu değil. Kısa ve görselli kurulum rehberini "
            "açayım mı?\n(1-2 dakika sürer.)",
            "OpenCode Dashboard - WebView2 gerekli")
        log("webview2_prompt: cevap=%s" % res)
        if res == 6:  # IDYES
            open_webview2_guide()
    except Exception as e:
        log("webview2_prompt hata: %s" % e)


def _ver_tuple(v):
    """'1.5.10' -> (1, 5, 10); bilinmeyen -> (0,)."""
    nums = [int(x) for x in re.findall(r"\d+", v or "")][:4]
    return tuple(nums) or (0,)


def _existing_version(base):
    """Calisan ornegin surumu; eski surumlerde (uc nokta yok) bos doner."""
    import urllib.request
    try:
        req = urllib.request.Request(base + "/api/version", method="GET")
        with urllib.request.urlopen(req, timeout=2) as r:
            data = json.loads(r.read() or b"{}")
        return str(data.get("version") or "")
    except Exception:
        return ""


def _port_owner(port):
    """Portu dinleyen islemin PID'i (yoksa None)."""
    try:
        out = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"],
            capture_output=True, text=True, timeout=6,
            creationflags=NO_WINDOW,
        ).stdout
    except Exception:
        return None
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 5 or parts[0].upper() != "TCP":
            continue
        if parts[3].upper() != "LISTENING":
            continue
        if parts[1].endswith(":%d" % port):
            try:
                return int(parts[4])
            except ValueError:
                return None
    return None


def _pid_image(pid):
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "PID eq %d" % pid, "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=6,
            creationflags=NO_WINDOW,
        ).stdout.strip()
    except Exception:
        return ""
    if not out or out.startswith("INFO:") or '"' not in out:
        return ""
    return out.split('","')[0].strip('"').strip().lower()


def _wait_port_closed(port, timeout=8.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        s = socket.socket()
        s.settimeout(0.5)
        try:
            s.connect(("127.0.0.1", port))
        except OSError:
            pass
        else:
            s.close()
            time.sleep(0.25)
            continue
        s.close()
        return True
    return False


def _stop_old_instance(port):
    """Eski OpenCode Dashboard ornegini kapatir; port bosaldiysa True.

    Yalnizca ayni urunun EXE'si kapatilir (imza adi kontrol edilir); baska
    bir uygulama 8089'u kullaniyorsa dokunulmaz.
    """
    pid = _port_owner(port)
    if not pid:
        return False
    name = _pid_image(pid)
    if name != "opencode dashboard.exe":
        log("devralma: 8089 sahibi %r, kapatilmadi" % (name or "?"))
        return False
    log("devralma: eski ornek kapatiliyor pid=%s" % pid)
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True, timeout=10, creationflags=NO_WINDOW,
        )
    except Exception as e:
        log("devralma: taskkill hata %r" % (e,))
        return False
    return _wait_port_closed(port)


def signal_existing():
    """Calisan ornek varsa onu one getir; True ise bu ornek kapanir.

    Surum ayni veya calisan daha yeni -> eski pencere gosterilir.
    Bu kopya daha yeni bir EXE ise eski ornek kapatilir ve yeni surum acilir
    (aksi halde yeni EXE acilinca eski surumun penceresi gorunuyordu).
    """
    import urllib.request
    import opencode_dashboard as od
    base = "http://127.0.0.1:%d" % od.PORT
    try:
        # Var olan ornege on plana gelme izni ver (ikinci ornek on planda).
        try:
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)  # ASFW_ANY
        except Exception:
            pass

        def foreground():
            """Var olan pencereyi one getir; hazirsa True."""
            req = urllib.request.Request(
                base + "/api/show",
                data=b"{}", method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=2) as r:
                if r.status != 200:
                    return False
                try:
                    data = json.loads(r.read() or b"{}")
                except Exception:
                    log("signal_existing: yanit JSON degil, devam")
                    return False
                ok = bool(data.get("ok"))
                log("signal_existing: status=%s ok=%s" % (r.status, ok))
                return ok

        running = _existing_version(base)
        if not running:
            # Gecici bir yavaslama yeni surumu "eski" sanmasin diye tek tekrar.
            time.sleep(0.6)
            running = _existing_version(base)
        if running:
            ours = od.APP_VERSION
            log("signal_existing: calisan=%s bu=%s" % (running, ours))
            if _ver_tuple(running) > _ver_tuple(ours):
                log("signal_existing: calisan daha yeni, kapaniyorum")
                return foreground()
            if _ver_tuple(running) == _ver_tuple(ours):
                return foreground()
            # Bu EXE daha yeni: eski ornegi kapat, kendi penceremizi acariz.
            if getattr(sys, "frozen", False) and _stop_old_instance(od.PORT):
                log("devralma tamam: yeni surum devraldi")
                return False

        # /api/version yok: 1.5.10 oncesi surum calisiyor. Onu one getir;
        # yeni EXE ise eski surumu kapatip devralir.
        if foreground():
            if getattr(sys, "frozen", False) and _stop_old_instance(od.PORT):
                log("devralma tamam (surum noktasi yoktu)")
                return False
            return True
        return False
    except Exception as e:
        log("signal_existing: baglanti yok (%s)" % str(e)[:120])
        return False


def ensure_startup():
    """EXE'yi Windows baslangicina ekle (gorev yoneticisinden kapatilabilir)."""
    if not getattr(sys, "frozen", False):
        return
    try:
        import winreg
        exe = f'"{sys.executable}"'
        run_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        name = "OpenCodeDashboard"
        # Kullanici gorev yoneticisinden devre disi biraktiysa dokunma.
        try:
            approved = (r"Software\Microsoft\Windows\CurrentVersion"
                        r"\Explorer\StartupApproved\Run")
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, approved, 0,
                                winreg.KEY_READ) as k:
                val, _ = winreg.QueryValueEx(k, name)
                if val and (val[0] & 1):
                    return
        except OSError:
            pass
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_path, 0,
                                winreg.KEY_READ) as k:
                current, _ = winreg.QueryValueEx(k, name)
        except OSError:
            current = ""
        if current:
            target = str(current).strip().strip('"')
            # Var olan ve hala gecerli bir kayit varsa kullanici tercihine dokunma.
            # (Ornek kopyadan calistirmak baslangici ele gecirmesin.)
            if current == exe:
                return
            if os.path.isfile(target):
                # Ayni klasorde daha eski bir kopya kayitliysa (orn. sürümlü
                # indirme sonrasi dosya adi degisti) baslangicta eski sürüm
                # acilmasin diye guncel kopyayi yaz. Baska klasordeki kayit
                # kullanici tercihidir; ona dokunulmaz.
                try:
                    same_dir = (
                        os.path.dirname(os.path.abspath(target)).lower()
                        == os.path.dirname(os.path.abspath(sys.executable)).lower()
                    )
                    if not same_dir:
                        return
                    if os.path.getmtime(target) >= os.path.getmtime(sys.executable):
                        return
                except OSError:
                    return
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_path) as k:
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, exe)
    except Exception:
        pass


def ensure_opencode_running():
    """OpenCode zaten acik degilse masaustu uygulamasini baslat (sessiz)."""
    exe = os.path.join(os.environ.get("LOCALAPPDATA", ""),
                       "Programs", "ai.opencode.desktop", "OpenCode.exe")
    if not os.path.exists(exe):
        return
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq OpenCode.exe"],
            capture_output=True, text=True, timeout=6, creationflags=NO_WINDOW,
        ).stdout.lower()
        if "opencode.exe" not in out:
            flags = (getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | NO_WINDOW)
            subprocess.Popen([exe], creationflags=flags)
    except Exception:
        pass


def _tray_image():
    import opencode_dashboard as od
    from PIL import Image
    data = base64.b64decode(od.APP_ICON_PNG_B64)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def _tray_frame(base, kind, t):
    """Tepsi animasyon karesi. kind: 'stop' | 'play', t: 0..1."""
    from PIL import Image, ImageDraw
    img = base.resize((64, 64), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    cx = cy = 47
    r = int(12 + 5 * t)
    color = (220, 38, 38, 255) if kind == "stop" else (22, 163, 74, 255)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color,
              outline=(255, 255, 255, 255), width=3)
    s = int(5 + 3 * t)
    if kind == "stop":
        d.rounded_rectangle((cx - s, cy - s, cx + s, cy + s), radius=2,
                            fill=(255, 255, 255, 255))
    else:
        d.polygon([(cx - s + 1, cy - s), (cx + s + 1, cy), (cx - s + 1, cy + s)],
                  fill=(255, 255, 255, 255))
    return img


def _animate_tray(icon, base, kind, after, frames=7, delay=0.045):
    def run():
        for i in range(frames):
            t = i / max(1, frames - 1)
            try:
                icon.icon = _tray_frame(base, kind, t)
            except Exception:
                pass
            time.sleep(delay)
        try:
            after()
        except Exception:
            pass

    threading.Thread(target=run, daemon=True).start()


def run_browser_mode(od, httpd, url):
    """WebView2 yoksa: paneli varsayilan tarayicida ac, tepsi ve izleme surer.

    Boylece ek kurulum gerekmez; EXE tek basina calisir.
    """
    import urllib.request
    import webbrowser

    quitting = {"v": False}
    tray = {"icon": None, "base": None, "busy": False, "enabled": True}

    def open_panel(icon=None, item=None):
        try:
            webbrowser.open(url)
        except Exception:
            pass

    def _api(path, body=None):
        data = json.dumps(body or {}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{od.PORT}{path}", data=data, method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            return json.loads(r.read() or b"{}")

    def _status():
        with urllib.request.urlopen(
                f"http://127.0.0.1:{od.PORT}/api/status", timeout=3) as r:
            return json.loads(r.read() or b"{}")

    def _apply_tray(enabled):
        tray["enabled"] = enabled
        icon = tray["icon"]
        if icon is None:
            return
        try:
            icon.icon = (tray["base"] if enabled
                         else _tray_frame(tray["base"], "stop", 1.0))
            icon.title = ("OpenCode Dashboard" if enabled else
                          "OpenCode Dashboard - \u0130zleme durduruldu")
        except Exception:
            pass

    def toggle_watch(icon=None, item=None):
        if tray["busy"] or tray["icon"] is None:
            return
        tray["busy"] = True
        target = not tray["enabled"]

        def api_call():
            try:
                if target:
                    _api("/api/watch", {"enabled": True})
                else:
                    _api("/api/stop")
            except Exception:
                pass

        threading.Thread(target=api_call, daemon=True).start()

        def done():
            _apply_tray(target)
            tray["busy"] = False

        _animate_tray(tray["icon"], tray["base"],
                      "play" if target else "stop", done)

    def toggle_label(item):
        return "Ba\u015flat" if not tray["enabled"] else "Durdur"

    def quit_app(icon=None, item=None):
        quitting["v"] = True
        try:
            if icon:
                icon.stop()
        except Exception:
            pass
        try:
            if httpd:
                httpd.shutdown()
        except Exception:
            pass
        os._exit(0)

    od.SHOW_CALLBACK = open_panel

    try:
        import pystray
        base = _tray_image()
        tray["base"] = base
        icon = pystray.Icon(
            "opencode-dashboard",
            base,
            "OpenCode Dashboard",
            menu=pystray.Menu(
                pystray.MenuItem(toggle_label, toggle_watch, default=True),
                pystray.MenuItem("Taray\u0131c\u0131da a\u00e7", open_panel),
                pystray.MenuItem("WebView2 kurulumu", lambda i=None, it=None: open_webview2_guide()),
                pystray.MenuItem("\u00c7\u0131k\u0131\u015f", quit_app),
            ),
        )
        tray["icon"] = icon

        def sync_loop():
            seen = ""
            while not quitting["v"]:
                time.sleep(3)
                if tray["busy"] or tray["icon"] is None:
                    continue
                try:
                    d = _status()
                except Exception:
                    continue
                u = d.get("update") or {}
                st = u.get("status") or ""
                try:
                    if st == "downloading" and seen != "downloading":
                        seen = "downloading"
                        tray["icon"].notify(
                            "Otomatik güncelleme: v%s indiriliyor…" % (u.get("latest") or ""),
                            "OpenCode Dashboard")
                    elif st == "installing" and seen != "installing":
                        seen = "installing"
                        tray["icon"].notify(
                            "Güncelleme kuruluyor, uygulama yeniden başlıyor…",
                            "OpenCode Dashboard")
                except Exception:
                    pass
                enabled = bool(d.get("watch_enabled"))
                if enabled != tray["enabled"]:
                    _apply_tray(enabled)

        threading.Thread(target=sync_loop, daemon=True).start()
        # Ilk acilista paneli varsayilan tarayicida ac.
        open_panel()
        icon.run()
        return
    except Exception as e:
        log("tarayici modu tepsi hatasi: %r" % (e,))

    # Tepsi kurulamadiysa bile paneli tarayicida ac ve sunucuyu ayakta tut.
    open_panel()
    try:
        if httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        pass


def run_window():
    import opencode_dashboard as od

    httpd = od.main(open_browser=False, block=False)
    url = f"http://localhost:{od.PORT}"
    quitting = {"v": False}
    has_webview2 = webview2_installed()
    if os.environ.get("OPENCODE_NO_WEBVIEW2") == "1":
        has_webview2 = False  # teshis: rehberi/uyariyi elle test etmek icin
    log("run_window: httpd=%s port=%s webview2=%s"
        % (bool(httpd), od.PORT, has_webview2))

    if not has_webview2:
        log("webview2 yok: tarayici moduna geciliyor")
        run_browser_mode(od, httpd, url)
        return

    try:
        import webview
    except Exception:
        # Pencere kutuphanesi yoksa tarayiciya dus.
        import webbrowser
        webbrowser.open(url)
        if httpd:
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                pass
        return

    # Son pencere konumu/boyutu LocalAppData altinda saklanir (masaustunde dosya cikmaz).
    geo_file = os.path.join(od.DATA_DIR, "window_geometry.json")
    try:
        os.makedirs(od.DATA_DIR, exist_ok=True)
        legacy_geo = os.path.join(od.APP_DIR, "window_geometry.json")
        if not os.path.exists(geo_file) and os.path.exists(legacy_geo):
            os.replace(legacy_geo, geo_file)
    except Exception:
        pass

    def load_geometry():
        try:
            with open(geo_file, "r", encoding="utf-8") as f:
                g = json.load(f)
            x, y = int(g["x"]), int(g["y"])
            w, h = int(g["width"]), int(g["height"])
            if w >= 640 and h >= 480 and -2000 < x < 8000 and -2000 < y < 8000:
                return x, y, w, h
        except Exception:
            pass
        return None, None, 1280, 820

    def work_area():
        try:
            import ctypes

            class RECT(ctypes.Structure):
                _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                            ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

            r = RECT()
            ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)
            return r.left, r.top, r.right, r.bottom
        except Exception:
            return None

    def sane_geometry(x, y, w, h):
        """Maximize edilmis kareleri 'son konum' olarak kaydetme."""
        if x is None or y is None or w < 640 or h < 480:
            return False
        wa = work_area()
        if wa and w >= (wa[2] - wa[0]) - 8 and h >= (wa[3] - wa[1]) - 8:
            return False
        return True

    px, py, pw, ph = load_geometry()
    idle = {"timer": None, "maximized": False, "hidden": False, "minimized": False}

    def bring_to_front():
        """Pencereyi gercekten one getir; kucultulmusse geri yukle."""
        try:
            import ctypes

            u = ctypes.windll.user32
            hwnd = u.FindWindowW(None, "OpenCode Dashboard")
            if not hwnd:
                return
            if u.IsIconic(hwnd):
                u.ShowWindow(hwnd, 9)  # SW_RESTORE
            flags = 0x0001 | 0x0002  # SWP_NOSIZE | SWP_NOMOVE
            # Kisa sure en uste al: on plan izni reddedilse bile gorunur olsun.
            u.SetWindowPos(hwnd, ctypes.c_void_p(-1), 0, 0, 0, 0, flags)  # TOPMOST
            u.SetWindowPos(hwnd, ctypes.c_void_p(-2), 0, 0, 0, 0, flags)  # NOTOPMOST
            u.SetForegroundWindow(hwnd)
        except Exception:
            pass

    def save_geometry():
        if idle["maximized"] or quitting["v"]:
            return
        try:
            x, y, w, h = int(window.x), int(window.y), int(window.width), int(window.height)
            if sane_geometry(x, y, w, h):
                with open(geo_file, "w", encoding="utf-8") as f:
                    json.dump({"x": x, "y": y, "width": w, "height": h}, f)
        except Exception:
            pass

    def _idle_maximize():
        if quitting["v"] or idle["hidden"] or idle["maximized"]:
            return
        idle["maximized"] = True
        log("idle_maximize basladi")
        try:
            window.maximize()
            log("idle_maximize tamam")
        except Exception as e:
            log("idle_maximize hata: %r" % (e,))
            idle["maximized"] = False

    def arm_idle():
        """Son tıklamadan 15 sn sonra pencereyi kapla moduna al."""
        try:
            if idle["timer"]:
                idle["timer"].cancel()
        except Exception:
            pass
        if quitting["v"]:
            return
        idle["timer"] = threading.Timer(15.0, _idle_maximize)
        idle["timer"].daemon = True
        idle["timer"].start()

    class Api:
        def activity(self):
            arm_idle()
            return True

    window = webview.create_window(
        "OpenCode Dashboard",
        url,
        width=pw,
        height=ph,
        x=px,
        y=py,
        min_size=(900, 600),
        background_color="#FAF9F7",
        js_api=Api(),
    )

    # Windows kapanma/oturum kapatma sirasinda pencereyi tepsiye gizleyip
    # kapatmayi ENGELLEME: bu durumda kapanmaya izin ver.
    session = {"ending": False}
    _session_handler = None
    try:
        import clr
        clr.AddReference("System")
        from Microsoft.Win32 import SystemEvents

        def _on_session_ending(sender, e):
            session["ending"] = True
            try:
                log("session_ending: %s" % str(getattr(e, "Reason", "")))
            except Exception:
                pass

        _session_handler = _on_session_ending
        SystemEvents.SessionEnding += _on_session_ending
    except Exception as e:
        log("session_ending kancasi kurulamadi: %r" % (e,))

    def on_shown(*a):
        log("on_shown")
        idle["hidden"] = False
        idle["minimized"] = False
        arm_idle()

    def on_restored(*a):
        log("on_restored")
        idle["maximized"] = False
        idle["hidden"] = False
        idle["minimized"] = False
        arm_idle()
        save_geometry()

    def on_maximized(*a):
        log("on_maximized")
        idle["maximized"] = True
        idle["minimized"] = False

    def on_moved(*a):
        save_geometry()

    def on_resized(*a):
        save_geometry()

    def show_window(icon=None, item=None):
        try:
            window.show()
        except Exception:
            pass
        try:
            # Son normal konumu geri yukle; maximize/kapla modunu koru.
            if idle["maximized"]:
                window.maximize()
            else:
                x, y, w, h = load_geometry()
                if sane_geometry(x, y, w, h):
                    window.move(x, y)
                    window.resize(w, h)
        except Exception:
            pass
        # Kucultulmus pencereyi show() tek basina acmaz; en son one getir.
        bring_to_front()
        idle["minimized"] = False
        idle["hidden"] = False
        arm_idle()

    def quit_app(icon=None, item=None):
        save_geometry()
        quitting["v"] = True
        try:
            if idle["timer"]:
                idle["timer"].cancel()
        except Exception:
            pass
        try:
            if icon:
                icon.stop()
        except Exception:
            pass
        try:
            window.destroy()
        except Exception:
            pass
        try:
            if httpd:
                httpd.shutdown()
        except Exception:
            pass
        os._exit(0)

    def on_closing():
        log("on_closing")
        if quitting["v"] or session["ending"]:
            return True
        save_geometry()
        idle["hidden"] = True
        try:
            if idle["timer"]:
                idle["timer"].cancel()
        except Exception:
            pass
        try:
            window.hide()
        except Exception:
            pass
        return False

    def on_minimized(*a):
        log("on_minimized")
        if quitting["v"]:
            return
        idle["hidden"] = True
        idle["minimized"] = True
        try:
            if idle["timer"]:
                idle["timer"].cancel()
        except Exception:
            pass
        try:
            window.hide()
        except Exception:
            pass

    window.events.closing += on_closing
    window.events.minimized += on_minimized
    window.events.shown += on_shown
    window.events.restored += on_restored
    window.events.maximized += on_maximized
    window.events.moved += on_moved
    window.events.resized += on_resized

    # Ikinci kez acilista var olan pencereyi one getirmek icin kanca.
    od.SHOW_CALLBACK = show_window

    import urllib.request

    tray = {"icon": None, "base": None, "busy": False, "enabled": True}

    def _api(path, body=None):
        data = json.dumps(body or {}).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{od.PORT}{path}", data=data, method="POST",
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            return json.loads(r.read() or b"{}")

    def _status():
        with urllib.request.urlopen(
                f"http://127.0.0.1:{od.PORT}/api/status", timeout=3) as r:
            return json.loads(r.read() or b"{}")

    def _apply_tray(enabled):
        tray["enabled"] = enabled
        icon = tray["icon"]
        if icon is None:
            return
        try:
            icon.icon = (tray["base"] if enabled
                         else _tray_frame(tray["base"], "stop", 1.0))
            icon.title = ("OpenCode Dashboard" if enabled else
                          "OpenCode Dashboard - \u0130zleme durduruldu")
        except Exception:
            pass

    def toggle_watch(icon=None, item=None):
        """Tepsi simgesine tiklayinca izlemeyi durdur/baslat (animasyonlu).

        Animasyon hemen baslar; sunucu cagrisi paralel calisir (hizli tepki).
        """
        if tray["busy"] or tray["icon"] is None:
            return
        tray["busy"] = True
        target = not tray["enabled"]

        def api_call():
            try:
                if target:
                    _api("/api/watch", {"enabled": True})
                else:
                    _api("/api/stop")
            except Exception:
                pass

        threading.Thread(target=api_call, daemon=True).start()

        def done():
            _apply_tray(target)
            tray["busy"] = False

        _animate_tray(tray["icon"], tray["base"],
                      "play" if target else "stop", done)

    def toggle_label(item):
        return "Ba\u015flat" if not tray["enabled"] else "Durdur"

    try:
        import pystray
        base = _tray_image()
        tray["base"] = base
        icon = pystray.Icon(
            "opencode-dashboard",
            base,
            "OpenCode Dashboard",
            menu=pystray.Menu(
                pystray.MenuItem(toggle_label, toggle_watch, default=True),
                pystray.MenuItem("Göster", show_window),
                pystray.MenuItem("Çıkış", quit_app),
            ),
        )
        tray["icon"] = icon
        icon.run_detached()

        # Simgeyi gercek izleme durumuyla senkron tut (panelden durdurulunca da).
        # Otomatik guncelleme baslarken tepside kisa bir bildirim goster.
        def sync_loop():
            seen = ""
            while not quitting["v"]:
                time.sleep(3)
                if tray["busy"] or tray["icon"] is None:
                    continue
                try:
                    d = _status()
                except Exception:
                    continue
                u = d.get("update") or {}
                st = u.get("status") or ""
                try:
                    if st == "downloading" and seen != "downloading":
                        seen = "downloading"
                        tray["icon"].notify(
                            "Otomatik güncelleme: v%s indiriliyor…" % (u.get("latest") or ""),
                            "OpenCode Dashboard")
                    elif st == "installing" and seen != "installing":
                        seen = "installing"
                        tray["icon"].notify(
                            "Güncelleme kuruluyor, uygulama yeniden başlıyor…",
                            "OpenCode Dashboard")
                except Exception:
                    pass
                enabled = bool(d.get("watch_enabled"))
                if enabled != tray["enabled"]:
                    _apply_tray(enabled)

        threading.Thread(target=sync_loop, daemon=True).start()
    except Exception:
        icon = None

    webview.start(debug=False)
    log("webview.start dondu")
    # Pencere kapatildiysa (destroy) cik.
    if not quitting["v"]:
        quit_app(icon, None)


if __name__ == "__main__":
    try:
        import opencode_dashboard as od
        log("start v%s frozen=%s exe=%s"
            % (od.APP_VERSION, bool(getattr(sys, "frozen", False)), sys.executable))
        ensure_startup()
        if signal_existing():
            log("mevcut ornek one getirildi; bu ornek kapaniyor")
            sys.exit(0)
        # Guncelleme sonrasi kalan eski EXE yedegini temizle (.bak).
        if getattr(sys, "frozen", False):
            try:
                bak = sys.executable + ".bak"
                if os.path.exists(bak):
                    os.remove(bak)
                    log("eski guncelleme yedegi silindi: %s" % bak)
            except Exception as e:
                log("yedek temizleme hatasi: %r" % (e,))
        ensure_opencode_running()
        run_window()
        log("run_window bitti")
    except SystemExit:
        raise
    except Exception:
        import traceback
        log("FATAL:\n" + traceback.format_exc())
        if getattr(sys, "frozen", False):
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(
                    None,
                    "OpenCode Dashboard baslatilamadi.\n\nAyrintilar: %s" % log_path(),
                    "OpenCode Dashboard", 0x00000010 | 0x00010000)
            except Exception:
                pass
        raise
