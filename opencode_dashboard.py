import os
import re
import io
import json
import sys
import time
import base64
import hmac
import socket
import sqlite3
import threading
import subprocess
import webbrowser
import http.server
import socketserver
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime
from html import escape as _html_escape

# Arka planda calisan konsol komutlari icin pencere acilmasini engelle.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def esc(value):
    """HTML'e basilan dinamik metinleri kacir (sohbet basligi, hata metni vb.)."""
    return _html_escape(str(value if value is not None else ""), quote=True)

PORT = 8089
# Guvenli varsayilan: sadece bu bilgisayar. Telefon/LAN erisimi icin --lan.
HOST = os.environ.get("DASHBOARD_HOST", "").strip() or ("0.0.0.0" if "--lan" in sys.argv else "127.0.0.1")
# EXE (PyInstaller) tek dosya olarak temp dizine acilir; durum dosyasi exe'nin
# yaninda kalsin ki kullanici ayarlari her seferinde sifirlanmasin.
APP_DIR = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
           else os.path.dirname(os.path.abspath(__file__)))
# Kullanici verileri (durum, pencere konumu, guncelleme isareti) masaustunde
# gorunmesin; LocalAppData altinda tutulur.
DATA_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    or os.path.expanduser("~"), "OpenCodeDashboard")
STATE_FILE = os.path.join(DATA_DIR, "state.json")
UPDATE_PENDING_FILE = os.path.join(DATA_DIR, "update_pending.json")
LEGACY_STATE_FILE = os.path.join(APP_DIR, "test_state.json")
LEGACY_UPDATE_PENDING = os.path.join(APP_DIR, "update_pending.json")


def migrate_legacy_files():
    """Eski surumlerin EXE yanina yazdigi dosyalari LocalAppData'ya tasi."""
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except Exception:
        return
    for src, dst in (
        (LEGACY_STATE_FILE, STATE_FILE),
        (LEGACY_UPDATE_PENDING, UPDATE_PENDING_FILE),
    ):
        try:
            if os.path.exists(src) and not os.path.exists(dst):
                os.replace(src, dst)
        except Exception:
            pass
def _find_cli():
    # Sirali arama: OPENCODE_CLI env > OpenCode masaustu kurulumu > PATH.
    env = os.environ.get("OPENCODE_CLI", "").strip()
    if env and os.path.exists(env):
        return env
    local = os.environ.get("LOCALAPPDATA", "")
    if local:
        cand = os.path.join(local, "Programs", "ai.opencode.desktop", "resources", "opencode-cli.exe")
        if os.path.exists(cand):
            return cand
    return "opencode-cli"


CLI = _find_cli()
MEDIA_POLL_SECONDS = 1.0
SERVICE_JSON = os.path.join(os.environ.get("USERPROFILE", ""), ".config", "opencode", "service.json")
DB = os.path.join(os.environ.get("USERPROFILE", ""), ".local", "share", "opencode", "opencode.db")
PROBE_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.environ.get("TEMP", "")), "Temp", "opencode", "probe")
TEST_TEXT = "selamün aleyküm sen kimsin"
POLL_TIMEOUT = 30
# Hata taramasi kisa araliklarla calisir; ayni hata handled_errors ile tekrar islenmez.
# Global cooldown taramayi engellemez (ikinci sohbetteki yeni hata bekletilmesin).
WATCH_INTERVAL = 3
MAX_SESSIONS = 25
FAILURE_CACHE_SECONDS = 5 * 60
QUOTA_CACHE_SECONDS = 30 * 60
COOLDOWN_SECONDS = 15
DAY_FMT = "%Y-%m-%d"

# Saglayici gorunen adlari kodda tutulmaz; her kurulum kendi
# OpenCode ayarindan (/api/provider) okur. Boylece yayina kisisel veri gitmez.

# Kodlama / vibecoding odakli tahmini kalite puanlari (0-100).
# Yerlesik varsayilan; kullanici isterse ozel JSON kaynak URL'i ekleyebilir.
MODEL_SCORES = {
    # Guclu kodlama / agent modelleri
    "claude-haiku-5-5": 97,
    "gpt-6.2-sol": 96,
    "gemini-4-hydrogen": 95,
    "deepseek-v4.1-flash-1214": 94,
    "deepseek-v4.1-flash-1017": 93,
    "deepseek-v4.1-flash-free": 92,
    "deepseek-yeb": 92,
    "hexide-auto": 91,
    "gemini-3.8-flash": 90,
    "ds-free": 89,
    "iceman-free": 86,
    "big-pickle": 83,
    "hy4-flash-free": 81,
    "tidepool-alpha-free": 79,
    "longcat-2.5-free": 76,
    "nemotron-3.5-super-vl-free": 73,
    "muse-ember-1.1-free": 72,
    "beam-free": 71,
    "mimo-v2.6-flash-free": 68,
    "nemotron-vl": 67,
    "nemotron-3.5-lightning-free": 65,
    "flint-v1.1-free": 62,
    "flint-40b-free": 60,
    "jev-1.13-free": 56,
    "subq-savant-1.4-free": 55,
}
MODEL_SCORE_NOTE = ("Puanlar yerlesik tahmini kodlama kalitesidir; isterseniz ozel kaynak URL ile guncelleyebilirsiniz.")

# --------------------------------------------------------------------------
# Arayuz dilleri (TR varsayilan). Yeni metin eklerken iki dile de yaz.
# --------------------------------------------------------------------------
TELEGRAM_URL = "https://t.me/yeb_dbm"
APP_VERSION = "1.7.7"
GITHUB_REPO = "balyiyen/opencode-failover-dashboard"
# Guncelleme indirmesinin gecerli sayilmasi icin asgari boyut (bozuk/hata sayfasi korumasi).
MIN_UPDATE_BYTES = 5 * 1024 * 1024


def pretty_version(v):
    """Gosterim icin gereksiz sondaki .0 parcalarini atar (1.3.0 -> 1.3)."""
    s = str(v or "").strip().lstrip("vV")
    parts = [p for p in s.split(".")]
    while len(parts) > 2 and parts and parts[-1] == "0":
        parts.pop()
    return ".".join(parts) or s
# Panel simgesi (PWA/telefon). EXE tek dosya oldugu icin icine gomulu.
APP_ICON_PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAYAAABccqhmAAAIHUlEQVR4nO3du3IdRRCA4WOXixfYwKlTYqcOeWxCUmKn+wJ6BqgTmDKyLmd359I9/X0hRYGE1X/Pjlbiw8ffPv9zA0r6OPsDAOYRAChMAKAwAYDCBAAKEwAoTACgMAGAwgQAChMAKEwAoLBPt4K+/P199odAUPvX32+VfFj9h4EMO1ftC0dhuQAYeHrbFwrCEgEw9MyyJ49B6gAYfKLYk4YgXQAMPdHtiWKQJgAtB//pj2/N/lmsZfvzr1IhSBGAK8Nv2JkZhT14BEIH4OzgG3qixWAPGoKQATgz+IaeDDHYg4UgXACODr/BJ1sI9kARCBWAR4ff0JM9BnuQCIQIwJGtb/hZ6USwTw7B9ADY+qxqS3AamBqAR4bfxqdCCPZJEZj2+wAMP1U8PfDi2aw3XKcEwPBTzVPQCAx/BHjvk3Tkp/ojwT7wcWDoCcDww+3dJTfyJDAsAIYf4kVgSAAMP8SMQPcAGH6IG4GpvxbchR/cps5B1wC8VS/DD4/NQ89TQLcAGH6IH4EuAfB7+yDHXA3/PwM5+ufU8nflPari18rTH9+G/rdufgJw9F/PjOGv7Gngo8Cw7wJUrDnnVf96eRr0+TcNgGf/9dj+8bScs2YBcPRfz6zhr779Rz4KTH0RCJirSQBs//XY/jVOAV1PAI5yEHuOPALwC9u/jssBcPO/Frf+uVydv24nAMd/iD9PlwJg+69l5va3MObMYZcTgD/MfBz94+sxVy4Bmc7CmOd0ABz/12H753d2HpufANQcXy/9tJ4vjwDF2f61CUBhs4ffaTFpAF573vAHCv29Nmdn7gGcAIqavf2JQQAKijD8TosxCAAUJgDF2P5cCoALQFjnItAJoBDbn+cEoIgIw088AgCFCUABUba/b/3FIwCLizL8xCQADGH7xyQAC7P9eY8A0J3tH5cALMr25xECsKBIw2/7xyYAUJgALCbS9ic+AVhItOF3/I9PAKAwAViE7c8ZAgCFCcACbH/OEoDkog0/uQgATbn5z0UAErP9uUoAkjL8tCAANOP4n48AJGT704oA0ITtn5MAJGP705IAJBJ1+G3/vAQAChOAJGx/ehCABKIOP/kJABQmAMFF3v4u//ITgMAiDz9rEABOsf3XIABB2f6MIAAcZvuvQwACsv0ZRQCCMfyMJAAc4vi/FgEIxPZnNAEIIsPw2/7rEQAoTAACsP2ZRQCgMAGYzPZnpk9T/+3FZRj+TB/ncy4t3+cEwJIM/2MEYJKsW5W1CMAEhr8v2/9xAsBSDP8xAjCY7U8kAsAybP/jBGAg278fw3+OAAxi+Psx/OcJABQmAAPY/v3Y/tcIQGeGvx/Df50AQGEC0JHt34/t34YAkI7hb0cAOrH9yUAAOjD8/dj+bQkAaRj+9gSgMdu/D8PfhwA0ZPjJRgAIz/bvRwAasf37MPx9CQAUJgAN2P592P79CcBFhr8Pwz+GAEBhAnCB7d+H7T+OAJxk+Psw/GMJAGEY/vEE4ATbn1UIACHY/nMIwEG2f3uGfx4BOMDwsxoBYCrbfy4BeJDt357hn+/T7A8gi6xfrMLFW5wAmCJrUFcjAAuLuv0NfxwCAIUJAEPZ/rEIAMMY/ngEgCEMf0wCsKioF4DEIgB0Z/vHJQB0ZfhjEwAoTADoxvaPTwAWFOEC0PDnIABQmADQnO2fhwDQlOHPRQBoxvDnIwCLiXABSB4CQBO2f04CwGWGPy8BgMIEYCEznv9t/9wEgNMMf34CAIUJAKfY/msQAA4z/OsQgEV4AYgzBIBDbP+1CAAPM/zrEQAeYvjXJABQmAAsoPcFoO2/LgHgTYZ/bQIAhQkAr7L91ycAvMjw1yAAyXkDkCsEgF/Y/nUIAP9j+GsRAP5j+OsRAChMABJreQFo+9ckABj+wgQAChOA4hz9axOAwgw/ApCUNwBpQQCKsv25E4CCDD8/CEAxhp+fCQAUJgCFLgBtf54TgCIMPy8RAChMAAqw/WkWgP3r7y/+dS+mxGT417S9cg/02ny+xgkgGaGlJQFYmO3PewRgUYafRwgAFHYqAC4CYz//2/5r2xpdAN45ASzG8HOEACzE8DM9AL5NBf20nq/TATjzvEE/tn9t+8l59AiwQPkNP2d1CYDHAMgxV5cC4DFgPtuf/cLjeLdHAKeA/gx/HVuH7d8kAE4BMM/V+XMJmLT+tj8tdA2Ax4A+DH8tW6fjf7MAvHUMEYG2DH8t2xvD3+Lx2yMAFNYsAE4B/dn+tWydt3/zE4DvCPT7IjD89JizYY8A7gIg3rw0D4BHgfZs/1q2AUf/aZeATgLHGP5atkGbv2sA3AVAjrnqdgLwKABxj/5DHgFEAOIO//QXgdwHwG3qHHQPwHv1EgEq294Z/t73aUNOACIA8YZ/6COACECs4R9+ByACcAsz/HcfPv72+Z/bYF/+/v7u3+MFGFazPXDZN/odminfBXjkk3Q5yEq2gMM/9duAIkAVW9Dhn/YIcPRx4M4jAdlsD35/f+ar89MDcCQCd0JAdNuBF3tm/9xMiAD84DRAdluCrR82AEdPA3dOBMy2HXyVN8rwhwzAmQjcCQGjbSfe4Y80/GEDcCUEd2JAL9vJH9yJNvgpAnA1BHdiwFXbhZ/Wizr4qQJwNQLPiQIjXkDbgw9/qgD0CAH0kGHw0wbgZ2JAFHuioV8mAD8IAbPsSQd/qQD8TAzobU8+9EsH4DlB4Kp9oYEvF4CXiAIVh/0lJQMABPi14MBcAgCFCQAUJgBQmABAYQIAhQkAFCYAUJgAQGECALe6/gXhbMOzQygLfQAAAABJRU5ErkJggg=="
LANGS = ("tr", "en")

from dashboard_ui import I18N, CSS, JS, clean_label, render as _render_ui


def tr(lang, key, **kw):
    """Arayuz metni. Bilinmeyen anahtar TR'ye, o da yoksa anahtara duser."""
    table = I18N.get(lang) or I18N["tr"]
    text = table.get(key) or I18N["tr"].get(key) or key
    if kw:
        try:
            return text.format(**kw)
        except Exception:
            return text
    return text


def localize_note(note, lang):
    """Sunucu tarafinda uretilen durum notlarini secili dile cevirir."""
    if not note or lang == "tr":
        return note
    out = note
    for src, repl in (("Manuel model testi", tr(lang, "note_manual")),
                      ("→ Hazır model seçiliyor...", "→ " + tr(lang, "note_ready")),
                      ("→ doğrudan uygulanıyor...", "→ " + tr(lang, "note_direct")),
                      ("→ Liste bitti, günlük işaretler sıfırlanıp baştan deneniyor...",
                       "→ " + tr(lang, "note_wrap")),
                      ("Yeni gün: model limitleri sıfırlandı, tüm modeller limitli kabul ediliyor.",
                       tr(lang, "note_dayreset")),
                      ("İzleme durduruldu. Yeniden başlatana kadar otomatik çalışmaz.",
                       tr(lang, "note_stopped")),
                      ("İzleme yeniden başlatıldı.", tr(lang, "note_resumed")),
                      ("→ Liste bitti, kota işaretleri sıfırlanıp baştan deneniyor...",
                       "→ " + tr(lang, "note_wrap"))):
        out = out.replace(src, repl)
    return out


# Ayni model birden fazla saglayicida varsa once ucretsiz olan denenir.

BASE_URL = None
PASSWORD = None
finish_signal = False
# EXE penceresi: ikinci kez acilista mevcut pencereyi one getirmek icin kanca.
SHOW_CALLBACK = None
stop_flag = threading.Event()
operation_lock = threading.Lock()
prewarm_lock = threading.Lock()
last_prewarm_at = 0

state = {
    "running": False,
    "done": 0,
    "total": 0,
    "current": "",
    "current_key": "",
    "results": {},
    "winner": "",
    "started": "",
    "finished": "",
    "note": "",
    "watch_enabled": True,
    "primary_sid": "",
    "watch_model": "",
    "watch_last_check": "",
    "watch_error": "",
    "cooldown_until": 0,
    "failovers": [],
    "session_baselines": {},
    "handled_errors": {},
    "tab_ping": 0,
    "model_order": [],
    "pinned_models": [],      # model id listesi; otomatik siralama bunlari oynatmaz
    "score_source_url": "",   # bos = yerlesik puanlar
    "score_overrides": {},    # {model_id: score} ozel kaynaktan
    "auto_sort_daily": False,
    "last_auto_sort_day": "",
    "buffer_key": "",
    "buffer_ready_at": "",
    "last_good_key": "",
    "last_good_at": "",
    "model_failures": {},
    "pending_retry": {},
    "day": "",
    "update": {
        "checking": False,
        "downloading": False,
        "progress": 0,
        "status": "",
        "current": pretty_version(APP_VERSION),
        "latest": "",
        "has_update": False,
        "exe_url": "",
        "apk_url": "",
        "release_url": "",
        "is_exe": False,
        "error": "",
        "finished": "",
        "auto": True,
        "just_updated": "",
        "checked_at": 0,
    },
}
state_lock = threading.Lock()
last_tab_ping = 0
_last_ping_save = 0

# Ayni anda her cihazda tek bir dashboard sekmesi "aktif" olur; ayni cihazdaki
# digerleri eski sayilir. Baska cihazlar (telefon) bu uyariyi tetiklemez.
TAB_TTL = 25
tabs_lock = threading.Lock()
tabs = {}              # sekme id -> son gorulme
tab_devices = {}       # sekme id -> cihaz (istemci IP)
active_by_device = {}  # cihaz -> o cihazdaki aktif sekme


def _is_local_device(device):
    d = (device or "").lower()
    return d in ("127.0.0.1", "::1", "localhost") or d.startswith("::ffff:127.")


