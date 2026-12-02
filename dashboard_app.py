"""Tek dosya Windows uygulamasinin giris noktasi.

Bu dosya PyInstaller EXE icindir. Normal kullanimda opencode_dashboard.py
calistirilmaya devam eder. EXE her zaman LAN modunda acilir, kendi penceresini
acar ve sistem tepsisinde calismaya devam eder.
"""
import base64
import io
import os
import subprocess
import sys
import threading

# EXE icin varsayilan: LAN erisimi acik.
sys.argv = [sys.argv[0], "--lan"]


def ensure_opencode_running():
    """OpenCode zaten acik degilse masaustu uygulamasini baslat (sessiz)."""
    exe = os.path.join(os.environ.get("LOCALAPPDATA", ""),
                       "Programs", "ai.opencode.desktop", "OpenCode.exe")
    if not os.path.exists(exe):
        return
    try:
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq OpenCode.exe"],
            capture_output=True, text=True, timeout=6,
        ).stdout.lower()
        if "opencode.exe" not in out:
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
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

    window = webview.create_window(
        "OpenCode Dashboard",
        url,
        width=1280,
        height=820,
        min_size=(900, 600),
        background_color="#FAF9F7",
    )

    def show_window(icon=None, item=None):
        try:
            window.show()
            window.restore()
        except Exception:
            pass

    def quit_app(icon=None, item=None):
        quitting["v"] = True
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
        try:
            window.hide()
        except Exception:
            pass
        return False

    def on_minimized():
        if not quitting["v"]:
            try:
                window.hide()
            except Exception:
                pass

    window.events.closing += on_closing
    window.events.minimized += on_minimized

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
    ensure_opencode_running()
    run_window()
