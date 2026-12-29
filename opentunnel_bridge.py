"""OpenTunnel (opentunnel.xyz) istemcisi.

OpenCode'un resmi mobil uygulamasi da bu tuneli kullanir. OpenTunnel ayni tunel
kimligini birden fazla istemcinin paylasmasina ve her istemcinin kendi rotasini
almasina izin verir. Bu modul sunucudaki mevcut OpenTunnel kimligini (varsa)
yeniden kullanir; yoksa kendi profilini olusturur ve dashboard portunu
`https://<rota>.<tunel>.opentunnel.xyz` adresine baglar.

Trafik uctan uca sifrelidir: TLS bu istemcide sonlanir, relay sadece sifreli
paketleri tasir. Erisim icin rastgele rota adi + otomatik uretilen token
kullanilir; token hem URL'de (`?k=`) hem de tunel istemcisinin dashboard'a
ekledigi ilk satirda dogrulanir.
"""
import base64
import hashlib
import hmac
import json
import os
import queue
import secrets
import select
import socket
import ssl
import struct
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = os.environ.get("OPENTUNNEL_API", "https://opentunnel.xyz").rstrip("/")
PROFILE_DEFAULT = "default"
PROFILE_OWN = "opencode-dashboard"
USER_AGENT = "opentunnel-python/1.0"
WS_SUBPROTOCOL = "opentunnel"
TUNNEL_HEADER_PREFIX = b"OCDTUNNEL 1 "
MAX_CONNS = 128
MAX_PAYLOAD = 32768
HEARTBEAT_DEFAULT = 15000
IDLE_DEFAULT = 45000


def _data_root():
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = os.path.abspath(xdg) if xdg else os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "opentunnel")


def _profile_dir(profile):
    return os.path.join(_data_root(), profile)


def _read_text(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def _write_text(path, text, private=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    if private:
        try:
            os.chmod(tmp, 0o600)
        except Exception:
            pass
    try:
        os.replace(tmp, path)
    except Exception:
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        try:
            os.remove(tmp)
        except Exception:
            pass


def load_profile(profile):
    """Profil klasorundeki hazir OpenTunnel kimligini dondurur (yoksa None)."""
    root = _profile_dir(profile)
    try:
        with open(os.path.join(root, "tunnel.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)
        token = _read_text(os.path.join(root, "token"))
        key = _read_text(os.path.join(root, "private-key.pem"))
        cert = _read_text(os.path.join(root, "certificate.pem"))
        chain = _read_text(os.path.join(root, "chain.pem"))
    except Exception:
        return None
    if not (meta.get("id") and meta.get("hostname") and token and key and cert and chain is not None):
        return None
    return {
        "profile": profile,
        "dir": root,
        "id": str(meta["id"]),
        "hostname": str(meta["hostname"]),
        "token": token.strip(),
        "key_path": os.path.join(root, "private-key.pem"),
        "certificate": cert,
        "chain": chain,
        "certificateExpiry": meta.get("certificateExpiry", ""),
    }


def _parse_expiry(value):
    if not value:
        return 0.0
    try:
        import datetime
        text = str(value).replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0


def _retry_after_seconds(headers, attempt):
    try:
        ra = headers.get("Retry-After") if headers is not None else None
        if ra:
            return min(max(float(ra), 0.0), 8.0)
    except Exception:
        pass
    base = min(0.25 * (2 ** attempt), 8.0)
    return base / 2.0 + (base / 2.0) * (secrets.randbelow(1000) / 1000.0)


def api_request(method, path, body=None, token=None, retries=4, repeat=True):
    url = API_BASE + path
    data = None
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    last_error = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                if not raw:
                    return {}
                return json.loads(raw.decode("utf-8"))
        except urllib.error.HTTPError as e:
            raw = b""
            try:
                raw = e.read()
            except Exception:
                pass
            msg = ""
            try:
                j = json.loads(raw.decode("utf-8"))
                msg = j.get("message") or j.get("_tag") or ""
            except Exception:
                msg = raw[:200].decode("utf-8", "replace")
            status = e.code
            transient = status == 429 or 500 <= status <= 599
            if not repeat and status not in (429, 503, 521, 522, 523, 525):
                transient = False
            last_error = RuntimeError(f"OpenTunnel API {status}: {msg or e.reason}")
            if not transient or attempt >= retries:
                break
            time.sleep(_retry_after_seconds(e.headers, attempt))
        except Exception as e:
            last_error = e
            if not repeat or attempt >= retries:
                break
            time.sleep(_retry_after_seconds(None, attempt))
    raise RuntimeError(str(last_error) if last_error else "OpenTunnel API error")


def _generate_csr(hostname):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    csr = (
        x509.CertificateSigningRequestBuilder()
        .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname)]))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(hostname), x509.DNSName("*." + hostname)]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode("ascii")
    csr_pem = csr.public_bytes(serialization.Encoding.PEM).decode("ascii")
    return key_pem, csr_pem