def register_ping(tid, device=""):
    """Sekme kalp atisi. Uyari yalnizca ayni cihazdaki ikinci sekmeye verilir."""
    global last_tab_ping, _last_ping_save
    now = time.time()
    tid = (tid or "")[:80]
    device = (device or "")[:80]
    with tabs_lock:
        for k, v in list(tabs.items()):
            if now - v > TAB_TTL:
                tabs.pop(k, None)
                tab_devices.pop(k, None)
        for dev, t in list(active_by_device.items()):
            if t not in tabs:
                active_by_device.pop(dev, None)
        if not tid:
            return {"active": True, "peers": 0}
        if tid not in tabs or active_by_device.get(device) not in tabs:
            active_by_device[device] = tid
        tabs[tid] = now
        tab_devices[tid] = device
        active = (active_by_device.get(device) == tid)
        peers = sum(1 for k in tabs if k != tid and tab_devices.get(k) == device)
    # Telefon gibi uzak cihazlar "yakinda sekme acildi" kaydini etkilemesin.
    if not _is_local_device(device):
        return {"active": active, "peers": peers}
    was_zero = state.get("tab_ping", 0) == 0
    last_tab_ping = now
    with state_lock:
        state["tab_ping"] = int(now)
        if was_zero or now - _last_ping_save > 5:
            _last_ping_save = now
            save_state()
    return {"active": active, "peers": peers}


# --------------------------------------------------------------------------
# OpenCode server connection
# --------------------------------------------------------------------------

def discover_base():
    global BASE_URL
    if BASE_URL:
        return BASE_URL
    try:
        out = subprocess.run([CLI, "service", "status"], capture_output=True, text=True,
                             timeout=10, creationflags=NO_WINDOW).stdout
        m = re.search(r"https?://127\.0\.0\.1:\d+", out)
        BASE_URL = m.group(0) if m else "http://127.0.0.1:28894"
    except Exception:
        BASE_URL = "http://127.0.0.1:28894"
    return BASE_URL


def get_password():
    global PASSWORD
    if PASSWORD:
        return PASSWORD
    try:
        with open(SERVICE_JSON, "r", encoding="utf-8") as f:
            PASSWORD = json.load(f).get("password", "")
    except Exception:
        PASSWORD = ""
    return PASSWORD


class ApiError(Exception):
    def __init__(self, status, body):
        self.status = status
        self.body = body
        super().__init__(f"HTTP {status}: {body[:200]}")


def api(method, path, body=None, timeout=20, _retry=True):
    global PASSWORD
    headers = {
        "Authorization": "Basic " + base64.b64encode(("opencode:" + get_password()).encode()).decode(),
        "Content-Type": "application/json",
    }
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(discover_base() + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "ignore")
        if e.code == 401 and _retry:
            PASSWORD = None
            return api(method, path, body, timeout, False)
        raise ApiError(e.code, raw)
    except urllib.error.URLError as e:
        raise ApiError(0, str(e.reason))


_PROVIDER_LABELS = {}
_PROVIDER_LABELS_AT = 0.0


def provider_label(pid):
    """Saglayici adini kullanicinin kendi OpenCode kurulumundan okur (5 dk cache)."""
    global _PROVIDER_LABELS_AT
    pid = str(pid or "")
    if not pid:
        return pid
    if not _PROVIDER_LABELS or time.time() - _PROVIDER_LABELS_AT > 300:
        try:
            data = api("GET", "/api/provider", timeout=5).get("data") or []
            labels = {}
            for p in data:
                if isinstance(p, dict) and p.get("id"):
                    labels[str(p["id"])] = str(p.get("name") or p["id"])
            if labels:
                _PROVIDER_LABELS.clear()
                _PROVIDER_LABELS.update(labels)
        except Exception:
            pass
        _PROVIDER_LABELS_AT = time.time()
    return _PROVIDER_LABELS.get(pid, pid)


def lan_ip():
    """Telefonun paneli acacagi yerel ag adresi (disari veri gondermez)."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))  # UDP connect: paket gondermez, sadece yerel arayuzu secer
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def local_ipv4_list():
    """Bu makinedeki IPv4 adresleri (LAN + Tailscale vb.)."""
    out = []
    try:
        for item in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = item[4][0]
            if ip and ip not in out and not ip.startswith("127."):
                out.append(ip)
    except Exception:
        pass
    return out


def is_tailscale_ip(ip):
    try:
        parts = str(ip).split(".")
        return len(parts) == 4 and parts[0] == "100" and 64 <= int(parts[1]) <= 127
    except Exception:
        return False


def tailscale_url():
    for ip in local_ipv4_list():
        if is_tailscale_ip(ip):
            return f"http://{ip}:{PORT}"
    return ""


def lan_url():
    pub = os.environ.get("DASHBOARD_PUBLIC_URL", "").strip()
    if pub:
        return pub
    return f"http://{lan_ip()}:{PORT}"


TUNNEL_CONFIG_FILE = os.path.join(DATA_DIR, "tunnel.json")
_TUNNEL_HEADER_PREFIX = b"OCDTUNNEL 1 "
_tunnel_state = {"bridge": None, "url": "", "auth_url": "", "connected": False, "error": ""}
_tunnel_lock = threading.Lock()


def _tunnel_log(msg):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        path = os.path.join(DATA_DIR, "tunnel.log")
        if os.path.exists(path) and os.path.getsize(path) > 200 * 1024:
            return
        with open(path, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


def _tunnel_on_state(**kw):
    with _tunnel_lock:
        _tunnel_state.update(kw)


def start_tunnel_bridge():
    """Dashboard'u OpenTunnel uzerinden HTTPS ile yayinlar (DASHBOARD_TUNNEL=0 ile kapatilir)."""
    flag = os.environ.get("DASHBOARD_TUNNEL", "").strip().lower()
    if flag in ("0", "false", "off", "no"):
        return None
    with _tunnel_lock:
        if _tunnel_state.get("bridge") is not None:
            return _tunnel_state["bridge"]
    try:
        from opentunnel_bridge import OpenTunnelBridge
        os.makedirs(DATA_DIR, exist_ok=True)
        bridge = OpenTunnelBridge(PORT, TUNNEL_CONFIG_FILE, log=_tunnel_log, on_state=_tunnel_on_state)
        with _tunnel_lock:
            _tunnel_state["bridge"] = bridge
        bridge.start()
        return bridge
    except Exception as e:
        _tunnel_log("opentunnel baslatilamadi: " + repr(e))
        return None


def tunnel_url():
    with _tunnel_lock:
        return _tunnel_state.get("url", "") if _tunnel_state.get("connected") else ""


def tunnel_auth_url():
    with _tunnel_lock:
        return _tunnel_state.get("auth_url", "") if _tunnel_state.get("connected") else ""


def tunnel_token():
    with _tunnel_lock:
        b = _tunnel_state.get("bridge")
    return b.token if b is not None else ""


def qr_png(url):
    """QR kodu yerelde uretir; segno yoksa None (buton gizlenir)."""
    try:
        import segno
    except Exception:
        return None
    try:
        buf = io.BytesIO()
        segno.make(url, error="m").save(buf, kind="png", scale=5, border=2)
        return buf.getvalue()
    except Exception:
        return None


def now_ms():
    return int(time.time() * 1000)


def stamp():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def fmt_ms(ms):
    try:
        return datetime.fromtimestamp(int(ms) / 1000).strftime("%d.%m %H:%M")
    except Exception:
        return "—"


def chronological(msgs):
    """OpenCode /message listesi EN YENİDEN ESKİYE doğru gelir.

    'Son mesaj' seçerken hep bunu kullan; aksi halde en eski kullanıcı mesajı
    'son mesaj' sanılıp tekrar gönderilir.
    """
    return sorted(msgs or [], key=lambda m: (m.get("time") or {}).get("created", 0))


def mkey(model):
    return f"{model.get('providerID')}::{model.get('id')}"


def refkey(ref):
    return f"{ref.get('providerID')}::{ref.get('id')}"


def score_for(model):
    """Modelin kodlama kalite puani (0-100). Ozel kaynak > yerlesik > 50."""
    mid = str(model.get("id", "") or "")
    ov = state.get("score_overrides") or {}
    if mid in ov:
        try:
            return max(0, min(100, int(float(ov[mid]))))
        except Exception:
            pass
    return MODEL_SCORES.get(mid, 50)


def is_pinned_model(model_or_id):
    mid = model_or_id if isinstance(model_or_id, str) else str((model_or_id or {}).get("id", ""))
    return mid in set(state.get("pinned_models") or [])


def is_free(model):
    costs = model.get("cost") or []
    if not costs:
        return True
    return all((c.get("input", 0) == 0 and c.get("output", 0) == 0) for c in costs)


def supports_media(model):
    """Model medya (resim/ses/video) girdisi destekliyor mu?"""
    try:
        inputs = (model.get("capabilities") or {}).get("input") or []
        return any(i and i != "text" for i in inputs)
    except Exception:
        return False


def provider_rank(model):
    # Ucretsiz saglayici once, sonra saglayici kimligine gore sabit sira.
    return (0 if is_free(model) else 1, str(model.get("providerID", "")))


def dedupe_models(models):
    """Ayni modeli tek satirda goster: en iyi saglayiciyi sec."""
    best = {}
    for m in models:
        mid = m.get("id", "")
        cur = best.get(mid)
        if cur is None or provider_rank(m) < provider_rank(cur):
            best[mid] = m
    return list(best.values())


# --------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------

def save_state():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)
    except Exception as e:
        print("kayit hatasi:", e)


def load_state():
    if not os.path.exists(STATE_FILE):
        return
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
        for k in ["results", "winner", "finished", "watch_enabled", "primary_sid", "watch_model",
                  "watch_last_check", "cooldown_until", "failovers", "session_baselines",
                  "handled_errors", "tab_ping", "model_order", "pinned_models",
                  "score_source_url", "score_overrides", "auto_sort_daily", "last_auto_sort_day",
                  "buffer_key", "buffer_ready_at",
                  "pending_retry", "last_good_key", "last_good_at",
                  "model_failures", "day"]:
            if k in d:
                state[k] = d[k]
        # Guncelleme tercihi ve "yeni surume gecildi" bilgisi yeniden baslatmada korunur.
        upd = d.get("update")
        if isinstance(upd, dict):
            for k in ("auto", "just_updated"):
                if k in upd:
                    state["update"][k] = upd[k]
    except Exception as e:
        print("okuma hatasi:", e)


def consume_update_marker():
    """Guncellemeden sonra ilk acilista 'guncellendi' bildirimini bir kez goster.

    Isaret dosyasi yalnizca beklenen surum gercekten acilirsa bildirime donusur;
    geri alma olursa sessizce silinir (yanlis "guncellendi" demeyiz).
    """
    path = UPDATE_PENDING_FILE
    if not os.path.exists(path):
        return
    to = ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            to = str((json.load(f) or {}).get("to") or "")
    except Exception:
        to = ""
    try:
        os.remove(path)
    except Exception:
        pass
    if to and pretty_version(APP_VERSION) == pretty_version(to):
        with state_lock:
            state.setdefault("update", {})["just_updated"] = pretty_version(to)
            save_state()


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def get_models():
    data = api("GET", "/api/model", timeout=20).get("data") or []
    return [m for m in data if m.get("enabled", True)]


def fetch_sessions(limit=MAX_SESSIONS):
    """Return (all top-level sessions, most-recently-updated slice)."""
    data = api("GET", "/api/session", timeout=20).get("data") or []
    temp_titles = {API_CHAT_ADD, API_CHAT_DEL, API_CHAT_TEST, "dashboard-test"}
    probe = os.path.normcase(os.path.normpath(PROBE_DIR))
    kept = []
    for s in data:
        if not isinstance(s, dict) or s.get("parentID") or (s.get("time") or {}).get("archived"):
            continue
        if str(s.get("title") or "") in temp_titles:
            continue
        d = str((s.get("location") or {}).get("directory") or "")
        if d and os.path.normcase(os.path.normpath(d)) == probe:
            continue
        kept.append(s)
    data = kept
    by_updated = sorted(data, key=lambda s: (s.get("time") or {}).get("updated", 0), reverse=True)
    return data, by_updated[:limit]


def primary_from_sessions(sessions):
    """Kullanicinin uygulamada acik tuttugu sohbet: en son goruntulenen (viewed)."""
    if not sessions:
        return None
    viewed = [s for s in sessions if (s.get("time") or {}).get("viewed")]
    if viewed:
        return max(viewed, key=lambda s: (s.get("time") or {}).get("viewed") or 0)
    return max(sessions, key=lambda s: (s.get("time") or {}).get("updated") or 0)


def get_primary_session():
    try:
        sessions, _ = fetch_sessions()
        s = primary_from_sessions(sessions)
        return s["id"] if s else None
    except Exception:
        return None


def current_model(sid):
    try:
        return api("GET", f"/api/session/{sid}", timeout=10).get("data", {}).get("model") or {}
    except Exception:
        return {}


def make_temp_session(sid=None):
    # Bos bir dizinde acilir: proje talimatlari yuklenmedigi icin test ~40 kat az token yer.
    os.makedirs(PROBE_DIR, exist_ok=True)
    return api("POST", "/api/session",
               {"title": "dashboard-test", "location": {"directory": PROBE_DIR}}, timeout=15)["data"]["id"]


def drop_session(sid):
    try:
        api("DELETE", f"/api/session/{sid}", timeout=10)
    except Exception:
        pass


def cleanup_temp_sessions():
    """Panelin actigi bos test sohbetlerini siler.

    Yalnizca basligi 'dashboard-test' olan ve PROBE_DIR altinda acilmis
    oturumlara dokunur; kullanicinin kendi sohbetlerini asla silmez.
    """
    if state.get("running") or operation_lock.locked():
        return 0
    try:
        sessions = api("GET", "/api/session", timeout=15).get("data") or []
    except Exception:
        return 0
    probe = os.path.normcase(os.path.normpath(PROBE_DIR))
    keep = {state.get("primary_sid") or ""}
    removed = 0
    for s in sessions:
        if not isinstance(s, dict) or s.get("title") != "dashboard-test":
            continue
        sid = s.get("id") or ""
        if not sid or sid in keep:
            continue
        d = str((s.get("location") or {}).get("directory") or "")
        if not d or os.path.normcase(os.path.normpath(d)) != probe:
            continue
        try:
            api("DELETE", f"/api/session/{sid}", timeout=10)
            removed += 1
        except Exception:
            pass
    return removed


# --------------------------------------------------------------------------
# Saglayici (API) ekleme / silme — OpenCode sohbeti uzerinden
# --------------------------------------------------------------------------

API_CHAT_ADD = "apiniz ekleniyor..."
API_CHAT_DEL = "API siliniyor..."
API_CHAT_TEST = "API test ediliyor..."
API_CAPS = {"tools": True, "input": ["text"], "output": ["text"]}

api_job = {
    "phase": "idle",  # idle|chat|adding|testing|diagnosing|done|error
    "message": "",
    "error": "",
    "diagnosis": "",
    "provider": "",
    "model": "",
    "done": False,
    "chat": "",
    "started": 0.0,
}
api_job_lock = threading.Lock()

# Bilinen adresler: URL'den saglayici kimligi/adini tahmin etmek icin.
# (parca, kimlik, ad, paket, varsayilan base URL)
_API_PRESETS = (
    ("openrouter.ai", "openrouter", "OpenRouter", None, "https://openrouter.ai/api/v1"),
    ("api.groq.com", "groq", "Groq", None, "https://api.groq.com/openai/v1"),
    ("integrate.api.nvidia.com", "nvidia", "NVIDIA NIM", None, "https://integrate.api.nvidia.com/v1"),
    ("api.deepseek.com", "deepseek", "DeepSeek", None, "https://api.deepseek.com/v1"),
    ("api.x.ai", "xai", "xAI", None, "https://api.x.ai/v1"),
    ("api.mistral.ai", "mistral", "Mistral", None, "https://api.mistral.ai/v1"),
    ("api.openai.com", "openai", "OpenAI", None, "https://api.openai.com/v1"),
    ("api.anthropic.com", "anthropic", "Anthropic",
     "@opencode/ai/providers/anthropic", "https://api.anthropic.com"),
    ("generativelanguage.googleapis.com", "google", "Google Gemini",
     "@opencode/ai/providers/google", "https://generativelanguage.googleapis.com"),
    ("api.together", "together", "Together AI", None, ""),
    ("api.cerebras.ai", "cerebras", "Cerebras", None, ""),
    ("api.sambanova.ai", "sambanova", "SambaNova", None, ""),
    ("api.tokenrouter.com", "tokenrouter", "TokenRouter", None, "https://api.tokenrouter.com/v1"),
    ("11434", "ollama", "Ollama", None, ""),
    ("1234", "lmstudio", "LM Studio", None, ""),
    ("8000", "vllm", "vLLM", None, ""),
)
API_DEFAULT_PKG = "@opencode/ai/providers/openai-compatible"


