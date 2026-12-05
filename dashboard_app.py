"""Tek dosya Windows uygulamasinin giris noktasi.

Bu dosya PyInstaller EXE icindir. Normal kullanimda opencode_dashboard.py
calistirilmaya devam eder. EXE her zaman LAN modunda acilir, kendi penceresini
acar ve sistem tepsisinde calismaya devam eder.
"""
import base64
import io
import json
import os
import subprocess
import sys
import threading

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

# EXE icin varsayilan: LAN erisimi acik.
sys.argv = [sys.argv[0], "--lan"]


def signal_existing():
    """Baska bir ornek zaten calisiyorsa onu one getir; True ise bu ornek kapanir."""
    import urllib.request
    import opencode_dashboard as od
    try:
        req = urllib.request.Request(
            f"http://localhost:{od.PORT}/api/show",
            data=b"{}", method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status == 200
    except Exception:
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
                if current == exe:
                    return
        except OSError:
            pass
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


def run_window():
    import opencode_dashboard as od

    httpd = od.main(open_browser=False, block=False)
    url = f"http://localhost:{od.PORT}"
    quitting = {"v": False}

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

    # Son pencere konumu/boyutu EXE'nin yaninda saklanir.
    geo_file = os.path.join(od.APP_DIR, "window_geometry.json")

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
    idle = {"timer": None, "maximized": False, "hidden": False}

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
        try:
            window.maximize()
        except Exception:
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

    def on_shown(*a):
        idle["hidden"] = False
        arm_idle()

    def on_restored(*a):
        idle["maximized"] = False
        idle["hidden"] = False
        arm_idle()
        save_geometry()

    def on_maximized(*a):
        idle["maximized"] = True

    def on_moved(*a):
        save_geometry()

    def on_resized(*a):
        save_geometry()

    def show_window(icon=None, item=None):
        try:
            window.show()
            window.restore()
        except Exception:
            pass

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
        if quitting["v"]:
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
        if quitting["v"]:
            return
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

    window.events.closing += on_closing
    window.events.minimized += on_minimized
    window.events.shown += on_shown
    window.events.restored += on_restored
    window.events.maximized += on_maximized
    window.events.moved += on_moved
    window.events.resized += on_resized

    # Ikinci kez acilista var olan pencereyi one getirmek icin kanca.
    od.SHOW_CALLBACK = show_window

    try:
        import pystray
        icon = pystray.Icon(
            "opencode-dashboard",
            _tray_image(),
            "OpenCode Dashboard",
            menu=pystray.Menu(
                pystray.MenuItem("Göster", show_window, default=True),
                pystray.MenuItem("Çıkış", quit_app),
            ),
        )
        icon.run_detached()
    except Exception:
        icon = None

    webview.start(debug=False)
    # Pencere kapatildiysa (destroy) cik.
    if not quitting["v"]:
        quit_app(icon, None)


if __name__ == "__main__":
    ensure_startup()
    if signal_existing():
        sys.exit(0)
    ensure_opencode_running()
    run_window()