def ensure_profile(profile, log=None):
    """Profil hazirsa yukler; degilse yeni tunel + sertifika olusturur."""
    ident = load_profile(profile)
    if ident:
        return ident
    root = _profile_dir(profile)
    os.makedirs(root, exist_ok=True)

    pending = _read_text(os.path.join(root, "pending.json"))
    token = _read_text(os.path.join(root, "token"))
    key_pem = _read_text(os.path.join(root, "private-key.pem"))
    if pending and token and key_pem:
        try:
            p = json.loads(pending)
            tunnel_id = str(p["id"])
            hostname = str(p["hostname"])
            csr_pem = str(p["csr"])
            if log:
                log("opentunnel: yarim kalan kurulum devam ediyor")
        except Exception:
            pending = None
    if not pending or not token or not key_pem:
        if log:
            log("opentunnel: yeni tunel olusturuluyor")
        res = api_request("POST", "/api/tunnel", body={}, retries=4, repeat=False)
        tunnel = res.get("tunnel") or {}
        tunnel_id = str(tunnel.get("id") or "")
        hostname = str(tunnel.get("hostname") or "")
        token = str(res.get("token") or "")
        if not tunnel_id or not hostname or not token:
            raise RuntimeError("OpenTunnel: tunnel bilgisi alinamadi")
        key_pem, csr_pem = _generate_csr(hostname)
        _write_text(os.path.join(root, "token"), token + "\n", private=True)
        _write_text(os.path.join(root, "private-key.pem"), key_pem, private=True)
        _write_text(
            os.path.join(root, "pending.json"),
            json.dumps({"id": tunnel_id, "hostname": hostname, "csr": csr_pem}, indent=2),
            private=True,
        )
    token = token.strip()
    if log:
        log("opentunnel: sertifika isteniyor")
    state = api_request(
        "POST",
        f"/api/tunnel/{urllib.parse.quote(tunnel_id)}/certificate",
        body={"csr": csr_pem},
        token=token,
    )
    deadline = time.time() + 300
    while time.time() < deadline:
        st = state.get("state") or {}
        typ = st.get("type")
        if typ == "ready" and st.get("certificate"):
            cert = st.get("certificate")
            chain = st.get("chain") or ""
            expiry = st.get("expiry") or ""
            _write_text(os.path.join(root, "certificate.pem"), cert, private=True)
            _write_text(os.path.join(root, "chain.pem"), chain, private=True)
            _write_text(
                os.path.join(root, "tunnel.json"),
                json.dumps(
                    {"id": tunnel_id, "hostname": hostname, "certificateExpiry": expiry},
                    indent=2,
                ),
                private=True,
            )
            try:
                os.remove(os.path.join(root, "pending.json"))
            except Exception:
                pass
            if log:
                log("opentunnel: sertifika hazir (" + hostname + ")")
            return load_profile(profile)
        if typ == "failed":
            raise RuntimeError("OpenTunnel sertifika hatasi: " + str(st.get("reason") or ""))
        time.sleep(2)
        state = api_request(
            "GET",
            f"/api/tunnel/{urllib.parse.quote(tunnel_id)}/certificate",
            token=token,
        )
    raise RuntimeError("OpenTunnel sertifika zaman asimi")