def opencode_config_path():
    """OpenCode global ayar dosyasi (JSONC varsa o, yoksa opencode.json)."""
    home = os.environ.get("USERPROFILE") or os.path.expanduser("~")
    base = os.path.join(home, ".config", "opencode")
    for name in ("opencode.json", "opencode.jsonc"):
        p = os.path.join(base, name)
        if os.path.isfile(p):
            return p
    return os.path.join(base, "opencode.json")


def strip_jsonc(text):
    """JSONC -> JSON: yorumlari ve sondaki virgulleri temizle."""
    out = []
    i, n = 0, len(text)
    in_str = esc_ = False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if esc_:
                esc_ = False
            elif c == "\\":
                esc_ = True
            elif c == '"':
                in_str = False
            i += 1
            continue
        if c == '"':
            in_str = True
            out.append(c)
            i += 1
            continue
        if text.startswith("//", i):
            j = text.find("\n", i)
            if j == -1:
                break
            i = j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j == -1:
                break
            i = j + 2
            continue
        out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))


def read_custom_providers():
    """Ayar dosyasindaki providers bolumu (API anahtari dahil edilmez)."""
    try:
        with open(opencode_config_path(), "r", encoding="utf-8-sig") as f:
            data = json.loads(strip_jsonc(f.read()) or "{}")
    except Exception:
        return []
    provs = data.get("providers") or {}
    if not isinstance(provs, dict):
        return []
    out = []
    for pid, info in provs.items():
        if not isinstance(info, dict):
            continue
        settings = info.get("settings") or {}
        models = info.get("models") or {}
        out.append({
            "id": str(pid),
            "name": str(info.get("name") or pid),
            "baseURL": str(settings.get("baseURL") or ""),
            "models": [str(m) for m in models.keys()] if isinstance(models, dict) else [],
        })
    out.sort(key=lambda p: p["id"].lower())
    return out


def provider_in_config(pid):
    return any(p["id"] == pid for p in read_custom_providers())


def guess_provider(base_url):
    """URL'den saglayici kimligi, adi ve paketini tahmin et."""
    raw = (base_url or "").strip()
    try:
        host = urllib.parse.urlparse(raw if "//" in raw else "//" + raw).netloc.lower()
    except Exception:
        host = raw.lower()
    for needle, pid, name, pkg, default in _API_PRESETS:
        if needle in host:
            return {"provider_id": pid, "provider_name": name,
                    "package": pkg or API_DEFAULT_PKG,
                    "base_url": default or raw}
    first = host.split(":")[0].split(".")[0] if host else ""
    pid = re.sub(r"[^a-z0-9_-]+", "-", first).strip("-") or "api"
    if pid in ("api", "www"):
        pid = "myapi"
    return {"provider_id": pid, "provider_name": pid,
            "package": API_DEFAULT_PKG, "base_url": raw}


def _base_variants(base):
    b = (base or "").strip().rstrip("/")
    if not b:
        return []
    if not b.startswith(("http://", "https://")):
        b = "https://" + b
    out = [b]
    if not b.endswith("/v1"):
        out.append(b + "/v1")
    return out


def probe_api(base_url, api_key=""):
    """Base URL + anahtarla model listesini cek; tahminleri de dondur."""
    guess = guess_provider(base_url)
    base = (base_url or "").strip()
    if not base:
        return {"ok": False, "error": "Base URL gerekli", "guess": guess}
    last_err = ""
    used = ""
    for cand in _base_variants(base):
        used = cand
        headers = {"Accept": "application/json"}
        if api_key:
            headers["Authorization"] = "Bearer " + str(api_key)
        try:
            req = urllib.request.Request(cand + "/models", headers=headers)
            with urllib.request.urlopen(req, timeout=15) as r:
                raw = r.read(3_000_000)
            data = json.loads(raw or b"{}")
            items = data.get("data") if isinstance(data, dict) else data
            ids = []
            for it in items or []:
                if isinstance(it, dict) and it.get("id"):
                    ids.append(str(it["id"]))
                elif isinstance(it, str):
                    ids.append(it)
            if ids:
                return {"ok": True, "base_url": cand, "models": ids[:800], "guess": guess}
            last_err = "Model listesi boş döndü"
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "ignore")[:200]
            except Exception:
                pass
            last_err = ("HTTP %s %s %s" % (e.code, e.reason, body)).strip()
        except Exception as e:
            last_err = str(e)[:200]
    return {"ok": False, "error": last_err or "Bağlantı kurulamadı",
            "base_url": used or base, "guess": guess}


def _unique_provider_id(pid):
    existing = {p["id"].lower() for p in read_custom_providers()}
    base = re.sub(r"[^a-z0-9_-]+", "-", (pid or "api").lower()).strip("-") or "api"
    cand, n = base, 2
    while cand.lower() in existing:
        cand = "%s-%d" % (base, n)
        n += 1
    return cand


def _api_job_set(**kw):
    with api_job_lock:
        api_job.update(kw)


def api_job_status():
    with api_job_lock:
        return dict(api_job)


def _api_job_busy():
    with api_job_lock:
        return api_job.get("phase") not in ("idle", "done", "error")


def _api_session(title):
    os.makedirs(PROBE_DIR, exist_ok=True)
    body = {
        "title": title,
        "location": {"directory": PROBE_DIR},
        # Otomasyon: araç izinlerini soru sormadan ver (sohbet is bitince silinir).
        "permissions": [{"action": "*", "resource": "*", "effect": "allow"}],
    }
    # Bos oturum varsayilan (bayat) modelle acilabilir; panelin calisan modelini ver.
    pid, mid = _diag_model()
    if pid and mid:
        body["model"] = {"id": mid, "providerID": pid}
    return api("POST", "/api/session", body, timeout=20)["data"]["id"]