def refresh_certificate(ident):
    """Sunucudaki guncel sertifikayi getirir; hata olursa yerel kimligi korur."""
    try:
        j = api_request(
            "GET",
            f"/api/tunnel/{urllib.parse.quote(ident['id'])}/certificate",
            token=ident["token"],
            retries=2,
        )
    except Exception:
        return ident
    st = j.get("state") or {}
    if st.get("type") == "ready" and st.get("certificate"):
        updated = dict(ident)
        updated["certificate"] = st["certificate"]
        updated["chain"] = st.get("chain") or ident.get("chain") or ""
        if st.get("expiry"):
            updated["certificateExpiry"] = st["expiry"]
        return updated
    return ident


class _WebSocket:
    def __init__(self, sock, leftover=b""):
        self.sock = sock
        self.leftover = bytearray(leftover)
        self.send_lock = threading.Lock()
        self.closed = False

    def _recv_exact(self, n):
        buf = bytearray()
        if self.leftover:
            take = min(n, len(self.leftover))
            buf.extend(self.leftover[:take])
            del self.leftover[:take]
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("websocket closed")
            buf.extend(chunk)
        return bytes(buf)

    def send_frame(self, opcode, payload=b""):
        if self.closed:
            raise ConnectionError("websocket closed")
        n = len(payload)
        header = bytearray([0x80 | opcode])
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", n))
        mask = secrets.token_bytes(4)
        header.extend(mask)
        if n:
            pad = (mask * (n // 4 + 1))[:n]
            masked = (int.from_bytes(payload, "big") ^ int.from_bytes(pad, "big")).to_bytes(n, "big")
        else:
            masked = b""
        with self.send_lock:
            self.sock.sendall(bytes(header) + masked)

    def send_text(self, text):
        self.send_frame(0x1, text.encode("utf-8"))

    def send_binary(self, data):
        self.send_frame(0x2, data)

    def recv_message(self):
        frags = []
        frag_opcode = None
        while True:
            hdr = self._recv_exact(2)
            fin = bool(hdr[0] & 0x80)
            opcode = hdr[0] & 0x0F
            masked = bool(hdr[1] & 0x80)
            length = hdr[1] & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            if length > 64 * 1024 * 1024:
                raise ConnectionError("websocket frame too large")
            mask = self._recv_exact(4) if masked else None
            payload = self._recv_exact(length) if length else b""
            if mask:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if opcode == 0x8:
                try:
                    self.send_frame(0x8, b"")
                except Exception:
                    pass
                raise ConnectionError("websocket close")
            if opcode == 0x9:
                try:
                    self.send_frame(0xA, payload)
                except Exception:
                    pass
                continue
            if opcode == 0xA:
                continue
            if opcode in (0x1, 0x2):
                if fin:
                    return opcode, payload
                frag_opcode = opcode
                frags = [payload]
            elif opcode == 0x0:
                if frag_opcode is None:
                    continue
                frags.append(payload)
                if fin:
                    return frag_opcode, b"".join(frags)
            else:
                continue

    def close(self):
        self.closed = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


def _ws_connect(tunnel_id, timeout=15):
    parsed = urllib.parse.urlparse(API_BASE)
    host = parsed.hostname
    if not host:
        raise RuntimeError("OpenTunnel API adresi gecersiz")
    secure = parsed.scheme == "https"
    port = parsed.port or (443 if secure else 80)
    sock = socket.create_connection((host, port), timeout=timeout)
    if secure:
        ctx = ssl.create_default_context()
        sock = ctx.wrap_socket(sock, server_hostname=host)
    key = base64.b64encode(secrets.token_bytes(16)).decode("ascii")
    path = (parsed.path or "").rstrip("/") + "/api/tunnel/" + urllib.parse.quote(tunnel_id) + "/connect"
    host_hdr = host if (port == (443 if secure else 80)) else f"{host}:{port}"
    req = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host_hdr}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n"
        f"Sec-WebSocket-Protocol: {WS_SUBPROTOCOL}\r\n"
        f"User-Agent: {USER_AGENT}\r\n\r\n"
    )
    sock.sendall(req.encode("ascii"))
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(4096)
        if not chunk:
            raise ConnectionError("websocket handshake closed")
        data += chunk
        if len(data) > 65536:
            raise ConnectionError("websocket handshake too large")
    head, leftover = data.split(b"\r\n\r\n", 1)
    status = head.split(b"\r\n", 1)[0]
    if b" 101 " not in status:
        raise ConnectionError("websocket handshake failed: " + status.decode("latin1", "replace"))
    accept = base64.b64encode(
        hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
    ).decode("ascii")
    headers = head.decode("latin1", "replace").lower()
    if accept.lower() not in headers:
        raise ConnectionError("websocket accept gecersiz")
    ws = _WebSocket(sock, leftover)
    return ws


class _Channel:
    def __init__(self, bridge, conn, sni):
        self.bridge = bridge
        self.conn = conn
        self.sni = sni
        self.q = queue.Queue()
        self.stop_evt = threading.Event()
        self.upstream = None
        self.tls = None
        self.finished = False
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def feed(self, payload):
        if not self.stop_evt.is_set():
            self.q.put(bytes(payload))

    def end_inbound(self):
        if not self.stop_evt.is_set():
            self.q.put(None)

    def abort(self, notify_code=None):
        if self.stop_evt.is_set():
            return
        self.stop_evt.set()
        self.q.put(None)
        if notify_code:
            try:
                self.bridge.send_control({"type": "reset", "conn": self.conn, "code": notify_code})
            except Exception:
                pass
        up = self.upstream
        if up is not None:
            try:
                up.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass
            try:
                up.close()
            except Exception:
                pass

    def _flush_out(self, out_bio):
        while True:
            data = out_bio.read(MAX_PAYLOAD)
            if not data:
                break
            self.bridge.send_data(self.conn, data)

    def _run(self):
        in_bio = None
        out_bio = None
        try:
            ctx = self.bridge.ssl_context()
            in_bio = ssl.MemoryBIO()
            out_bio = ssl.MemoryBIO()
            tls = ctx.wrap_bio(in_bio, out_bio, server_side=True)
            self.tls = tls
            # TLS el sikismasi: gelen sifreli parcalari BIO'ya ver, gidenleri torba ile gonder.
            while not self.stop_evt.is_set():
                try:
                    tls.do_handshake()
                    break
                except ssl.SSLWantReadError:
                    self._flush_out(out_bio)
                    item = self.q.get()
                    if item is None:
                        return
                    in_bio.write(item)
                except ssl.SSLWantWriteError:
                    self._flush_out(out_bio)
            self._flush_out(out_bio)
            # El sikismasi sirasinda gelen uygulama verisi BIO'da kalmis olabilir.
            try:
                early = tls.read(16384)
            except Exception:
                early = b""
            if early:
                self._early_plain = early
            else:
                self._early_plain = b""
            if self.stop_evt.is_set():
                return
            up = socket.create_connection(("127.0.0.1", self.bridge.local_port), timeout=10)
            up.settimeout(None)
            self.upstream = up
            # Yerel dashboard'a bu baglantinin tunelden geldigini ve token'i bildir.
            up.sendall(TUNNEL_HEADER_PREFIX + self.bridge.token.encode("ascii") + b"\n")
            if getattr(self, "_early_plain", b""):
                up.sendall(self._early_plain)
                self._early_plain = b""
            inbound_open = True
            while not self.stop_evt.is_set():
                got_any = False
                while True:
                    try:
                        item = self.q.get_nowait()
                    except queue.Empty:
                        break
                    got_any = True
                    if item is None:
                        inbound_open = False
                        try:
                            in_bio.write_eof()
                        except Exception:
                            pass
                        break
                    try:
                        in_bio.write(item)
                    except Exception:
                        break
                if got_any:
                    while True:
                        try:
                            plain = tls.read(16384)
                        except ssl.SSLWantReadError:
                            break
                        except ssl.SSLZeroReturnError:
                            inbound_open = False
                            break
                        except ssl.SSLError:
                            break
                        if not plain:
                            break
                        try:
                            up.sendall(plain)
                        except OSError:
                            inbound_open = False
                            break
                    self._flush_out(out_bio)
                    if not inbound_open:
                        try:
                            up.shutdown(socket.SHUT_WR)
                        except Exception:
                            pass
                r, _, _ = select.select([up], [], [], 0.0 if got_any else 0.015)
                if r:
                    try:
                        data = up.recv(16384)
                    except OSError:
                        data = b""
                    if data:
                        try:
                            tls.write(data)
                        except Exception:
                            data = b""
                        if data:
                            self._flush_out(out_bio)
                    else:
                        try:
                            tls.unwrap()
                        except Exception:
                            pass
                        try:
                            self._flush_out(out_bio)
                        except Exception:
                            pass
                        try:
                            self.bridge.send_control({"type": "end", "conn": self.conn})
                        except Exception:
                            pass
                        break
        except Exception as e:
            try:
                self.bridge.log("opentunnel kanal hatasi: " + repr(e)[:160])
            except Exception:
                pass
        finally:
            self.finished = True
            up = self.upstream
            if up is not None:
                try:
                    up.close()
                except Exception:
                    pass
            self.bridge._channel_closed(self.conn)