def _wait_turn(sid, idle_before, start, timeout=300):
    """Yeni turun bitmesini bekle; (basarili, hata, metin) dondur."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
        except Exception as e:
            return False, {"message": str(e)[:200]}, ""
        fresh = chronological([m for m in msgs
                               if (m.get("time") or {}).get("created", 0) > idle_before])
        idles = [m for m in fresh if m.get("type") == "idle"
                 and (m.get("time") or {}).get("created", 0) >= start - 1500]
        if idles:
            idle = idles[-1]
            assistants = [m for m in fresh if m.get("type") == "assistant"]
            text = "\n".join(
                str(p.get("text") or "")
                for m in assistants[-4:]
                for p in (m.get("content") or [])
                if isinstance(p, dict) and p.get("type") == "text"
            ).strip()
            err = idle.get("error") or ((assistants[-1] if assistants else {}).get("error"))
            ok = idle.get("outcome") == "succeeded" and not err
            return ok, err or {}, text
        time.sleep(1)
    return False, {"message": "Zaman aşımı"}, ""


def api_ask(sid, text, timeout=300):
    """Sohbete mesaj gonder ve turun bitmesini bekle."""
    try:
        before = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
    except Exception:
        before = []
    idle_before = max([(m.get("time") or {}).get("created", 0)
                       for m in before if m.get("type") == "idle"], default=0)
    resp = api("POST", f"/api/session/{sid}/prompt", {"text": text}, timeout=20)
    start = ((resp.get("data") or {}).get("time") or {}).get("created") or now_ms()
    ok, err, txt = _wait_turn(sid, idle_before, start, timeout)
    if not ok and str((err or {}).get("message")) == "Zaman aşımı":
        # Ulasilamayan saglayici sonsuz deneme yapabilir; turu kes ve son durumu al.
        stop_turn(sid)
        ok2, err2, txt2 = _wait_turn(sid, idle_before, start, 25)
        if txt2:
            txt = txt2
        if err2 and str((err2 or {}).get("message")) != "Zaman aşımı":
            err = err2
        if ok2:
            return ok2, err2, txt2
    return ok, err, txt


def stop_turn(sid):
    """Calisan turu kes (hata/askida kalan islemler icin)."""
    try:
        api("POST", f"/api/session/{sid}/interrupt", {}, timeout=10)
    except Exception:
        pass


def _set_session_model(sid, pid, mid, tries=12):
    """Yeni saglayici yuklenene kadar model secimini dene."""
    last = ""
    for i in range(tries):
        try:
            api("POST", f"/api/session/{sid}/model",
                {"model": {"id": mid, "providerID": pid}}, timeout=15)
            return True, ""
        except ApiError as e:
            last = str(e.body or e)[:200]
            if e.status not in (400, 404, 409):
                return False, last
        except Exception as e:
            last = str(e)[:200]
            return False, last
        time.sleep(1.5)
    return False, last


def _err_text(err):
    if isinstance(err, dict):
        msg = str(err.get("message") or err.get("body") or err.get("type") or "")
        status = err.get("status")
        if status and str(status) not in msg:
            msg = ("%s %s" % (status, msg)).strip()
        return msg[:400]
    return str(err or "")[:400]


def _diag_model():
    """Hata teshisi icin bilinen calisan model (providerID, modelID)."""
    with state_lock:
        key = state.get("last_good_key") or ""
    if key and "::" in key:
        p, m = key.split("::", 1)
        if p and m:
            return p, m
    try:
        psid = get_primary_session()
        if psid:
            ref = current_model(psid) or {}
            if ref.get("providerID") and ref.get("id"):
                return ref["providerID"], ref["id"]
    except Exception:
        pass
    try:
        models = get_models()
        if models:
            return models[0].get("providerID", ""), models[0].get("id", "")
    except Exception:
        pass
    return "", ""


def _diagnose(sid, err_msg):
    """Ayni sohbette calisan modelle kisa sebep + cozum iste."""
    pid, mid = _diag_model()
    if not pid or not mid:
        return ""
    try:
        ok, _why = _set_session_model(sid, pid, mid, tries=3)
        if not ok:
            return ""
        prompt = (
            "Şu API hatasını kısaca açıkla:\n"
            "%s\n\n"
            "Yalnızca en fazla 2 cümle yaz: sebep ve çözüm. Selamlama, kendini "
            "tanıtma, başlık veya madde işareti kullanma. Türkçe yaz."
            % err_msg
        )
        ok, err, txt = api_ask(sid, prompt, timeout=150)
        return txt.strip()[:600] if ok else ""
    except Exception:
        return ""


def _provider_payload(pid, name, base, key, models, package=None):
    return {
        "name": name,
        "package": package or API_DEFAULT_PKG,
        "settings": {"baseURL": base, "apiKey": key},
        "models": {str(m): {"name": str(m), "capabilities": dict(API_CAPS)} for m in models},
    }


def _run_api_add(pid, name, base, key, models, package=None):
    sid = ""
    try:
        _api_job_set(phase="chat", message="OpenCode'ta sohbet açılıyor...",
                     provider=pid, model=models[0], done=False,
                     error="", diagnosis="", started=time.time())
        sid = _api_session(API_CHAT_ADD)
        _api_job_set(phase="adding", chat=sid, message="API ekleniyor...")
        payload = _provider_payload(pid, name, base, key, models, package)
        cfg = opencode_config_path()
        prompt = (
            "Bu bir otomasyon görevidir; kullanıcıya soru sorma, doğrudan uygula.\n"
            "OpenCode ayar dosyası: %s\n"
            "Görev: \"providers\" nesnesine \"%s\" anahtarlı sağlayıcıyı ekle.\n"
            "Eklenecek değer (JSON):\n%s\n"
            "Kurallar:\n"
            "- Dosya yoksa {\"$schema\":\"https://opencode.ai/config.json\",\"providers\":{}} "
            "iskeletiyle oluştur.\n"
            "- Önce aynı klasöre .bak-YYYYMMDD-HHMMSS ekli bir yedek al.\n"
            "- Diğer tüm ayarları aynen koru; yalnızca bu sağlayıcıyı ekle.\n"
            "- Dosyayı geçerli JSON olarak kaydet.\n"
            "- API anahtarını yanıtında yazma.\n"
            "Bitince yalnızca TAMAM yaz; ekleyemezsen HATA: kısa sebep yaz."
            % (cfg, pid, json.dumps(payload, ensure_ascii=False, indent=2))
        )
        ok, err, txt = api_ask(sid, prompt, timeout=300)
        if not provider_in_config(pid):
            # Ajan eklememis ya da yarim birakmis: bir kez daha, net sekilde iste.
            ok, err, txt = api_ask(
                sid,
                "Ayar dosyasında providers.%s hâlâ yok. Lütfen şimdi ekle ve "
                "yalnızca TAMAM yaz." % pid,
                timeout=180,
            )
        if not provider_in_config(pid):
            _api_job_set(
                phase="error", done=True,
                message="API eklenemedi.",
                error=(txt or _err_text(err) or "Sağlayıcı ayar dosyasına yazılmadı")[:400],
                diagnosis="",
            )
            return
        _api_job_set(phase="testing", message="Test mesajı gönderiliyor...")
        ok, why = _set_session_model(sid, pid, models[0])
        if not ok:
            _api_job_set(phase="error", done=True,
                         message="API eklendi ama model seçilemedi.",
                         error=(why or "Model OpenCode tarafından tanınmadı")[:400],
                         diagnosis=_diagnose(sid, why))
            return
        ok, err, txt = api_ask(sid, TEST_TEXT, timeout=240)
        if ok and txt:
            _api_job_set(phase="done", done=True,
                         message="Api eklendi, çalışıyor.",
                         error="", diagnosis="")
            return
        err_msg = _err_text(err) or txt[:300] or "Yanıt alınamadı"
        _api_job_set(phase="diagnosing", message="Hata açıklanıyor...", error=err_msg[:400])
        diag = _diagnose(sid, err_msg)
        _api_job_set(phase="error", done=True,
                     message="API eklendi ama test başarısız.",
                     error=err_msg[:400], diagnosis=diag)
    except Exception as e:
        _api_job_set(phase="error", done=True, message="API ekleme başarısız.",
                     error=str(e)[:400], diagnosis="")
    finally:
        if sid:
            drop_session(sid)  # Kullanici istegi: sohbet is bitince silinir.
        _api_job_set(chat="", started=0.0)


def _run_api_del(pid):
    sid = ""
    try:
        _api_job_set(phase="chat", message="OpenCode'ta sohbet açılıyor...",
                     provider=pid, model="", done=False, error="", diagnosis="",
                     started=time.time())
        sid = _api_session(API_CHAT_DEL)
        _api_job_set(phase="adding", chat=sid, message="API siliniyor...")
        cfg = opencode_config_path()
        prompt = (
            "Bu bir otomasyon görevidir; kullanıcıya soru sorma, doğrudan uygula.\n"
            "OpenCode ayar dosyası: %s\n"
            "Görev: \"providers\" nesnesinden \"%s\" anahtarını tamamen kaldır.\n"
            "Kurallar: önce .bak-YYYYMMDD-HHMMSS yedeği al, diğer tüm ayarları koru, "
            "dosyayı geçerli JSON olarak kaydet.\n"
            "Bitince yalnızca TAMAM yaz; yapamazsan HATA: kısa sebep yaz."
            % (cfg, pid)
        )
        ok, err, txt = api_ask(sid, prompt, timeout=180)
        if provider_in_config(pid):
            _api_job_set(phase="error", done=True, message="API silinemedi.",
                         error=(txt or _err_text(err) or "Sağlayıcı ayarlarda duruyor")[:400],
                         diagnosis="")
            return
        _api_job_set(phase="done", done=True,
                     message="API silindi: %s" % pid, error="", diagnosis="")
    except Exception as e:
        _api_job_set(phase="error", done=True, message="API silme başarısız.",
                     error=str(e)[:400], diagnosis="")
    finally:
        if sid:
            drop_session(sid)
        _api_job_set(chat="", started=0.0)


def _run_api_test(pid, mid):
    sid = ""
    try:
        _api_job_set(phase="chat", message="OpenCode'ta sohbet açılıyor...",
                     provider=pid, model=mid, done=False, error="", diagnosis="",
                     started=time.time())
        sid = _api_session(API_CHAT_TEST)
        _api_job_set(phase="testing", chat=sid, message="Test mesajı gönderiliyor...")
        ok, why = _set_session_model(sid, pid, mid)
        if not ok:
            _api_job_set(phase="error", done=True, message="Model seçilemedi.",
                         error=(why or "Model tanınmadı")[:400],
                         diagnosis=_diagnose(sid, why))
            return
        ok, err, txt = api_ask(sid, TEST_TEXT, timeout=240)
        if ok and txt:
            _api_job_set(phase="done", done=True,
                         message="API çalışıyor: %s" % mid, error="", diagnosis="")
            return
        err_msg = _err_text(err) or txt[:300] or "Yanıt alınamadı"
        _api_job_set(phase="diagnosing", message="Hata açıklanıyor...", error=err_msg[:400])
        diag = _diagnose(sid, err_msg)
        _api_job_set(phase="error", done=True, message="Test başarısız.",
                     error=err_msg[:400], diagnosis=diag)
    except Exception as e:
        _api_job_set(phase="error", done=True, message="Test başarısız.",
                     error=str(e)[:400], diagnosis="")
    finally:
        if sid:
            drop_session(sid)
        _api_job_set(chat="", started=0.0)


def start_api_job(kind, **kw):
    """Tek seferde bir API islemi; arka planda calisir."""
    if _api_job_busy():
        return {"ok": False, "busy": True, "job": api_job_status()}
    _api_job_set(phase="chat", message="Hazırlanıyor...", error="", diagnosis="",
                 done=False, chat="", provider=kw.get("pid", ""),
                 model=(kw.get("models") or [""])[0] if kw.get("models") else kw.get("mid", ""),
                 started=time.time())
    if kind == "add":
        t = threading.Thread(target=_run_api_add, daemon=True, kwargs=kw)
    elif kind == "del":
        t = threading.Thread(target=_run_api_del, daemon=True, kwargs={"pid": kw["pid"]})
    else:
        t = threading.Thread(target=_run_api_test, daemon=True,
                             kwargs={"pid": kw["pid"], "mid": kw["mid"]})
    t.start()
    return {"ok": True}


def is_failure(msg):
    """Yapisal hata var mi (kota, kimlik, model yok, sunucu...). Iptal haric.

    Serbest yanit metni hata sayilmaz: model normal cevabinda "limit reached"
    gibi bir ifade kullansa bile failover tetiklenmemeli.
    """
    if msg.get("type") not in ("assistant", "idle", "system"):
        return False
    err = msg.get("error") or {}
    if err:
        typ = str(err.get("type", "")).lower()
        text = str(err.get("message", "")).lower()
        if "abort" in typ or "interrupt" in typ or "abort" in text or "interrupt" in text:
            return False
        return True
    return msg.get("outcome") == "failed"


QUOTA_MARKERS = (
    "free usage limit reached", "usage limit reached", "limit reached",
    "rate limit exceeded", "limit exceeded", "free usage limit", "free limit",
    "too many requests", "rate limit",
    "insufficient credit", "insufficient_quota", "insufficient balance",
    "more credit", "no credit", "out of credit",
    "quota exceeded", "quota reached", "quota", "free allowance", "allowance for",
    "kota doldu", "kota aşıldı", "kotası doldu", "kredi bitti", "kontör",
)

# Hesap kotasi/kontoru bittiğini acikca soyleyen ifadeler: sunucu 5xx donse bile kanittir.
EXPLICIT_QUOTA_MARKERS = (
    "free usage limit", "free limit", "insufficient quota", "insufficient_quota",
    "insufficient credit", "insufficient balance", "out of credit", "no credit",
    "more credit", "quota exceeded", "quota reached", "free allowance",
    "allowance for", "kota doldu", "kota aşıldı", "kotası doldu", "kredi bitti",
    "kontör", "billing", "payment required",
)

# Gecici/esnek hatalar: kota doldu kaniti degildir, model degistirmemeli.
TRANSIENT_ERROR_MARKERS = (
    "too many concurrent", "concurrent request", "temporarily busy",
    "temporary service", "service temporarily", "try again", "retry shortly",
    "please retry", "overloaded", "upstream request failed",
    "endpoint is unavailable", "service unavailable", "bad gateway",
    "gateway timeout", "step interrupted",
)

_ERR_BODY_KEYS = {"error", "message", "code", "type", "detail", "details", "reason", "name"}


def _collect_err_texts(value, out, depth=0):
    """Hata govdesinden yalnizca hata alanlarini topla (model yaniti/icerigi haric)."""
    if depth > 6:
        return
    if isinstance(value, str):
        s = value.strip()
        if s and len(s) <= 4000:
            out.append(s.lower())
    elif isinstance(value, dict):
        for k, v in value.items():
            if str(k).lower() in _ERR_BODY_KEYS:
                _collect_err_texts(v, out, depth + 1)
    elif isinstance(value, list):
        for item in value[:20]:
            _collect_err_texts(item, out, depth + 1)


def err_quota_evidence(err):
    """Yapisal error alaninda acik kota/limit kaniti var mi?

    Yalnizca saglayicinin hata alanindaki ifadeler sayilir; modelin normal
    yanit metni/govdesi, timeout, 5xx, ag kopmasi, iptal, eszamanli istek
    siniri ("Too many concurrent requests") ve gecici mesguliyet hatalari
    sayilmaz.
    """
    if not isinstance(err, dict) or not err:
        return False
    typ = str(err.get("type") or "").lower()
    text = str(err.get("message") or "").lower()
    if ("abort" in typ or "interrupt" in typ or "compaction" in typ
            or "timeout" in typ or "timed-out" in typ or "timed_out" in typ):
        return False
    texts = [typ, text]
    resp = err.get("response")
    if isinstance(resp, dict):
        raw = resp.get("body")
        if isinstance(raw, (dict, list)):
            _collect_err_texts(raw, texts)
        elif raw:
            raw_s = str(raw)
            try:
                _collect_err_texts(json.loads(raw_s), texts)
            except Exception:
                if len(raw_s) <= 500:
                    texts.append(raw_s.lower())
    full = " ".join(texts)
    if any(t in full for t in TRANSIENT_ERROR_MARKERS):
        return False
    try:
        status = int(err.get("status") or 0)
    except Exception:
        status = 0
    if any(k in full for k in EXPLICIT_QUOTA_MARKERS):
        return True
    if status == 402:
        return True
    if status == 429:
        return True
    if any(k in typ for k in ("quota", "free-limit", "free_limit")):
        return True
    if status >= 500:
        return False
    if any(k in typ for k in ("rate-limit", "ratelimit")):
        return True
    if re.search(r"\[\s*(?:402|429)\s*\]", full) or re.search(r"http\s*(?:402|429)\b", full):
        return True
    return any(k in full for k in QUOTA_MARKERS)


def is_quota_error(msg):
    """Model gercekten kota/limit nedeniyle mi durdu?

    Kural: yalnizca yapisal error alanindan gelen acik kanit sayilir.
    Assistant metni, timeout, 5xx, ag kopmasi, iptal ve 401 gibi hatalar
    kota sayilmaz; bunlar otomatik model degisikligine yol acmamali.
    """
    if msg.get("type") not in ("assistant", "idle", "system"):
        return False
    return err_quota_evidence(msg.get("error") or {})


def extract_reset(retry_ms, text):
    if retry_ms:
        try:
            v = int(retry_ms)
            return f"{v / 1000:.0f} saniye içinde sıfırlanacak" if v >= 1000 else f"{v} ms içinde sıfırlanacak"
        except Exception:
            pass
    m = re.search(
        r'(?:retry[- ]?after|reset(?:sAt|At)?|sıfırlanma)["\':= ]{0,8}'
        r'([0-9]{1,6}\s*(?:ms|s|sn|saniye|dakika|saat|gün|second|minute|hour|day)?)',
        text or "", re.I)
    return m.group(0)[-70:] if m else ""


def explain_error(err, assistant=None):
    err = err or {}
    typ = str(err.get("type", "")).lower()
    msg = str(err.get("message", "") or "")
    status = err.get("status")
    body = str((err.get("response") or {}).get("body", "") or "")
    full = (typ + " " + msg + " " + body).lower()
    reset = extract_reset(err.get("retryAfterMs"), body + " " + msg)
    if not status:
        mh = re.search(r"http\s*(\d{3})", full)
        if mh:
            status = int(mh.group(1))

    if not msg and assistant:
        for part in assistant.get("content", []) or []:
            if part.get("type") == "text":
                msg = str(part.get("text", ""))[:250]
                break

    if err_quota_evidence(err):
        if status == 429 or "rate" in typ:
            return "quota", "İstek limiti (rate limit)", msg or "Çok fazla istek gönderildi.", reset
        return "quota", "Kota doldu", msg or "Bu modelin kotası veya kontörü tükendi.", reset
    if status == 401 or any(k in full for k in ["api key", "unauthorized", "invalid key", "authentication"]):
        return "auth", "API anahtarı geçersiz", msg or "Kimlik doğrulama başarısız.", reset
    if status == 403 or any(k in full for k in ["forbidden", "access denied", "permission"]):
        return "auth", "Erişim reddedildi", msg or "Bu modele erişim izni yok.", reset
    if status == 404 or any(k in full for k in ["model not found", "unknown model", "does not exist"]):
        return "model", "Model bulunamadı", msg or "Model sağlayıcıda bulunamadı.", reset
    if status and status >= 500:
        return "server", "Sunucu hatası", msg or f"Sağlayıcı HTTP {status} döndürdü.", reset
    if "aborted" in typ or "interrupt" in full:
        return "aborted", "İşlem durduruldu", msg or "Test kullanıcı tarafından durduruldu.", reset
    if "timeout" in full or "timed out" in full or "etimedout" in full:
        return "timeout", "Zaman aşımı", msg or "Model zamanında yanıt vermedi.", reset
    return "other", "Hata", (msg or "Bilinmeyen bir hata oluştu.")[:250], reset


def make_result(model, kind, label, detail, reset=""):
    return {
        "key": mkey(model),
        "name": model.get("name", model.get("id", "")),
        "provider": model.get("providerID", ""),
        "kind": kind,
        "label": label,
        "detail": detail,
        "reset": reset,
        "tested": stamp(),
    }


def mark_model_seen_ok(model_ref):
    """Normal sohbette yanit geldiyse modeli 'calisiyor' olarak isaretle."""
    if not isinstance(model_ref, dict):
        return False
    mid = str(model_ref.get("id") or "")
    pid = str(model_ref.get("providerID") or model_ref.get("provider") or "")
    if not mid:
        return False
    key = f"{pid}::{mid}" if pid else None
    with state_lock:
        # providerID bilinmiyorsa ayni id'ye sahip kaydi bul
        if not key:
            for k in (state.get("results") or {}).keys():
                if k.endswith("::" + mid) or k == mid:
                    key = k
                    break
        if not key:
            key = f"unknown::{mid}"
        prev = (state.get("results") or {}).get(key) or {}
        # Bugunku kota kaniti varsa ezme.
        if prev.get("kind") == "quota" and _stamp_date(prev.get("tested", "")) and _stamp_date(prev.get("tested", "")).strftime(DAY_FMT) == today_key():
            return False
        if prev.get("kind") == "ok":
            return False
        state.setdefault("results", {})[key] = {
            "key": key,
            "name": prev.get("name") or model_ref.get("name") or mid,
            "provider": pid or prev.get("provider") or "",
            "kind": "ok",
            "label": "Çalışıyor",
            "detail": "Sohbette yanıt verdi (normal kullanım).",
            "reset": "",
            "tested": stamp(),
        }
        save_state()
    return True


def observe_session_success(model_ref, msgs):
    """Sohbette basarili yanit varsa modeli calisiyor say."""
    if not isinstance(model_ref, dict) or not model_ref.get("id"):
        return False
    ok = False
    for m in (msgs or []):
        if not isinstance(m, dict):
            continue
        if m.get("type") == "idle":
            if not (m.get("error") or {}) and m.get("outcome") == "succeeded":
                ok = True
                break
    if ok:
        return mark_model_seen_ok(model_ref)
    return False


def latest_error_created(msgs):
    best = 0
    for m in msgs or []:
        if is_failure(m):
            best = max(best, (m.get("time") or {}).get("created", 0))
    return best


def today_key():
    return datetime.now().strftime(DAY_FMT)


def _stamp_date(value):
    try:
        return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S").date()
    except Exception:
        return None


def daily_reset(force=False):
    """Yeni günde limit/hata işaretlerini sıfırla.

    Kural: o gün için hata/limit kaydı yoksa model yeniden "limiti var"
    kabul edilir. Bu yüzden geçmiş güne ait hata/kota kayıtları silinir.
    """
    today = today_key()
    with state_lock:
        if state.get("running"):
            return False
        if not force and state.get("day") == today:
            return False
        state["day"] = today
        state["results"] = {}
        state["model_failures"] = {}
        state["buffer_key"] = ""
        state["buffer_ready_at"] = ""
        state["last_good_key"] = ""
        state["last_good_at"] = ""
        state["note"] = "Yeni gün: model limitleri sıfırlandı, tüm modeller limitli kabul ediliyor."
        save_state()
    return True


def failed_today(key):
    """Model bugün hata/limit kaydı aldı mı?

    Kayıt yoksa model "limiti var" kabul edilir; ayrı sohbette test edilmez.
    """
    today = today_key()
    ev = (state.get("model_failures") or {}).get(key)
    if ev:
        try:
            if datetime.fromtimestamp(float(ev)).strftime(DAY_FMT) == today:
                return True
        except Exception:
            pass
    r = state.get("results", {}).get(key) or {}
    if not r or r.get("kind") == "ok":
        return False
    d = _stamp_date(r.get("tested", ""))
    return bool(d and d.strftime(DAY_FMT) == today)


def recent_failure(key):
    # Günlük kural: bugün hata/limit alan model bugün tekrar seçilmez.
    return failed_today(key)


def mark_model_failed(model, reason="", quota=False):
    """Yeniden gonderimde hata veren modeli bugun icin havuzdan cikar.

    quota yalnizca yapisal kota/limit kaniti varsa True gecilir; sebep
    metnindeki kelimelere bakarak kota sayilmaz.
    """
    key = mkey(model)
    is_quota = bool(quota)
    with state_lock:
        state.setdefault("model_failures", {})[key] = time.time()
        prev = state["results"].get(key) or {}
        state["results"][key] = {
            "key": key,
            "name": prev.get("name") or model.get("name") or model.get("id", ""),
            "provider": model.get("providerID", ""),
            "kind": "quota" if is_quota else "other",
            "label": "Kota/Limite takıldı" if is_quota else "Hata",
            "detail": (reason or "Yeniden gönderimde hata verdi")[:200],
            "reset": prev.get("reset", ""),
            "tested": stamp(),
        }
        if state.get("last_good_key") == key:
            state["last_good_key"] = ""
            state["last_good_at"] = ""
        save_state()


def fresh_ok(key):
    """Model son 30 dk icinde gercekten calistigi dogrulandi mi?

    Failover'da probe beklemeden kullanilabilir model havuzu bunu kullanir.
    Buffer/last_good tek basina yeterli degil: baska bir sohbette hata alan
    model bunlardan biri olabilir; havuzdaki diger modeller devreye girer.
    """
    r = state["results"].get(key)
    if not r or r.get("kind") != "ok":
        return False
    try:
        t = datetime.strptime(r["tested"], "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - t).total_seconds() < QUOTA_CACHE_SECONDS
    except Exception:
        return False


def order_ids():
    """Kaydedilmis siralamayi model kimliklerine cevir (eski 'saglayici::model' kayitlariyla uyumlu)."""
    ids = []
    for k in state.get("model_order") or []:
        mid = str(k).split("::", 1)[-1] if "::" in str(k) else str(k)
        if mid and mid not in ids:
            ids.append(mid)
    return ids


def is_deepseek(model):
    """Model deepseek ailesinden mi? (id veya gorunen ad uzerinden)"""
    text = (str(model.get("id", "")) + " " + str(model.get("name", ""))).lower()
    return "deepseek" in text


def default_rank(model):
    """Varsayilan siralama: once yerlesik/ozel kalite puani, sonra saglayici/id."""
    return (-score_for(model), provider_rank(model), str(model.get("id", "")))


def _normalize_score_payload(payload):
    """{id:score} veya [{id,score}] veya {models:[...]} formatini kabul eder."""
    out = {}
    if isinstance(payload, dict) and isinstance(payload.get("models"), list):
        payload = payload["models"]
    if isinstance(payload, dict):
        items = payload.items()
    elif isinstance(payload, list):
        items = []
        for it in payload:
            if isinstance(it, dict):
                mid = it.get("id") or it.get("model") or it.get("name")
                sc = it.get("score") if "score" in it else it.get("value")
                if mid is not None and sc is not None:
                    items.append((mid, sc))
        items = list(items)
    else:
        return out
    for mid, sc in items:
        try:
            out[str(mid)] = max(0, min(100, int(float(sc))))
        except Exception:
            continue
    return out


def fetch_score_source(url):
    url = str(url or "").strip()
    if not url:
        return {"ok": False, "error": "no_url"}
    req = urllib.request.Request(url, headers={"User-Agent": "opencode-dashboard"})
    with urllib.request.urlopen(req, timeout=15) as r:
        raw = r.read().decode("utf-8", "replace")
    payload = json.loads(raw)
    scores = _normalize_score_payload(payload)
    if not scores:
        return {"ok": False, "error": "no_scores"}
    return {"ok": True, "scores": scores, "count": len(scores)}


def auto_sort_models(models, use_source=False):
    """Sabitlenmis modelleri yerinde birakip digerlerini puana gore siralar."""
    uniq = dedupe_models(list(models))
    ids = [m.get("id", "") for m in ordered_models(uniq)]
    if not ids:
        ids = [m.get("id", "") for m in sorted(uniq, key=default_rank)]
    pinned = set(state.get("pinned_models") or [])
    pinned_slots = [(i, mid) for i, mid in enumerate(ids) if mid in pinned]
    free = [mid for mid in ids if mid not in pinned]
    by_id = {m.get("id", ""): m for m in uniq}
    # bilinmeyen id'ler (model listesinde yoksa) sona
    free_known = [mid for mid in free if mid in by_id]
    free_unknown = [mid for mid in free if mid not in by_id]
    free_known.sort(key=lambda mid: default_rank(by_id[mid]))
    free_sorted = free_known + free_unknown
    new_ids = [None] * len(ids)
    for i, mid in pinned_slots:
        if i < len(new_ids):
            new_ids[i] = mid
    it = iter(free_sorted)
    for i in range(len(new_ids)):
        if new_ids[i] is None:
            try:
                new_ids[i] = next(it)
            except StopIteration:
                new_ids[i] = None
    # append leftovers (shouldn't happen)
    for mid in free_sorted:
        if mid not in new_ids:
            new_ids.append(mid)
    result = [mid for mid in new_ids if mid]
    # unique preserve
    seen = set()
    out = []
    for mid in result:
        if mid not in seen:
            seen.add(mid)
            out.append(mid)
    return out


def ordered_models(models):
    """Modelleri sadece modele gore sirala. Saglayici siralama olcutu degildir.

    Ayni modelin farkli saglayicilari yan yana durur; once tercih edilen saglayici gelir.
    Siralama kaydi yoksa once deepseek modelleri, sonra kalite puani (yuksek -> dusuk).
    """
    ids = order_ids()
    if not ids:
        return sorted(models, key=default_rank)
    rank = {mid: i for i, mid in enumerate(ids)}
    known = [m for m in models if m.get("id", "") in rank]
    unknown = [m for m in models if m.get("id", "") not in rank]
    known.sort(key=lambda m: (rank.get(m.get("id", ""), 9999), provider_rank(m)))
    unknown.sort(key=default_rank)
    return known + unknown


def candidates_for(models, ref, need_media=False):
    """Tercih siralamasina gore, mevcut model haric tum modelleri sirala.

    need_media=True ise medya (resim/ses/video) desteklemeyen modeller elenir;
    siralama yine dashboard listesindeki 1. siradan son siraya dogrudur.
    """
    ordered = ordered_models(models)
    current_key = refkey(ref)
    out = [m for m in ordered if mkey(m) != current_key]
    if need_media:
        out = [m for m in out if supports_media(m)]
    return out


# --------------------------------------------------------------------------
# Test a model in a throwaway session (minimum tokens, real chat untouched)
# --------------------------------------------------------------------------

def test_model(model, sid):
    key = mkey(model)
    ref = {"id": model["id"], "providerID": model["providerID"]}
    with state_lock:
        state["current"] = model.get("name", model["id"])
        state["current_key"] = key

    try:
        api("POST", f"/api/session/{sid}/model", {"model": ref}, timeout=15)
    except Exception as e:
        return make_result(model, "other", "Modele geçilemedi", str(e)[:200])

    try:
        before = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
    except Exception:
        before = []
    idle_before = max([m.get("time", {}).get("created", 0) for m in before if m.get("type") == "idle"], default=0)

    try:
        resp = api("POST", f"/api/session/{sid}/prompt", {"text": TEST_TEXT}, timeout=20)
        start = ((resp.get("data") or {}).get("time") or {}).get("created") or now_ms()
    except ApiError as e:
        try:
            err = json.loads(e.body).get("error", {})
        except Exception:
            err = {"message": e.body, "status": e.status}
        kind, label, detail, reset = explain_error(err)
        return make_result(model, kind, label, detail, reset)
    except Exception as e:
        return make_result(model, "other", "Mesaj gönderilemedi", str(e)[:200])

    deadline = time.time() + POLL_TIMEOUT
    last_assistant = None
    while time.time() < deadline:
        if stop_flag.is_set():
            return make_result(model, "aborted", "İşlem durduruldu", "Test kullanıcı tarafından durduruldu.")
        try:
            msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
        except Exception as e:
            return make_result(model, "other", "Yanıt okunamadı", str(e)[:200])

        fresh = chronological([m for m in msgs if (m.get("time") or {}).get("created", 0) > idle_before])
        assistants = [m for m in fresh if m.get("type") == "assistant"]
        if assistants:
            last_assistant = assistants[-1]
        idles = [m for m in fresh if m.get("type") == "idle"
                 and (m.get("time") or {}).get("created", 0) >= start - 1500]

        if idles:
            idle = idles[-1]
            err = idle.get("error") or (last_assistant or {}).get("error")
            outcome = idle.get("outcome", "")
            if err or outcome == "failed":
                kind, label, detail, reset = explain_error(err, last_assistant)
                return make_result(model, kind, label, detail, reset)
            if outcome == "interrupted":
                return make_result(model, "aborted", "İşlem durduruldu", "Yanıt üretimi kesildi.")
            tokens = (last_assistant or {}).get("tokens") or {}
            detail = f"Yanıt verdi — {tokens.get('input', 0)} giriş + {tokens.get('output', 0)} çıkış token"
            cached = (tokens.get("cache") or {}).get("read", 0)
            if cached:
                detail += f", {cached} önbellek"
            return make_result(model, "ok", "Çalışıyor (limit var)", detail)

        time.sleep(1)

    return make_result(model, "timeout", "Zaman aşımı", f"{POLL_TIMEOUT} saniye içinde yanıt gelmedi.")


def finish_run(note):
    global finish_signal
    with state_lock:
        state["running"] = False
        state["current"] = ""
        state["current_key"] = ""
        state["finished"] = stamp()
        state["note"] = note
        save_state()
    finish_signal = True


# --------------------------------------------------------------------------
# Failover: test the next models in a throwaway session, switch the target chat
# --------------------------------------------------------------------------

def apply_model(sid, model):
    """Secili modeli sohbete uygula; gerekiyorsa varyantlari sirayla dene."""
    base = {"id": model["id"], "providerID": model["providerID"]}
    variants = [None] + [v.get("id") for v in (model.get("variants") or []) if v.get("id")]
    for variant in variants:
        ref = dict(base)
        if variant:
            ref["variant"] = variant
        try:
            api("POST", f"/api/session/{sid}/model", {"model": ref}, timeout=15)
            return True
        except Exception:
            continue
    return False


def get_last_user_text(sid):
    """Sohbetin son kullanici mesajinin metnini döndür."""
    try:
        msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or [])
        user_msgs = [m for m in msgs if m.get("type") == "user"]
        if not user_msgs:
            return ""
        last = user_msgs[-1]
        return str(last.get("text", "") or "").strip()
    except Exception:
        return ""


def user_files(sid, created):
    """Belirli bir kullanici mesajinin dosyalarini (medya) dondurur.

    Resim/foto gibi ekler mesaj listesinde ayri bir 'user' kaydi olarak
    'files' alaniyla gelir. Metin mesajindan hemen sonra olusturulurlar;
    bu yuzden created zamanina en yakin sonraki files'li kayit alınır.
    """
    try:
        msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or [])
        # 1) Ayni created zamanina sahip files'li kayit
        same = [m for m in msgs
                if m.get("type") == "user" and m.get("files")
                and (m.get("time") or {}).get("created", 0) == created]
        if same:
            return same[-1].get("files") or []
        # 2) Metinden sonraki en yakin files'li kayit (5 sn pencere)
        after = [m for m in msgs
                 if m.get("type") == "user" and m.get("files")
                 and 0 <= (m.get("time") or {}).get("created", 0) - created <= 5000]
        if after:
            return after[-1].get("files") or []
    except Exception:
        pass
    return []


def last_turn_needs_retry(sid):
    """Gercekten son gonderilen kullanici mesajini bul; yarim/yanitsiz/hataliysa dondur.

    OpenCode mesaj listesi ters kronolojik geldigi once chronological() ile duzeltiyoruz.
    Tamamlanmis, basarili yanitlanmis mesaj icin (None, "") dondurur.
    """
    try:
        msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or [])
        user_msgs = [m for m in msgs if m.get("type") == "user"]
        if not user_msgs:
            return None, ""
        last_user = user_msgs[-1]  # artik GERCEKTEN en yeni kullanici mesaji
        user_created = (last_user.get("time") or {}).get("created", 0)
        user_text = str(last_user.get("text", "") or "").strip()
        if not user_text:
            return None, ""

        # Bu kullanici mesajindan SONRA gelen olaylar
        after = [(m.get("time") or {}).get("created", 0) > user_created for m in msgs]
        after_msgs = [m for m, ok in zip(msgs, after) if ok]

        asst_after = [m for m in after_msgs if m.get("type") == "assistant"]
        idle_after = [m for m in after_msgs if m.get("type") == "idle"]

        # 1) Son mesajdan sonra GERCEK model hatasi var mi? -> yeniden gonder.
        #    Yalnizca yapisal error alani / basarisiz tur sayilir; normal yanit
        #    metnindeki "limit" gibi ifadeler hata kaniti degildir.
        for m in after_msgs:
            if m.get("type") not in ("assistant", "idle"):
                continue
            err = m.get("error") or {}
            if err:
                et = str(err.get("type") or "").lower()
                em = str(err.get("message") or "").lower()
                if "abort" in et or "interrupt" in et or "abort" in em or "interrupt" in em:
                    continue
                return user_created, user_text
            if m.get("outcome") == "failed":
                return user_created, user_text

        # 2) Hic assistant yaniti / basarili idle yoksa -> sunucuya ulasmamis/yanitsiz
        if not asst_after and not any(m.get("outcome") == "succeeded" for m in idle_after):
            return user_created, user_text

        # 3) Basarili idle + assistant varsa -> tamamlandi, bosuna tekrar gonderme
        if any(m.get("outcome") == "succeeded" for m in idle_after):
            return None, ""

        # 4) Assistant var ama idle yok -> hala uretiliyor olabilir, dokunma
        if asst_after:
            return None, ""

        return None, ""
    except Exception:
        return None, ""


def capture_pending_retry(sid, err_created=0):
    """Hata TESPIT EDILDIGI ANDA son kullanici mesajini yakala.

    Revert islemi basarisiz mesaji silebildigi icin, sonradan mesaj listesinden
    'son mesaj' aramak yanlis/ tamamlanmis eski mesaji bulur. Bu yuzden metni
    hata aninda kaydedip failover'da onu kullaniriz.
    """
    try:
        msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or [])
        users = [m for m in msgs if m.get("type") == "user"]
        if not users:
            return None
        cand = None
        if err_created:
            prior = [m for m in users if (m.get("time") or {}).get("created", 0) <= err_created]
            if prior:
                cand = prior[-1]
        if cand is None:
            cand = users[-1]
        uc = (cand.get("time") or {}).get("created", 0)
        text = str(cand.get("text", "") or "").strip()
        if not text:
            return None
        # Bu mesajdan once basarili yanit varsa zaten tamamlanmistir, resend edilmez.
        between = [m for m in msgs if uc < (m.get("time") or {}).get("created", 0) <= err_created]
        if err_created and any(m.get("outcome") == "succeeded" for m in between):
            return None
        # Medya ekleri de yakala: revert onlari da silebilir.
        files = user_files(sid, uc)
        pending = {"sid": sid, "text": text, "created": uc, "captured": stamp()}
        if files:
            pending["files"] = files
        with state_lock:
            state["pending_retry"] = pending
            save_state()
        return pending
    except Exception:
        return None


def revert_and_resend(sid, user_text, winner, revert_if_match=True, files=None, captured_created=0):
    """Basarisiz yaniti geri al, modele gec ve kullanici mesajini yeniden gonder.

    revert_if_match=True ise sadece sohbetteki son kullanici mesaji bu metinse revert yapilir.
    Hata alan mesaj otomatik silinmisse revert atlanir, dogrudan yeniden gonderilir.
    files verilirse medya ekleri de yeniden gonderilir (data URI formatina cevrilir).
    captured_created: yakalanan mesajin zaman damgasi. Daha yeni bir kullanici mesaji
    geldiyse eski mesaji tekrar gonderme (duplicate korumasi).
    """
    if not user_text:
        return False
    try:
        # 1. Basarisiz/yanitsiz mesaji geri al (kullanici mesajina kadar revert)
        msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or [])
        user_msgs = [m for m in msgs if m.get("type") == "user"]
        asst_after = False
        reverted = False
        should_revert = True
        if user_msgs:
            last_user = user_msgs[-1]
            last_user_id = last_user.get("id")
            user_created = (last_user.get("time") or {}).get("created", 0)
            current_text = str(last_user.get("text", "") or "").strip()
            if revert_if_match and current_text != str(user_text).strip():
                # Kullanici bu arada yeni bir mesaj yazdiysa eski mesaji tekrar gonderme.
                try:
                    newer = int(captured_created or 0) and user_created > int(captured_created)
                except Exception:
                    newer = False
                if newer:
                    return False
                # Hata alan mesaj zaten silinmis: tamamlanmis eski mesaji revert etme.
                should_revert = False
            asst_after = any(m.get("type") == "assistant"
                             and (m.get("time") or {}).get("created", 0) > user_created
                             for m in msgs)
            if should_revert:
                try:
                    api("POST", f"/api/session/{sid}/revert/stage",
                        {"messageID": last_user_id}, timeout=15)
                    api("POST", f"/api/session/{sid}/revert/commit", {}, timeout=15)
                    reverted = True
                except Exception:
                    try:
                        api("DELETE", f"/api/session/{sid}/revert", timeout=10)
                    except Exception:
                        pass

        # Metin hala sohbette, yanit yoksa ve revert basarisizsa duplicate olmasin diye gonderme.
        if should_revert and user_msgs and (not asst_after) and (not reverted):
            apply_model(sid, winner)
            return False

        # 2. Modele gec
        apply_model(sid, winner)

        # 3. Kullanici mesajini yeniden gonder (medya ekleriyle)
        body = {"text": user_text}
        if files:
            send_files = []
            for f in files:
                if not isinstance(f, dict) or not f.get("data"):
                    continue
                mime = str(f.get("mime") or "application/octet-stream")
                send_files.append({
                    "id": f.get("id") or f.get("name") or "file",
                    "name": str(f.get("name") or "file"),
                    "mime": mime,
                    "uri": f"data:{mime};base64,{f['data']}",
                })
            if send_files:
                body["files"] = send_files
        try:
            r = api("POST", f"/api/session/{sid}/prompt", body, timeout=20)
        except ApiError as e:
            # Model istegi aninda reddetti (or. medya desteklemiyor / 400 / 429).
            # Hatanin gercek turunu dondur; cagiran kota kaniti arayabilsin.
            ferr = {}
            raw = getattr(e, "body", "") or ""
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    inner = parsed.get("error")
                    ferr = inner if isinstance(inner, dict) else parsed
            except Exception:
                pass
            if not isinstance(ferr, dict) or not ferr:
                ferr = {"message": str(raw)[:400]}
            if getattr(e, "status", 0):
                ferr.setdefault("status", e.status)
            return "failed", ferr
        except Exception as e:
            return "failed", {"message": str(e)[:400]}
        start = ((r.get("data") or {}).get("time") or {}).get("created") or now_ms()

        # 4. Yeni yaniti bekle (max 60s)
        deadline = time.time() + 60
        while time.time() < deadline:
            try:
                mlist = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
            except Exception:
                break
            for m in mlist:
                if m.get("type") == "idle" and (m.get("time") or {}).get("created", 0) >= start - 1500:
                    err = m.get("error") or {}
                    outcome = m.get("outcome", "")
                    if err or outcome == "failed":
                        # Model mesaji kabul etmedi: asil hata turunu dondur.
                        ferr = err if isinstance(err, dict) and err else {
                            "type": "idle-failed", "message": "Yanıt tamamlanamadı"}
                        return "failed", ferr
                    if outcome == "succeeded":
                        return True
            time.sleep(2)
        return False
    except Exception:
        return False


def failover(sid=None, reason="Limit doldu", force=False, trigger_created=None, ref_hint=None, quota=False):
    global last_prewarm_at
    # Guvenlik kilidi: kota/limit kaniti yoksa model ASLA degistirilmez.
    # force yalnizca kullanicinin "siradaki model" gibi manuel istegi icindir.
    if not force and not quota:
        return False
    if not operation_lock.acquire(blocking=False):
        return False
    temp = None
    try:
        with state_lock:
            if state["running"]:
                return False
            # Durdurulduysa tekrar acilana kadar otomatik failover yapilmaz.
            if stop_flag.is_set() and not force:
                return False
            stop_flag.clear()
            state["running"] = True
            state["done"] = 0
            if force:
                state["results"] = {}
            state["started"] = stamp()
            state["finished"] = ""
            state["note"] = reason
            save_state()

        if not sid:
            sid = get_primary_session()
        if not sid:
            finish_run("Açık sohbet bulunamadı.")
            return True

        try:
            sinfo = api("GET", f"/api/session/{sid}", timeout=10).get("data", {})
        except Exception:
            sinfo = {}
        stitle = (sinfo.get("title") or sid[:14])[:40]

        models = get_models()
        # Izleyici sohbetin modelini zaten biliyor: /api/session failsa bile hata
        # alan model dogru tespit edilsin ve hazir havuzdan cikarilmasin.
        ref = ref_hint if (ref_hint and ref_hint.get("id")) else current_model(sid)

        # Hataya dusen modeli hemen "basarisiz" olarak kaydet: tekrar tekrar test edilmesin.
        ref_k = refkey(ref)
        if ref_k and ref_k != "None::None":
            is_quota = bool(quota)
            fail_kind = "quota" if is_quota else "other"
            fail_label = "Kota/Limite takıldı" if is_quota else "Hata verdi"
            with state_lock:
                prev = state["results"].get(ref_k, {})
                # Mevcut basarili kaydi ezme; hata/kota ise guncelle.
                if prev.get("kind") != "ok" or is_quota:
                    state["results"][ref_k] = {
                        "key": ref_k,
                        "name": prev.get("name") or ref.get("id", ref_k),
                        "provider": ref.get("providerID", ""),
                        "id": ref.get("id", ""),
                        "kind": fail_kind,
                        "label": fail_label,
                        "detail": (reason or "")[:200],
                        "reset": prev.get("reset", ""),
                        "tested": stamp(),
                    }
                # Hataya dusen model artik "iyi" sayilmaz.
                if state.get("last_good_key") == ref_k:
                    state["last_good_key"] = ""
                    state["last_good_at"] = ""
                # Kisa sureli hata olayi: "Hata" etiketi genel olsa bile bu model
                # havuzdan/probe listesinden cikar (ayni model tekrar secilmesin).
                fails = state.setdefault("model_failures", {})
                for old in [k for k, v in fails.items() if time.time() - float(v) > 86400]:
                    fails.pop(old, None)
                fails[ref_k] = time.time()
                save_state()

        # Medya ihtiyaci: hata aninda yakalanan mesajda (varsa) dosya eki var mi?
        _p = state.get("pending_retry") or {}
        need_media = bool(_p.get("sid") == sid and _p.get("files"))
        if not need_media:
            try:
                _msgs = chronological(api("GET", f"/api/session/{sid}/message", timeout=10).get("data") or [])
                _users = [m for m in _msgs if m.get("type") == "user"]
                if _users:
                    _uc = (_users[-1].get("time") or {}).get("created", 0)
                    need_media = bool(user_files(sid, _uc))
            except Exception:
                need_media = False

        order = candidates_for(models, ref, need_media=need_media)
        # Medya destekleyen model kalmadiysa tum listeyle devam et (medya olsa bile).
        if need_media and not order:
            order = candidates_for(models, ref)
        with state_lock:
            state["total"] = len(order)
            save_state()

        winner = None
        skipped_keys = []

        # Yeni kural: model bugün hata/limit almadıysa limiti var kabul edilir.
        # Ayrı sohbette test etmek yerine doğrudan yarım kalan sohbete uygulanır;
        # limiti olup olmadığı o sohbetin yanıtıyla kesinleşir.
        for m in order:
            if stop_flag.is_set():
                break
            if not recent_failure(mkey(m)):
                winner = m
                break
        if winner:
            with state_lock:
                state["done"] = 1
                state["total"] = 1
                state["note"] = (reason + " → " + str(winner.get("name") or winner.get("id") or "")
                                 + " doğrudan uygulanıyor...")
                save_state()

        # Tüm adaylar bugün hata verdiyse günlük işaretleri bir kez sıfırla, baştan dene.
        if not winner and not stop_flag.is_set() and order:
            with state_lock:
                for m in order:
                    k = mkey(m)
                    state["model_failures"].pop(k, None)
                    r = state["results"].get(k)
                    if r and r.get("kind") != "ok":
                        state["results"].pop(k, None)
                state["note"] = reason + " → Liste bitti, günlük işaretler sıfırlanıp baştan deneniyor..."
                save_state()
            winner = order[0]

        # Secilen modeli hem hata alan sohbete hem de o an acik olan sohbete uygula.
        # Sadece yarim/yanitsiz/basarisiz son mesaj varsa revert+resend yap.
        # Tamamlanmis eski mesaji bosuna tekrar gonderme.
        applied = []
        resent = False
        open_sid = get_primary_session()

        # Once hata aninda yakalanan mesaji kullan (revert ile silinmis olabilir).
        pending = state.get("pending_retry") or {}
        retry_text = ""
        retry_files = None
        retry_created = 0
        if pending.get("sid") == sid and pending.get("text"):
            try:
                cap = datetime.strptime(pending["captured"], "%Y-%m-%d %H:%M:%S")
                if (datetime.now() - cap).total_seconds() < 600:
                    retry_text = str(pending["text"])
                    retry_files = pending.get("files")
                    retry_created = int(pending.get("created") or 0)
            except Exception:
                pass
        if not retry_text:
            retry_created, retry_text = last_turn_needs_retry(sid)
            if retry_created:
                retry_files = user_files(sid, retry_created)

        # Mesajda medya varsa yeni model medya desteklemek zorunda.
        need_media = bool(retry_files)

        # Kullanici failover surerken elle baska bir model sectiyse ona dokunma.
        manual_override = False
        if winner and not force:
            try:
                cur_now = current_model(sid)
            except Exception:
                cur_now = {}
            now_key = refkey(cur_now) if cur_now.get("id") else ""
            if now_key and now_key not in (refkey(ref), mkey(winner)):
                manual_override = True

        if winner and not manual_override:
            tried = set()
            resend_error = ""
            # Modeli sohbette dene; yanıt vermezse sıradaki adaya geç.
            for _attempt in range(len(order) + 2):
                if not winner:
                    break
                tried.add(mkey(winner))
                # Hata alan sohbette: yarim/yanitsiz mesaj varsa revert + resend
                if retry_text:
                    outcome = revert_and_resend(
                        sid, retry_text, winner, revert_if_match=True,
                        files=retry_files, captured_created=retry_created)
                    ferr = {}
                    if isinstance(outcome, tuple):
                        outcome, ferr = outcome[0], (outcome[1] if len(outcome) > 1 else {})
                    if outcome == "failed":
                        # Secilen model mesaji kabul etmedi. Yeni modeli ancak
                        # yapisal kota kaniti (veya gecersiz model/anahtar) varsa
                        # havuzdan cikar; gecici hatada modeli suclama, baska
                        # modele gecme.
                        ferr = ferr if isinstance(ferr, dict) else {}
                        if ferr:
                            fkind, flabel, fdetail, freset = explain_error(ferr)
                        else:
                            fkind, flabel, fdetail, freset = (
                                "other", "Hata", "Yeniden gönderim reddedildi", "")
                        fquota = err_quota_evidence(ferr)
                        if fquota or fkind in ("auth", "model"):
                            mark_model_failed(
                                winner, f"{flabel}: {fdetail}"[:200], quota=fquota)
                            winner = None
                            for cand in order:
                                ck = mkey(cand)
                                if ck in tried or recent_failure(ck):
                                    continue
                                if need_media and not supports_media(cand):
                                    continue
                                winner = cand
                                break
                            continue
                        # Gecici/sunucu/iptal/bilinmeyen hata: model calisiyor
                        # olabilir; secili modeli koru, kullanici tekrar gondersin.
                        try:
                            apply_model(sid, winner)
                        except Exception:
                            pass
                        with state_lock:
                            state["results"][mkey(winner)] = make_result(
                                winner, fkind, flabel, fdetail, freset)
                            save_state()
                        applied.append(sid)
                        resend_error = f"{flabel}: {fdetail}"[:160]
                        break
                    if outcome:
                        applied.append(sid)
                        resent = True
                        # Sohbette yanıt geldi: bu modelin limiti olduğu kesinleşti.
                        with state_lock:
                            state["results"][mkey(winner)] = make_result(
                                winner, "ok", "Çalışıyor (limit var)",
                                "Sohbette yanıt verdi; limiti var.")
                            save_state()
                        break
                if apply_model(sid, winner):
                    applied.append(sid)
                break

            # Acik sohbet (farkliysa) sadece model degistir
            if winner and open_sid and open_sid != sid:
                if apply_model(open_sid, winner):
                    applied.append(open_sid)

        if retry_text:
            with state_lock:
                state["pending_retry"] = {}
                save_state()

        # Yeniden gonderim basarisiz olduysa yeni hata da "islenmis" sayilsin:
        # ayni mesaji 3 saniyede bir tekrar tekrar gonderme.
        if retry_text and sid not in applied:
            try:
                tmsgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
                tcreated = latest_error_created(tmsgs)
            except Exception:
                tcreated = 0
            if tcreated:
                with state_lock:
                    state["handled_errors"][sid] = max(
                        state["handled_errors"].get(sid, 0), tcreated)

        # Modeli degistirdigimiz sohbetlerdeki eski hata mesajlarini "islenmis" say.
        for t in applied:
            try:
                tmsgs = api("GET", f"/api/session/{t}/message", timeout=15).get("data") or []
                tcreated = latest_error_created(tmsgs)
            except Exception:
                tcreated = 0
            with state_lock:
                state["handled_errors"][t] = max(state["handled_errors"].get(t, 0), tcreated)

        now = now_ms()
        with state_lock:
            if not winner:
                state["pending_retry"] = {}
            state["cooldown_until"] = time.time() + COOLDOWN_SECONDS
            state["session_baselines"][sid] = {"updated": now, "last_created": now}
            for t in applied:
                state["session_baselines"][t] = {"updated": now, "last_created": now}
            if winner and applied:
                wk = mkey(winner)
                state["winner"] = wk
                state["primary_sid"] = applied[-1]
                state["watch_model"] = wk
                state["last_good_key"] = wk
                state["last_good_at"] = stamp()
                # Tampon tuketildiyse temizle; watcher siradaki 1 modeli tekrar hazirlar.
                if state.get("buffer_key") == wk:
                    state["buffer_key"] = ""
                    state["buffer_ready_at"] = ""
                where = "açık sohbetine" if applied[-1] != sid else f"'{stitle}' sohbetine"
                if resent:
                    note = f"{reason} → {winner.get('name')} {where} seçildi. Yarım/yanıtsız mesaj geri alınıp yeniden gönderildi, kaldığın yerden devam edebilirsin."
                elif resend_error:
                    note = (f"{reason} → {winner.get('name')} {where} seçildi; ancak yarım mesaj "
                            f"yeniden gönderilemedi ({resend_error}). Lütfen mesajı tekrar gönder.")
                elif retry_text:
                    note = f"{reason} → {winner.get('name')} {where} seçildi. Yarım/yanıtsız mesaj algılandı; modeli değiştirdim, tekrar göndermek için gönder'e basabilirsin."
                else:
                    note = f"{reason} → {winner.get('name')} {where} seçildi. Tamamlanmış mesajlara dokunulmadı, kaldığın yerden devam edebilirsin."
                state["failovers"].append({"time": stamp(), "session": stitle, "from": refkey(ref),
                                           "to": mkey(winner), "reason": reason,
                                           "applied": applied, "resent": resent})
            elif stop_flag.is_set():
                note = "İşlem durduruldu."
            elif manual_override:
                note = (f"{reason} → kullanıcı bu arada başka bir model seçti; "
                        "otomatik değişiklik yapılmadı, seçimin korundu.")
            else:
                extra = f" ({len(skipped_keys)} model önce denendi, tekrar denendi)" if skipped_keys else ""
                note = f"'{stitle}': {reason} → çalışan model bulunamadı{extra}."
            state["failovers"] = state["failovers"][-20:]
            if trigger_created and sid:
                state["handled_errors"][sid] = max(state["handled_errors"].get(sid, 0), trigger_created)
        finish_run(note)
        if winner and applied:
            last_prewarm_at = 0  # siradaki tamponu hemen hazirla
        return True
    except Exception as e:
        finish_run(f"Hata: {str(e)[:150]}")
        if trigger_created and sid:
            with state_lock:
                state["handled_errors"][sid] = max(state["handled_errors"].get(sid, 0), trigger_created)
                save_state()
        return True
    finally:
        # Hata/erken cikis dahil her durumda bos test sohbetini sil.
        if temp:
            drop_session(temp)
        operation_lock.release()


def run_one(key, force=False):
    if not operation_lock.acquire(blocking=False):
        return
    temp = None
    try:
        with state_lock:
            if state["running"]:
                return
            stop_flag.clear()
            state["running"] = True
            state["total"] = 1
            state["done"] = 0
            state["started"] = stamp()
            state["finished"] = ""
            state["note"] = "Manuel model testi"
            save_state()
        sid = get_primary_session()
        models = get_models()
        model = next((m for m in models if mkey(m) == key), None)
        if not sid or not model:
            finish_run("Sohbet veya model bulunamadı.")
            return
        temp = make_temp_session()
        res = test_model(model, temp)
        drop_session(temp)
        temp = None
        if res["kind"] == "ok":
            apply_model(sid, model)
            with state_lock:
                state["winner"] = key
                state["primary_sid"] = sid
                state["watch_model"] = key
        with state_lock:
            state["results"][key] = res
            state["done"] = 1
            state["cooldown_until"] = time.time() + COOLDOWN_SECONDS
        msg = f"{model.get('name')}: {res['label']}"
        if res["kind"] == "ok":
            msg += " — açık sohbete seçildi, kaldığın yerden devam edebilirsin."
        finish_run(msg)
    except Exception as e:
        finish_run(f"Hata: {str(e)[:150]}")
    finally:
        if temp:
            drop_session(temp)
        operation_lock.release()


# --------------------------------------------------------------------------
# Buffer: keep next preferred model pre-warmed for fast failover
# --------------------------------------------------------------------------

def prewarm_buffer():
    """Sıradaki modeli tampon olarak işaretle.

    Günlük kurala göre model bugün hata almadıysa "limiti var" kabul edilir;
    bu yüzden ayrı sohbette test edilmez. Tampon yalnızca sıradaki tercih
    edilen adayı gösterir.
    """
    if state["running"]:
        return
    try:
        models = get_models()
        if not models:
            return
        ref = {}
        sid = get_primary_session()
        if sid:
            ref = current_model(sid)
        if not ref.get("id"):
            wk = state.get("watch_model", "")
            if wk and "::" in wk:
                p, i = wk.split("::", 1)
                ref = {"providerID": p, "id": i}

        cands = candidates_for(models, ref) if ref.get("id") else ordered_models(models)
        target = next((m for m in cands if not recent_failure(mkey(m))), None)
        with state_lock:
            if target:
                state["buffer_key"] = mkey(target)
                state["buffer_ready_at"] = stamp()
                if not state.get("last_good_key"):
                    state["last_good_key"] = mkey(target)
                    state["last_good_at"] = stamp()
            save_state()
    except Exception:
        pass


def test_model_quiet(model, sid):
    """Buffer prewarm icin sessiz test - state['running']/UI notlarini kirletmez."""
    key = mkey(model)
    ref = {"id": model["id"], "providerID": model["providerID"]}
    try:
        api("POST", f"/api/session/{sid}/model", {"model": ref}, timeout=15)
    except Exception as e:
        return make_result(model, "other", "Modele geçilemedi", str(e)[:200])

    try:
        before = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
    except Exception:
        before = []
    idle_before = max([m.get("time", {}).get("created", 0) for m in before if m.get("type") == "idle"], default=0)

    try:
        resp = api("POST", f"/api/session/{sid}/prompt", {"text": TEST_TEXT}, timeout=20)
        start = ((resp.get("data") or {}).get("time") or {}).get("created") or now_ms()
    except ApiError as e:
        try:
            err = json.loads(e.body).get("error", {})
        except Exception:
            err = {"message": e.body, "status": e.status}
        kind, label, detail, reset = explain_error(err)
        return make_result(model, kind, label, detail, reset)
    except Exception as e:
        return make_result(model, "other", "Mesaj gönderilemedi", str(e)[:200])

    deadline = time.time() + 20  # buffer probe kisa
    last_assistant = None
    while time.time() < deadline:
        try:
            msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
        except Exception as e:
            return make_result(model, "other", "Yanıt okunamadı", str(e)[:200])
        fresh = chronological([m for m in msgs if (m.get("time") or {}).get("created", 0) > idle_before])
        assistants = [m for m in fresh if m.get("type") == "assistant"]
        if assistants:
            last_assistant = assistants[-1]
        idles = [m for m in fresh if m.get("type") == "idle"
                 and (m.get("time") or {}).get("created", 0) >= start - 1500]
        if idles:
            idle = idles[-1]
            err = idle.get("error") or (last_assistant or {}).get("error")
            outcome = idle.get("outcome", "")
            if err or outcome == "failed":
                kind, label, detail, reset = explain_error(err, last_assistant)
                return make_result(model, kind, label, detail, reset)
            if outcome == "interrupted":
                return make_result(model, "aborted", "İşlem durduruldu", "Yanıt üretimi kesildi.")
            if outcome == "succeeded":
                text = str(last_assistant.get("text", "")) if last_assistant else ""
                detail = text.strip()[:120] or "Yanıt alındı"
                return make_result(model, "ok", "Çalışıyor", detail)
        time.sleep(2)
    return make_result(model, "timeout", "Zaman aşımı", "20 saniye içinde yanıt gelmedi.")


def maybe_prewarm():
    """Sıradaki adayı tampon olarak işaretle (ayrı sohbette test etmeden)."""
    global last_prewarm_at
    now = time.time()
    if now - last_prewarm_at < 45:
        return
    if state.get("running"):
        return
    if not prewarm_lock.acquire(blocking=False):
        return
    last_prewarm_at = now
    try:
        prewarm_buffer()
    finally:
        prewarm_lock.release()


# --------------------------------------------------------------------------
# Watcher: monitors EVERY recent chat (local-only, no external API calls)
# --------------------------------------------------------------------------

def watcher_loop():
    last_full = 0.0
    last_cleanup = 0.0
    seen_success_scan = set()
    while True:
        try:
            # Durdurulduysa (kirmizi buton) hicbir tarama/temizlik yapma.
            # Yeniden baslatilana kadar tamamen pasif kal.
            if stop_flag.is_set():
                time.sleep(MEDIA_POLL_SECONDS)
                continue
            # Kullanici mesaji gonderirken modeli ASLA otomatik degistirme.
            # Model secimi sadece gercek bir hata goruldugunde (failover) yapilir.

            # Periyodik temizlik: yarida kalmis bos test sohbetlerini sil.
            if time.time() - last_cleanup > 300 and not state["running"]:
                last_cleanup = time.time()
                cleanup_temp_sessions()

            # Hata taramasi daha seyrek (WATCH_INTERVAL).
            if time.time() - last_full < WATCH_INTERVAL:
                time.sleep(max(0.5, WATCH_INTERVAL - (time.time() - last_full)))
                continue
            last_full = time.time()
            # 10 dakikadan eski yarim mesaj kaydini temizle (baska failover tetiklenmezse kalmasin).
            _p = state.get("pending_retry") or {}
            if _p.get("captured"):
                try:
                    _cap = datetime.strptime(_p["captured"], "%Y-%m-%d %H:%M:%S")
                    if (datetime.now() - _cap).total_seconds() > 600:
                        with state_lock:
                            if (state.get("pending_retry") or {}).get("captured") == _p["captured"]:
                                state["pending_retry"] = {}
                                save_state()
                except Exception:
                    pass
            day_changed = daily_reset()
            # Gunluk otomatik siralama (yalnizca yerlesik puanlar/kaynak ayari; dis istek varsayilan yok)
            try:
                if state.get("auto_sort_daily") and state.get("last_auto_sort_day") != today_key() and not state.get("running"):
                    models = get_models()
                    src = str(state.get("score_source_url") or "").strip()
                    if src:
                        try:
                            fetched = fetch_score_source(src)
                            if fetched.get("ok"):
                                with state_lock:
                                    state["score_overrides"] = fetched.get("scores") or {}
                        except Exception:
                            pass
                    ids = auto_sort_models(models)
                    with state_lock:
                        if state.get("auto_sort_daily") and state.get("last_auto_sort_day") != today_key():
                            state["model_order"] = ids
                            state["last_auto_sort_day"] = today_key()
                            save_state()
            except Exception:
                pass
            if state["watch_enabled"] and not state["running"]:
                with state_lock:
                    state["watch_last_check"] = stamp()
                save_state()
            # Cooldown taramayi ENGELLEMEZ: ayni hata handled_errors ile atlanir,
            # baska sohbette yeni hata olursa hemen gorulur. Global bekleme
            # "bazen 15 sn sonra tepki veriyor" sorununun ana nedeniydi.
            if state["watch_enabled"] and not state["running"]:
                sessions, recent = fetch_sessions()
                primary = primary_from_sessions(sessions)
                baselines = state["session_baselines"]
                valid_ids = set(s["id"] for s in recent)

                for k in list(baselines.keys()):
                    if k not in valid_ids:
                        baselines.pop(k, None)
                for k in list(state["handled_errors"].keys()):
                    if k not in valid_ids:
                        state["handled_errors"].pop(k, None)

                with state_lock:
                    if primary:
                        state["primary_sid"] = primary["id"]
                        try:
                            state["watch_model"] = refkey(primary.get("model") or {})
                        except Exception:
                            pass

                trigger = None
                for s in recent:
                    sid = s["id"]
                    updated = (s.get("time") or {}).get("updated", 0)
                    base = baselines.get(sid)
                    if base is None:
                        try:
                            msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
                        except Exception:
                            msgs = []
                        start_err = latest_error_created(msgs)
                        baselines[sid] = {"updated": updated, "last_created": updated}
                        with state_lock:
                            state["handled_errors"][sid] = max(
                                state["handled_errors"].get(sid, 0), start_err)
                        observe_session_success(s.get("model") or {}, msgs)
                        continue
                    if updated <= base.get("updated", 0):
                        # Model daha once test edilmediyse ama sohbette kullanildiysa bir kez kontrol et.
                        mref = s.get("model") or {}
                        mk = refkey(mref) if mref.get("id") else ""
                        if mk and sid not in seen_success_scan:
                            seen_success_scan.add(sid)
                            if not (state.get("results") or {}).get(mk):
                                try:
                                    msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
                                    observe_session_success(mref, msgs)
                                except Exception:
                                    pass
                        continue

                    try:
                        msgs = api("GET", f"/api/session/{sid}/message", timeout=15).get("data") or []
                    except Exception:
                        continue

                    err_created = latest_error_created(msgs)
                    already = state["handled_errors"].get(sid, 0)
                    if err_created > already:
                        users = [m for m in msgs if m.get("type") == "user"]
                        last_user_created = max(
                            ((m.get("time") or {}).get("created", 0) for m in users),
                            default=0)
                        # Hata, en son kullanici mesajindan ONCE olustuysa eski tura
                        # aittir. Kullanici o arada yeni bir mesaj gonderdiyse onu
                        # ele gecirip modelini degistirme.
                        if last_user_created and err_created < last_user_created:
                            with state_lock:
                                state["handled_errors"][sid] = max(already, err_created)
                        # Eski (10 dakikadan onceki) hatalara dokunma, ama isaretle.
                        elif now_ms() - err_created < 10 * 60 * 1000:
                            failure = next((m for m in msgs if is_failure(m)
                                            and (m.get("time") or {}).get("created", 0) == err_created), None)
                            # Sadece gercek kota/limit kaniti model degistirsin; timeout,
                            # server hatasi, ag kopmasi ve digerleri modeli degistirmez.
                            if not failure or not is_quota_error(failure):
                                with state_lock:
                                    state["handled_errors"][sid] = max(already, err_created)
                                continue
                            kind, label, detail, reset = explain_error(failure.get("error") or {})
                            title = (s.get("title") or sid[:14])[:40]
                            trigger = (sid, f"{title}: {label}", err_created, s.get("model") or {})
                            break  # baseline'i ilerletme: islenene kadar tekrar denenir
                        else:
                            with state_lock:
                                state["handled_errors"][sid] = max(already, err_created)

                    observe_session_success(s.get("model") or {}, msgs)
                    base["updated"] = updated
                    base["last_created"] = max(base.get("last_created", 0), updated)

                with state_lock:
                    state["watch_last_check"] = stamp()
                    state["watch_error"] = ""
                    save_state()

                if trigger:
                    # Trigger yalnizca dogrulanmis kota/limit hatasinda olusur.
                    # Hata aninda son kullanici mesajini yakala: revert sonrasi kaybolmasin.
                    capture_pending_retry(trigger[0], trigger[2])
                    failover(sid=trigger[0], reason=trigger[1], trigger_created=trigger[2],
                             ref_hint=trigger[3], quota=True)
                    # Failover sonrasi yedek modeli hemen hazirla (cooldown beklemeden).
                    global last_prewarm_at
                    last_prewarm_at = 0
                    maybe_prewarm()
                else:
                    # Limit gelince hizli gecis icin siradaki 1 modeli hazir tut.
                    maybe_prewarm()
        except Exception as e:
            with state_lock:
                state["watch_error"] = str(e)[:120]
        time.sleep(MEDIA_POLL_SECONDS)


# --------------------------------------------------------------------------
# Historical quota errors from local DB (read-only)
# --------------------------------------------------------------------------

def _update_assets(data):
    out = {}
    for a in data.get("assets") or []:
        name = str(a.get("name") or "")
        url = a.get("browser_download_url")
        if name and url:
            out[name] = url
    return out


def _pick_asset(assets, ext):
    for name, url in assets.items():
        if name.lower().endswith(ext):
            return name, url
    return "", ""


def check_update():
    """GitHub'daki son surumu kontrol et ve durumu state'e yaz."""
    cur = pretty_version(APP_VERSION)
    is_exe = bool(getattr(sys, "frozen", False))
    res = {"ok": False, "current": cur, "latest": "",
           "url": f"https://github.com/{GITHUB_REPO}/releases/latest",
           "has_update": False, "exe_url": "", "apk_url": "", "is_exe": is_exe,
           "error": ""}
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
        req = urllib.request.Request(url, headers={"User-Agent": "opencode-dashboard",
                                                   "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        tag = str(data.get("tag_name") or "").strip()
        latest = pretty_version(tag)
        html_url = str(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest")
        assets = _update_assets(data)
        _, exe_url = _pick_asset(assets, ".exe")
        _, apk_url = _pick_asset(assets, ".apk")

        def norm(v):
            parts = []
            for p in re.split(r"[.\-+]", str(v)):
                m = re.match(r"\d+", p)
                parts.append(int(m.group()) if m else 0)
            while len(parts) > 1 and parts[-1] == 0:
                parts.pop()
            return tuple(parts[:4] or [0])

        has = norm(latest) > norm(cur) if latest else False
        res.update({"ok": True, "latest": latest or tag, "url": html_url,
                    "has_update": has, "exe_url": exe_url, "apk_url": apk_url})
    except Exception as e:
        res["error"] = str(e)[:200]
    with state_lock:
        u = state.setdefault("update", {})
        u["checking"] = False
        u["current"] = cur
        u["latest"] = res.get("latest", "")
        u["has_update"] = res.get("has_update", False)
        u["release_url"] = res.get("url", "")
        u["exe_url"] = res.get("exe_url", "")
        u["apk_url"] = res.get("apk_url", "")
        u["is_exe"] = res.get("is_exe", False)
        u["error"] = res.get("error", "")
        u["checked_at"] = time.time()
        u["status"] = ("update_available" if res.get("has_update")
                       else ("update_latest" if res.get("ok") else "update_error"))
        save_state()
    return res


def _download_and_replace(url, latest=""):
    """Yeni EXE'yi indir, degistirip yeniden baslatan bir batch yaz ve cik.

    Batch yeni surumu baslattiktan sonra panelin ayaga kalkmasini bekler;
    kalkmazsa bir kez daha dener, yine olmazsa eski EXE'ye geri doner. Boylece
    bozuk/engellenen bir acilis uygulamayi calismaz halde birakmaz.
    """
    target = sys.executable
    tmp_dir = os.path.join(os.environ.get("TEMP", APP_DIR), "OpenCodeDashboardUpdate")
    os.makedirs(tmp_dir, exist_ok=True)
    new_exe = os.path.join(tmp_dir, "OpenCode Dashboard.new.exe")
    req = urllib.request.Request(url, headers={"User-Agent": "opencode-dashboard"})
    with urllib.request.urlopen(req, timeout=120) as r, open(new_exe, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(262144)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if total:
                with state_lock:
                    state["update"]["progress"] = min(99, int(got * 100 / total))
    if total and got < total:
        raise RuntimeError("download_incomplete")
    if got < MIN_UPDATE_BYTES:
        raise RuntimeError("download_too_small")
    with open(new_exe, "rb") as f:
        if f.read(2) != b"MZ":
            raise RuntimeError("download_bad_file")
    with state_lock:
        state["update"]["status"] = "installing"
        state["update"]["progress"] = 100
        save_state()
    try:
        # Yeni surum basariyla acilirsa "guncellendi" bildirimi gosterilir.
        with open(UPDATE_PENDING_FILE, "w", encoding="utf-8") as f:
            json.dump({"to": pretty_version(latest)}, f)
    except Exception:
        pass
    bat = os.path.join(tmp_dir, "update.bat")
    name = os.path.basename(target)
    health = ("powershell -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass "
              "-Command \"try{(Invoke-WebRequest 'http://127.0.0.1:%d/api/status' "
              "-UseBasicParsing -TimeoutSec 4)|Out-Null;exit 0}catch{exit 1}\" <nul" % PORT)
    # Konsolu olmayan (gizli) surecte 'timeout' takiliyor; bekleme icin ping kullan.
    lines = [
        "@echo off",
        "chcp 65001 >nul 2>&1",
        # PyInstaller'in devralinan paket degiskenleri yeni EXE'nin kendi
        # arsivini acmasini engelliyor; batch icinde de temizle.
        'set "_PYI_APPLICATION_HOME_DIR="',
        'set "_PYI_ARCHIVE_FILE="',
        'set "_PYI_PARENT_PROCESS_LEVEL="',
        "ping -n 3 127.0.0.1 >nul 2>&1",
        f'taskkill /f /im "{name}" >nul 2>&1',
        # Eski surec tamamen kapanana kadar bekle (dosya kilidi icin).
        "set /a TRY=0",
        ":waitold",
        "ping -n 2 127.0.0.1 >nul 2>&1",
        f'tasklist /fi "imagename eq {name}" 2>nul | find /i "{name}" >nul',
        "if errorlevel 1 goto copied",
        "set /a TRY+=1",
        "if %TRY% GEQ 10 goto copied",
        "goto waitold",
        ":copied",
        f'copy /y "{target}" "{target}.bak" >nul 2>&1',
        f'copy /y "{new_exe}" "{target}" >nul 2>&1',
        f'for %%A in ("{new_exe}") do set "SRCSZ=%%~zA"',
        f'for %%A in ("{target}") do set "DSTSZ=%%~zA"',
        'if not "%SRCSZ%"=="%DSTSZ%" goto rollback',
        f'start "" "{target}"',
        "ping -n 16 127.0.0.1 >nul 2>&1",
        health,
        "if errorlevel 1 goto retry",
        "goto done",
        ":retry",
        f'taskkill /f /im "{name}" >nul 2>&1',
        "ping -n 3 127.0.0.1 >nul 2>&1",
        f'start "" "{target}"',
        "ping -n 16 127.0.0.1 >nul 2>&1",
        health,
        "if errorlevel 1 goto rollback",
        "goto done",
        ":rollback",
        f'taskkill /f /im "{name}" >nul 2>&1',
        "ping -n 3 127.0.0.1 >nul 2>&1",
        f'copy /y "{target}.bak" "{target}" >nul 2>&1',
        f'start "" "{target}"',
        f'del "{target}.bak" >nul 2>&1',
        ":done",
        f'del "{target}.bak" >nul 2>&1',
        'del "%~f0"',
    ]
    with open(bat, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")
    flags = (getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | NO_WINDOW)
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0  # SW_HIDE
    # PyInstaller, paketlenmis uygulamanin ortamina _PYI_* degiskenleri koyar.
    # Bunlar cmd'ye ve yeni EXE'ye miras kalirsa bootloader arsivi acmadan
    # eski _MEI klasorundeki python DLL'ini arar ("Failed to load Python DLL").
    # Guncelleme zincirine bu degiskenleri gecirmeden calistir.
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith("_PYI_")}
    subprocess.Popen(["cmd", "/c", bat], env=env, creationflags=flags,
                     startupinfo=si, close_fds=True)
    with state_lock:
        state["update"]["downloading"] = False
        state["update"]["just_updated"] = ""
        save_state()
    threading.Timer(0.6, lambda: os._exit(0)).start()


def start_update():
    """Kullanicinin tek tikla guncellemesi: dogrula, indirmeyi arka planda baslat."""
    with state_lock:
        u = state.setdefault("update", {})
        if u.get("downloading"):
            return {"ok": False, "error": "already_running"}
        exe_url = u.get("exe_url", "")
        if not exe_url:
            return {"ok": False, "error": "no_asset"}
        if not getattr(sys, "frozen", False):
            return {"ok": False, "error": "not_exe"}
        u["downloading"] = True
        u["progress"] = 0
        u["status"] = "downloading"
        u["error"] = ""
        u["just_updated"] = ""
        latest = u.get("latest", "")
        save_state()

    def _worker():
        try:
            _download_and_replace(exe_url, latest)
        except Exception as e:
            with state_lock:
                state["update"]["downloading"] = False
                state["update"]["status"] = "update_error"
                state["update"]["error"] = str(e)[:200]
                save_state()

    threading.Thread(target=_worker, daemon=True).start()
    return {"ok": True, "status": "downloading"}


AUTO_UPDATE_FIRST_DELAY = 20
AUTO_UPDATE_INTERVAL = 3600  # her saat basi kontrol


def _auto_update_enabled():
    with state_lock:
        return bool(state.get("update", {}).get("auto", True))


def auto_update_loop():
    """EXE surumunde yeni surumu arka planda indirip sessizce kurar.

    Kullanici guncelleme ile ugrasmaz: indirme kurulum durumu panelde/tepside
    kisa bildirim olarak gorunur ve uygulama yeni surumle yeniden baslar.
    Failover calisirken uygulama kapatilmaz; is bittikten sonra denenir.
    """
    time.sleep(AUTO_UPDATE_FIRST_DELAY)
    while True:
        try:
            if not (getattr(sys, "frozen", False) and os.name == "nt"):
                return
            if not _auto_update_enabled():
                time.sleep(600)
                continue
            with state_lock:
                busy = bool(state.get("running") or
                            state.get("update", {}).get("downloading"))
            if busy:
                time.sleep(120)
                continue
            res = check_update()
            if res.get("has_update") and res.get("exe_url"):
                out = start_update()
                if out.get("ok"):
                    return
        except Exception:
            pass
        time.sleep(AUTO_UPDATE_INTERVAL)


def db_quota_errors():
    errors = []
    if not os.path.exists(DB):
        return errors
    try:
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        seen = set()
        for (data,) in con.execute("SELECT data FROM session_message"):
            s = str(data)
            low = s.lower()
            if not any(k in low for k in ["quota", "rate limit", "insufficient", "402", "429", "free usage limit", "usage limit reached", "limit reached"]):
                continue
            msg, status = "", ""
            try:
                err = (json.loads(data).get("error") or {})
                msg, status = str(err.get("message", "")), str(err.get("status", ""))
            except Exception:
                m = re.search(r'"message":"([^"]{5,200})"', s)
                msg = m.group(1) if m else ""
            key = (msg[:80], status)
            if not msg or key in seen:
                continue
            seen.add(key)
            errors.append({"message": msg[:130], "status": status, "reset": extract_reset(None, s)})
        con.close()
    except Exception:
        pass
    return errors


# --------------------------------------------------------------------------
# Web UI (delegated to dashboard_ui.py)
# --------------------------------------------------------------------------

def render(lang="tr"):
    return _render_ui(sys.modules[__name__], lang=lang)


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def setup(self):
        # OpenTunnel istemcisi tunelden gelen baglantinin ilk satirina
        # `OCDTUNNEL 1 <token>` ekler; bu sayede tunel trafigini ayirt edip
        # token dogrulamasi yapabiliriz. Yerel/LAN baglantilari etkilenmez.
        self._via_tunnel = False
        self._bridge_ok = False
        raw = self.request
        try:
            raw.settimeout(0.25)
            try:
                peek = raw.recv(len(_TUNNEL_HEADER_PREFIX), socket.MSG_PEEK)
            except (socket.timeout, OSError):
                peek = b""
            if peek == _TUNNEL_HEADER_PREFIX:
                line = b""
                while len(line) < 512 and not line.endswith(b"\n"):
                    ch = raw.recv(1)
                    if not ch:
                        break
                    line += ch
                got = line[len(_TUNNEL_HEADER_PREFIX):].decode("ascii", "replace").strip()
                expected = tunnel_token()
                self._via_tunnel = True
                self._bridge_ok = bool(expected) and hmac.compare_digest(got, expected)
        except Exception:
            pass
        finally:
            try:
                raw.settimeout(None)
            except Exception:
                pass
        super().setup()

    def _tunnel_deny(self):
        body = (
            "<!doctype html><meta charset='utf-8'><title>Erisim reddedildi</title>"
            "<body style='font-family:sans-serif;padding:28px;color:#333'>"
            "<h2 style='font-size:20px'>Erisim icin gecerli baglanti adresi gerekli</h2>"
            "<p style='color:#666'>Panelin telefon modalindeki QR kodu okutun veya baglanti adresini kopyalayin.</p>"
            "</body>"
        ).encode("utf-8")
        self.send_response(403)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _tunnel_allowed(self):
        if not getattr(self, "_via_tunnel", False):
            return True
        if not getattr(self, "_bridge_ok", False):
            self._tunnel_deny()
            return False
        token = tunnel_token()
        if not token:
            self._tunnel_deny()
            return False
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        supplied = str((qs.get("k") or [""])[0])
        if supplied and hmac.compare_digest(supplied, token):
            if parsed.path.startswith("/api/"):
                return True
            clean_qs = urllib.parse.urlencode(
                [(k, v) for k, vals in qs.items() if k != "k" for v in vals], doseq=True
            )
            loc = parsed.path + (("?" + clean_qs) if clean_qs else "")
            self.send_response(302)
            self.send_header(
                "Set-Cookie",
                "ocd_tunnel=%s; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax" % token,
            )
            self.send_header("Location", loc)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return False
        cookie = self.headers.get("Cookie", "") or ""
        for part in cookie.split(";"):
            name, sep, value = part.strip().partition("=")
            if name == "ocd_tunnel" and sep and hmac.compare_digest(value.strip(), token):
                return True
        self._tunnel_deny()
        return False

    def _json(self, obj, status=200):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        global finish_signal
        if not self._tunnel_allowed():
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            body = {}
        if self.path == "/api/show":
            cb = SHOW_CALLBACK
            if cb:
                threading.Thread(target=cb, daemon=True).start()
            return self._json({"ok": bool(cb)})
        if self.path == "/api/ping":
            return self._json(register_ping(body.get("id", ""), self.client_address[0]))
        if self.path == "/api/modelorder":
            new_order = body.get("order", [])
            if isinstance(new_order, list):
                ids = []
                for k in new_order:
                    mid = str(k).split("::", 1)[-1] if "::" in str(k) else str(k)
                    if mid and mid not in ids:
                        ids.append(mid)
                with state_lock:
                    state["model_order"] = ids
                    save_state()
            return self._json({"ok": True, "order": state.get("model_order", [])})
        if self.path == "/api/model-pin":
            mid = str(body.get("id") or "").split("::", 1)[-1]
            pinned = bool(body.get("pinned", True))
            if mid:
                with state_lock:
                    cur = [str(x) for x in (state.get("pinned_models") or []) if str(x)]
                    if pinned and mid not in cur:
                        cur.append(mid)
                    if not pinned:
                        cur = [x for x in cur if x != mid]
                    state["pinned_models"] = cur
                    save_state()
                return self._json({"ok": True, "id": mid, "pinned": pinned, "pinned_models": state.get("pinned_models", [])})
            return self._json({"ok": False, "error": "id gerekli"}, 400)
        if self.path == "/api/model-autosort":
            url = str(body.get("source_url") or state.get("score_source_url") or "").strip()
            apply_scores = bool(url)
            result = {"ok": True}
            if apply_scores:
                try:
                    fetched = fetch_score_source(url)
                    if fetched.get("ok"):
                        with state_lock:
                            state["score_source_url"] = url
                            state["score_overrides"] = fetched.get("scores") or {}
                            save_state()
                        result["source_count"] = fetched.get("count", 0)
                    else:
                        result = {"ok": False, "error": fetched.get("error", "fetch_failed")}
                        return self._json(result)
                except Exception as e:
                    return self._json({"ok": False, "error": str(e)[:200]})
            try:
                models = get_models()
            except Exception:
                models = []
            ids = auto_sort_models(models)
            with state_lock:
                state["model_order"] = ids
                state["last_auto_sort_day"] = today_key()
                if "source_url" in body:
                    state["score_source_url"] = str(body.get("source_url") or "").strip()
                    if not state["score_source_url"]:
                        state["score_overrides"] = {}
                if "auto_daily" in body:
                    state["auto_sort_daily"] = bool(body.get("auto_daily"))
                save_state()
            return self._json({"ok": True, "order": ids, "count": len(ids), "source_count": result.get("source_count")})
        if self.path == "/api/model-score-source":
            with state_lock:
                if "source_url" in body:
                    state["score_source_url"] = str(body.get("source_url") or "").strip()
                if "auto_daily" in body:
                    state["auto_sort_daily"] = bool(body.get("auto_daily"))
                if "clear_overrides" in body and body.get("clear_overrides"):
                    state["score_overrides"] = {}
                save_state()
                return self._json({"ok": True, "source_url": state.get("score_source_url", ""),
                                   "auto_daily": bool(state.get("auto_sort_daily")),
                                   "override_count": len(state.get("score_overrides") or {})})
        if self.path == "/api/watch":
            with state_lock:
                state["watch_enabled"] = bool(body.get("enabled", not state["watch_enabled"]))
                enabled = state["watch_enabled"]
                if enabled:
                    # Izleme yeniden acildi: durdurma bayragini temizle.
                    stop_flag.clear()
                    # Durum zaten ustteki "Izleme" rozetinde yaziyor; notu tekrarlama.
                    state["note"] = ""
                save_state()
            return self._json({"ok": True, "enabled": enabled})
        if self.path in ("/api/next", "/api/autotest"):
            threading.Thread(target=failover,
                             kwargs={"sid": None, "reason": "Manuel: sıradaki model", "force": True},
                             daemon=True).start()
            return self._json({"ok": True})
        if self.path == "/api/testone":
            threading.Thread(target=run_one, args=(body.get("key", ""),), daemon=True).start()
            return self._json({"ok": True})
        if self.path == "/api/stop":
            # Kirmizi "durdur": izlemeyi kapat, calisan islemi kes.
            # Tekrar acilana kadar hicbir otomatik tarama/failover yapilmaz.
            stop_flag.set()
            with state_lock:
                state["watch_enabled"] = False
                # Durum zaten ustteki "Izleme" rozetinde yaziyor; notu tekrarlama.
                state["note"] = ""
                save_state()
            return self._json({"ok": True, "watch_enabled": False})
        if self.path == "/api/update-check":
            with state_lock:
                state.setdefault("update", {})["checking"] = True
            return self._json(check_update())
        if self.path == "/api/update-apply":
            return self._json(start_update())
        if self.path == "/api/update-settings":
            with state_lock:
                u = state.setdefault("update", {})
                if "auto" in body:
                    u["auto"] = bool(body.get("auto"))
                save_state()
                auto = u.get("auto", True)
            return self._json({"ok": True, "auto": auto})
        if self.path == "/api/update-ack":
            with state_lock:
                state.setdefault("update", {})["just_updated"] = ""
                save_state()
            return self._json({"ok": True})
        if self.path == "/api/api-probe":
            # Base URL + anahtar ile /models listesini cek (telefon/panel burada
            # dogrudan disariya cikmaz; CORS derdi olmaz).
            return self._json(probe_api(str(body.get("base_url") or ""),
                                        str(body.get("api_key") or "")))
        if self.path == "/api/api-add":
            base = str(body.get("base_url") or "").strip()
            key = str(body.get("api_key") or "").strip()
            models = [str(m) for m in (body.get("models") or []) if str(m).strip()]
            if not base or not models:
                return self._json({"ok": False, "error": "Base URL ve model gerekli"}, 400)
            pid = str(body.get("provider_id") or "").strip() or guess_provider(base)["provider_id"]
            pid = _unique_provider_id(pid)
            name = str(body.get("provider_name") or "").strip() or pid
            package = str(body.get("package") or "").strip() or None
            return self._json(start_api_job("add", pid=pid, name=name, base=base,
                                            key=key, models=models, package=package))
        if self.path == "/api/api-test":
            pid = str(body.get("provider_id") or "").strip()
            mid = str(body.get("model") or "").strip()
            if not pid or not mid:
                return self._json({"ok": False, "error": "Sağlayıcı ve model gerekli"}, 400)
            return self._json(start_api_job("test", pid=pid, mid=mid))
        if self.path == "/api/api-del":
            pid = str(body.get("provider_id") or "").strip()
            if not pid:
                return self._json({"ok": False, "error": "Sağlayıcı gerekli"}, 400)
            return self._json(start_api_job("del", pid=pid))
        self.send_error(404)

    def do_GET(self):
        global finish_signal
        if not self._tunnel_allowed():
            return
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        lang = (qs.get("lang", ["tr"])[0] or "tr").lower()
        if lang not in LANGS:
            lang = "tr"
        if route == "/icon.png":
            data = base64.b64decode(APP_ICON_PNG_B64)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if route == "/manifest.webmanifest":
            data = json.dumps({
                "name": "OpenCode Model Dashboard",
                "short_name": "OpenCode",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#faf9f7",
                "theme_color": "#ea580c",
                "icons": [{"src": "/icon.png", "sizes": "256x256", "type": "image/png"}],
            }, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if route == "/qr.png":
            target = lan_url()
            if qs.get("u", [""])[0] == "ts" and tailscale_url():
                target = tailscale_url()
            elif qs.get("u", [""])[0] == "tunnel":
                target = tunnel_auth_url()
                if not target:
                    return self.send_error(404)
            data = qr_png(target)
            if not data:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if route == "/api/version":
            # Yeni EXE acilirken hangi surumun calistigini sorgular (devralma icin).
            return self._json({
                "ok": True,
                "app": "opencode-dashboard",
                "version": APP_VERSION,
                "exe": bool(getattr(sys, "frozen", False)),
            })
        if route == "/api/tunnel":
            with _tunnel_lock:
                return self._json({
                    "ok": True,
                    "connected": bool(_tunnel_state.get("connected")),
                    "url": _tunnel_state.get("url", "") if _tunnel_state.get("connected") else "",
                    "auth_url": _tunnel_state.get("auth_url", "") if _tunnel_state.get("connected") else "",
                    "error": _tunnel_state.get("error", ""),
                })
        if route == "/api/modelorder":
            with state_lock:
                return self._json({"ok": True, "order": list(state.get("model_order", [])),
                                   "pinned": list(state.get("pinned_models", [])),
                                   "score_source_url": state.get("score_source_url", ""),
                                   "auto_sort_daily": bool(state.get("auto_sort_daily")),
                                   "override_count": len(state.get("score_overrides") or {})})
        if route == "/api/api-list":
            return self._json({"ok": True, "providers": read_custom_providers()})
        if route == "/api/api-job":
            return self._json({"ok": True, "job": api_job_status()})
        if route == "/api/status":
            with state_lock:
                d = {
                    "running": state["running"],
                    "done": state["done"],
                    "total": state["total"],
                    "current": state["current"],
                    "note": localize_note(state["note"], lang),
                    "finished": state["finished"],
                    "just_finished": finish_signal,
                    "watch_enabled": state["watch_enabled"],
                    "watch_model": state["watch_model"],
                    "watch_last_check": state["watch_last_check"],
                    "update": dict(state.get("update", {})),
                }
            finish_signal = False
            return self._json(d)
        if route == "/api/update-check":
            return self._json(check_update())
        if route in ("/", "/index.html"):
            try:
                data = render(lang)
            except Exception as e:
                data = f"<h3 style='color:#b91c1c'>Hata: {e}</h3>".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        self.send_error(404)


class Server(socketserver.ThreadingTCPServer):
    # Windows'ta SO_REUSEADDR ayni portu iki surece acar; eski kod hizmet vermeye devam eder.
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def recent_tab_open():
    """Son TAB_TTL saniye icinde bir dashboard sekmesi kalp atisi gonderdiyse True."""
    try:
        return (time.time() - float(state.get("tab_ping", 0) or 0)) < TAB_TTL
    except Exception:
        return False


def port_busy():
    s = socket.socket()
    try:
        s.bind((HOST, PORT))
        return False
    except OSError:
        return True
    finally:
        s.close()


def log_crash():
    import traceback
    try:
        path = os.path.join(DATA_DIR, "opencode_dashboard.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n--- %s ---\n" % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            traceback.print_exc(file=f)
    except Exception:
        pass


def main(open_browser=None, block=True):
    try:
        migrate_legacy_files()
        load_state()
        consume_update_marker()
        daily_reset()
        if open_browser is None:
            open_browser = not getattr(sys, "frozen", False)
        if port_busy():
            print(f"Dashboard zaten calisiyor: http://localhost:{PORT}")
            if open_browser:
                webbrowser.open(f"http://localhost:{PORT}")
            return None
        print(f"Dashboard http://localhost:{PORT} adresinde calisiyor...")
        if HOST == "0.0.0.0":
            print(f"LAN erisimi acik (0.0.0.0:{PORT}). Sadece guvenli agda kullanin.")
        # Yakinda acilmis bir dashboard sekmesi varsa yenisini acma (sekme spamini onler).
        if open_browser and recent_tab_open():
            print("Acik dashboard sekmesi bulundu, yeni sekme acilmadi.")
        elif open_browser:
            threading.Timer(1.0, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
        threading.Thread(target=cleanup_temp_sessions, daemon=True).start()
        threading.Thread(target=watcher_loop, daemon=True).start()
        threading.Thread(target=auto_update_loop, daemon=True).start()
        httpd = Server((HOST, PORT), Handler)
        start_tunnel_bridge()
        if block:
            with httpd:
                try:
                    httpd.serve_forever()
                except KeyboardInterrupt:
                    pass
            return httpd
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        return httpd
    except Exception:
        log_crash()
        raise


if __name__ == "__main__":
    main()