class OpenTunnelBridge:
    """Dashboard portunu OpenTunnel uzerinden HTTPS ile yayinlar."""

    def __init__(self, local_port, config_file, log=None, on_state=None):
        self.local_port = int(local_port)
        self.config_file = config_file
        self.log_fn = log or (lambda m: None)
        self.on_state = on_state or (lambda **kw: None)
        self.token, self.route = self._load_config()
        self.identity = None
        self.hostname = ""
        self.url = ""
        self.auth_url = ""
        self.connected = False
        self.last_error = ""
        self._ctx = None
        self._ctx_lock = threading.Lock()
        self._ws = None
        self._ws_lock = threading.Lock()
        self._channels = {}
        self._channels_lock = threading.Lock()
        self._stop = threading.Event()
        self._refresh_thread = None
        self._last_received = time.monotonic()
        self._heartbeat_thread = None
        self._cert_bundle = os.path.join(os.path.dirname(os.path.abspath(config_file)), "opentunnel_bundle.pem")
        self._thread = threading.Thread(target=self._run, name="opentunnel-bridge", daemon=True)

    def _load_config(self):
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                j = json.load(f)
            route = str(j.get("route") or "")
            token = str(j.get("token") or "")
        except Exception:
            route = ""
            token = ""
        if not route or not route.replace("-", "").replace("_", "").isalnum():
            route = secrets.token_hex(12)  # 24 karakter, 96 bit rastgele rota
        if not token or len(token) < 16:
            token = secrets.token_urlsafe(24)
        try:
            _write_text(self.config_file, json.dumps({"route": route, "token": token}, indent=2), private=True)
        except Exception:
            pass
        return token, route

    def start(self):
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._close_ws()
        self._abort_channels()
        if self.identity:
            self._ctx = None
        self._set_state(connected=False, url="", auth_url="")

    def log(self, msg):
        try:
            self.log_fn(msg)
        except Exception:
            pass

    def _set_state(self, **kw):
        try:
            self.on_state(**kw)
        except Exception:
            pass

    def _write_config_token(self):
        try:
            _write_text(
                self.config_file,
                json.dumps({"route": self.route, "token": self.token}, indent=2),
                private=True,
            )
        except Exception:
            pass

    def ssl_context(self):
        with self._ctx_lock:
            return self._ctx

    def _prepare_context(self, ident, write_bundle=True):
        os.makedirs(os.path.dirname(self._cert_bundle), exist_ok=True)
        bundle = (ident["certificate"].strip() + "\n" + (ident.get("chain") or "").strip() + "\n")
        if write_bundle:
            _write_text(self._cert_bundle, bundle, private=True)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        try:
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        except Exception:
            pass
        try:
            ctx.set_alpn_protocols(["http/1.1"])
        except Exception:
            pass
        ctx.load_cert_chain(certfile=self._cert_bundle, keyfile=ident["key_path"])
        with self._ctx_lock:
            self._ctx = ctx

    def _load_identity(self):
        ident = load_profile(PROFILE_DEFAULT)
        if not ident:
            ident = load_profile(PROFILE_OWN)
        if not ident:
            self.log("opentunnel: hazir kimlik yok, yeni tunel olusturuluyor")
            self._set_state(error="OpenTunnel kuruluyor...")
            ident = ensure_profile(PROFILE_OWN, self.log)
        if not ident:
            raise RuntimeError("OpenTunnel kimligi hazirlanamadi")
        # Sunucudaki sertifika yenilenmis olabilir; guncelini al.
        fresh = refresh_certificate(ident)
        if fresh["certificate"] != ident["certificate"]:
            ident = fresh
            if ident.get("profile") == PROFILE_OWN:
                try:
                    _write_text(os.path.join(ident["dir"], "certificate.pem"), ident["certificate"], private=True)
                    _write_text(os.path.join(ident["dir"], "chain.pem"), ident["chain"], private=True)
                    _write_text(
                        os.path.join(ident["dir"], "tunnel.json"),
                        json.dumps(
                            {
                                "id": ident["id"],
                                "hostname": ident["hostname"],
                                "certificateExpiry": ident.get("certificateExpiry", ""),
                            },
                            indent=2,
                        ),
                        private=True,
                    )
                except Exception:
                    pass
        self.identity = ident
        self.hostname = ident["hostname"]
        self.url = f"https://{self.route}.{self.hostname}"
        self.auth_url = f"{self.url}/?k={self.token}"
        self._prepare_context(ident)
        if self._refresh_thread is None:
            self._refresh_thread = threading.Thread(target=self._refresh_loop, name="opentunnel-cert", daemon=True)
            self._refresh_thread.start()

    def _refresh_loop(self):
        while not self._stop.wait(6 * 3600):
            ident = self.identity
            if not ident:
                continue
            try:
                expiry = _parse_expiry(ident.get("certificateExpiry", ""))
                if expiry and expiry - time.time() < 30 * 24 * 3600:
                    if self._stop.wait(300):
                        return
                fresh = refresh_certificate(ident)
                if fresh["certificate"] != ident["certificate"]:
                    self.identity = fresh
                    self._prepare_context(fresh)
                    self.log("opentunnel: sertifika yenilendi")
            except Exception:
                pass

    def _close_ws(self):
        with self._ws_lock:
            ws = self._ws
        if ws is not None:
            ws.close()

    def _send_ws_text(self, text):
        with self._ws_lock:
            ws = self._ws
        if ws is None:
            raise ConnectionError("bridge yok")
        ws.send_text(text)

    def send_control(self, message):
        try:
            self._send_ws_text(json.dumps(message, separators=(",", ":")))
        except Exception:
            pass

    def send_data(self, conn, data):
        if not data:
            return
        try:
            with self._ws_lock:
                ws = self._ws
            if ws is None:
                return
            for off in range(0, len(data), MAX_PAYLOAD):
                chunk = data[off : off + MAX_PAYLOAD]
                frame = struct.pack("!I", conn) + chunk
                ws.send_binary(frame)
        except Exception:
            self._close_ws()

    def _abort_channels(self):
        with self._channels_lock:
            items = list(self._channels.items())
            self._channels.clear()
        for _, ch in items:
            ch.abort()

    def _channel_closed(self, conn):
        with self._channels_lock:
            self._channels.pop(conn, None)

    def _on_control(self, msg):
        typ = msg.get("type")
        if typ == "attached":
            self.connected = True
            self.last_error = ""
            self._last_received = time.monotonic()
            self._set_state(connected=True, url=self.url, auth_url=self.auth_url, error="")
            self.log("opentunnel: baglandi " + self.url)
            self._start_heartbeat(
                max(float(msg.get("heartbeat_ms") or HEARTBEAT_DEFAULT) / 1000.0, 1.0),
                max(float(msg.get("idle_timeout_ms") or IDLE_DEFAULT) / 1000.0, 5.0),
            )
        elif typ == "attach_error":
            self.last_error = "attach: " + str(msg.get("code") or "")
            self.log("opentunnel: " + self.last_error)
            self._close_ws()
        elif typ == "open":
            conn = int(msg.get("conn", -1))
            sni = str(msg.get("sni") or "")
            expected = self.url.split("://", 1)[-1]
            self.log(f"opentunnel: open conn={conn} sni={sni!r} expected={expected!r}")
            if conn < 0 or sni.lower() != expected.lower():
                self.log("opentunnel: sni eslesmedi, reset")
                self.send_control({"type": "reset", "conn": conn, "code": "unknown_route"})
                return
            with self._channels_lock:
                if len(self._channels) >= MAX_CONNS:
                    self.send_control({"type": "reset", "conn": conn, "code": "too_many_connections"})
                    return
                ch = _Channel(self, conn, sni)
                self._channels[conn] = ch
        elif typ == "end":
            conn = int(msg.get("conn", -1))
            with self._channels_lock:
                ch = self._channels.get(conn)
            if ch:
                ch.end_inbound()
        elif typ == "reset":
            conn = int(msg.get("conn", -1))
            with self._channels_lock:
                ch = self._channels.get(conn)
            if ch:
                ch.abort()
        elif typ == "ping":
            self.send_control({"type": "pong", "time_sent": msg.get("time_sent")})
        elif typ == "drain":
            self.log("opentunnel: relay drain, yeniden baglanilacak")
            self._close_ws()

    def _on_data(self, payload):
        if len(payload) < 4:
            return
        conn = struct.unpack("!I", payload[:4])[0]
        with self._channels_lock:
            ch = self._channels.get(conn)
        if ch:
            ch.feed(payload[4:])

    def _start_heartbeat(self, heartbeat_s, idle_s):
        old = self._heartbeat_thread
        if old is not None and old.is_alive():
            return
        def beat():
            while not self._stop.is_set():
                time.sleep(heartbeat_s)
                with self._ws_lock:
                    ws = self._ws
                if ws is None:
                    return
                if time.monotonic() - self._last_received > idle_s:
                    self.log("opentunnel: relay zaman asimi, yeniden baglanilacak")
                    self._close_ws()
                    return
                try:
                    self._send_ws_text(json.dumps({"type": "ping", "time_sent": int(time.time() * 1000)}))
                except Exception:
                    self._close_ws()
                    return
        self._heartbeat_thread = threading.Thread(target=beat, name="opentunnel-heartbeat", daemon=True)
        self._heartbeat_thread.start()

    def _run_session(self):
        ident = self.identity
        ws = _ws_connect(ident["id"])
        with self._ws_lock:
            self._ws = ws
        ws.sock.settimeout(10)
        attach = {
            "type": "attach",
            "token": ident["token"],
            "transport": "ws",
            "routes": [self.route],
            "client": {"version": "0.1.0", "max_conns": MAX_CONNS},
        }
        ws.send_text(json.dumps(attach, separators=(",", ":")))
        attached = False
        while not self._stop.is_set():
            opcode, payload = ws.recv_message()
            self._last_received = time.monotonic()
            if opcode == 0x1:
                try:
                    msg = json.loads(payload.decode("utf-8"))
                except Exception:
                    continue
                if isinstance(msg, dict):
                    if msg.get("type") == "attached":
                        attached = True
                        ws.sock.settimeout(None)
                    elif msg.get("type") == "attach_error":
                        self.log("opentunnel: attach hatasi " + str(msg.get("code") or ""))
                        raise ConnectionError("attach_error")
                    self._on_control(msg)
            elif opcode == 0x2:
                self._on_data(payload)
        if not attached:
            raise ConnectionError("bridge attach olmadi")

    def _run(self):
        attempt = 0
        while not self._stop.is_set():
            try:
                if self.identity is None:
                    self._load_identity()
                self._run_session()
                attempt = 0
            except Exception as e:
                self.last_error = str(e)
                msg = str(e)
                # Token/secret degerlerini loga basma.
                if len(msg) > 160:
                    msg = msg[:160]
                self.log("opentunnel: " + msg)
            finally:
                self.connected = False
                self._set_state(connected=False, url="", auth_url="", error=self.last_error)
                self._close_ws()
                with self._ws_lock:
                    self._ws = None
                self._abort_channels()
            if self._stop.is_set():
                break
            delay = min(1.0 * (2 ** min(attempt, 5)), 30.0)
            attempt += 1
            self._stop.wait(delay)
