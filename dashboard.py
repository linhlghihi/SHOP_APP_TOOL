"""Local multi-store reporting server. Run: python dashboard.py"""

import argparse
import hashlib
import json
import os
from contextlib import closing
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import re
import sqlite3
from threading import Lock
import time
from http.cookies import SimpleCookie
from urllib.parse import parse_qs, quote, urlsplit
from zoneinfo import ZoneInfo

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from cryptography.fernet import Fernet

from report_data import metadata, public_error, report
from shopify_tool import read_env, ShopifyClient, ToolError

ROOT = Path(__file__).resolve().parent
DB = ROOT / ".dashboard" / "local.db"
ZONES = (
    "Asia/Ho_Chi_Minh",
    "America/Chicago",
    "America/New_York",
    "America/Los_Angeles",
    "UTC",
)
STATIC = {
    "/": ("index.html", "text/html"),
    "/app.css": ("app.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/login.js": ("login.js", "text/javascript"),
    "/setup.js": ("setup.js", "text/javascript"),
    "/auth.css": ("auth.css", "text/css"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
guard = Lock()
locks = {}
proofs = {}
auth_guard = Lock()
password_hasher = PasswordHasher()
SESSION_SECONDS = 12 * 60 * 60
LOGIN_WINDOW = 15 * 60
LOGIN_LIMIT = 5


def database():
    return sqlite3.connect(DB, timeout=15)


def init_db():
    DB.parent.mkdir(mode=0o700, exist_ok=True)
    with closing(database()) as conn, conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS stores (id TEXT PRIMARY KEY, config BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS health (id TEXT PRIMARY KEY, status TEXT, meta TEXT, updated TEXT);
        CREATE TABLE IF NOT EXISTS reports (id TEXT, period TEXT, stamp REAL, payload TEXT, PRIMARY KEY(id,period));
        CREATE TABLE IF NOT EXISTS admin (id INTEGER PRIMARY KEY CHECK(id=1), username TEXT NOT NULL, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, expires REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS login_attempts (stamp REAL NOT NULL);
        """)
    os.chmod(DB, 0o600)
    if os.environ.get("DASHBOARD_ENCRYPTION_KEY_FILE"):
        cipher = encryption_cipher()
        with closing(database()) as conn, conn:
            for key, blob in conn.execute("SELECT id,config FROM stores").fetchall():
                if not blob.startswith(b"fernet:"):
                    if os.name == "nt":
                        blob = protected(blob, decrypt=True)
                    conn.execute("UPDATE stores SET config=? WHERE id=?", (b"fernet:" + cipher.encrypt(blob), key))


def encryption_cipher():
    filename = os.environ.get("DASHBOARD_ENCRYPTION_KEY_FILE")
    if not filename:
        return None
    return Fernet(Path(filename).read_bytes().strip())


def login(key):
    with auth_guard, closing(database()) as conn, conn:
        now = time.time()
        conn.execute("DELETE FROM login_attempts WHERE stamp < ?", (now - LOGIN_WINDOW,))
        if conn.execute("SELECT count(*) FROM login_attempts").fetchone()[0] >= LOGIN_LIMIT:
            return None, 429
        admin = conn.execute("SELECT password_hash FROM admin WHERE id=1").fetchone()
        valid = False
        if admin and re.fullmatch(r"shop_[A-Za-z0-9_-]{43}", key):
            try:
                valid = password_hasher.verify(admin[0], key)
            except (VerifyMismatchError, VerificationError, InvalidHashError):
                pass
        if not valid:
            conn.execute("INSERT INTO login_attempts VALUES (?)", (now,))
            return None, 401
        conn.execute("DELETE FROM login_attempts")
        conn.execute("DELETE FROM sessions WHERE expires <= ?", (now,))
        token = secrets.token_urlsafe(32)
        conn.execute("INSERT INTO sessions VALUES (?,?)", (hashlib.sha256(token.encode()).hexdigest(), now + SESSION_SECONDS))
        return token, 200


def session_hash(header):
    try:
        cookie = SimpleCookie()
        cookie.load(header or "")
        token = cookie["dashboard_session"].value
        if not token or len(token) > 128 or not token.isascii():
            return None
        return hashlib.sha256(token.encode()).hexdigest()
    except (KeyError, ValueError):
        return None


def authenticated(header):
    token = session_hash(header)
    if not token:
        return False
    with closing(database()) as conn:
        return conn.execute("SELECT 1 FROM sessions WHERE token_hash=? AND expires>?", (token, time.time())).fetchone() is not None


def has_admin():
    with closing(database()) as conn:
        return conn.execute("SELECT 1 FROM admin WHERE id=1").fetchone() is not None


def setup_admin(name):
    if not 2 <= len(name) <= 100:
        raise ValueError("Tên quản trị viên cần có từ 2 đến 100 ký tự.")
    with auth_guard, closing(database()) as conn, conn:
        if conn.execute("SELECT 1 FROM admin WHERE id=1").fetchone():
            return None
        key = "shop_" + secrets.token_urlsafe(32)
        conn.execute("INSERT INTO admin VALUES (1,?,?)", (name, password_hasher.hash(key)))
        return key


def protected(data, decrypt=False):
    cipher = encryption_cipher()
    if data.startswith(b"fernet:") and decrypt:
        if cipher is None:
            raise RuntimeError("Missing dashboard encryption key.")
        return cipher.decrypt(data[len(b"fernet:"):])
    if cipher and not decrypt:
        return b"fernet:" + cipher.encrypt(data)
    if os.name == "nt":
        import win32crypt

        if decrypt:
            return win32crypt.CryptUnprotectData(data, None, None, None, 1)[1]
        return win32crypt.CryptProtectData(data, "Shopify report", None, None, None, 1)
    return data  # On POSIX the directory and DB are owner-only.


def config_id(domain):
    return hashlib.sha256(domain.lower().encode()).hexdigest()[:20]


class StoreError(ValueError):
    pass


def normalize_domain(value):
    value = value.strip().lower()
    if value.startswith("https://"):
        parsed = urlsplit(value)
        if parsed.netloc != "admin.shopify.com" or parsed.query or parsed.fragment:
            raise StoreError("Nhập tên shop, domain myshopify.com hoặc URL Shopify Admin hợp lệ.")
        match = re.fullmatch(r"/store/([a-z0-9][a-z0-9-]*)/?", parsed.path)
        if not match:
            raise StoreError("URL Shopify Admin phải có dạng https://admin.shopify.com/store/ten-shop.")
        value = match.group(1)
    else:
        value = value.removesuffix("/")
    if value.endswith(".myshopify.com"):
        value = value[:-len(".myshopify.com")]
    if len(value) > 63 or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", value):
        raise StoreError("Tên shop không hợp lệ. Chỉ dùng chữ, số và dấu gạch ngang.")
    return value + ".myshopify.com"


def store_lock(key):
    with guard:
        return locks.setdefault(key, Lock())


def base_env():
    return read_env(ROOT / ".env") if (ROOT / ".env").exists() else {}


def configs():
    base = base_env()
    stores = {}
    if base.get("SHOPIFY_SHOP_DOMAIN"):
        stores[config_id(base["SHOPIFY_SHOP_DOMAIN"])] = base
    with closing(database()) as conn:
        for key, blob in conn.execute("SELECT id,config FROM stores"):
            stores[key] = json.loads(protected(blob, decrypt=True))
    return stores


def store_list():
    base_domain = base_env().get("SHOPIFY_SHOP_DOMAIN", "").strip().lower()
    with closing(database()) as conn:
        health = {
            i: (s, json.loads(m or "{}"), u)
            for i, s, m, u in conn.execute("SELECT * FROM health")
        }
    result = []
    for key, cfg in configs().items():
        status, m, updated = health.get(key, ("new", {}, None))
        domain = cfg["SHOPIFY_SHOP_DOMAIN"]
        result.append(
            {
                "id": key,
                "name": cfg.get("DISPLAY_NAME")
                or m.get("name")
                or domain.split(".")[0],
                "domain": domain,
                "currency": m.get("currency"),
                "zone": m.get("zone"),
                "proxy": bool(cfg.get("PROXY_URL")),
                "status": status,
                "updated": updated,
                "fromEnv": bool(base_domain and config_id(base_domain) == key),
            }
        )
    return result


def fetch_store(key, start, end, zone, force):
    period = f"ledger2/{start}/{end}/{zone}"
    with store_lock(key), closing(database()) as conn, conn:
        cfg = configs().get(key)
        if cfg is None:
            raise StoreError("Không tìm thấy cửa hàng.")
        cached = conn.execute(
            "SELECT stamp,payload FROM reports WHERE id=? AND period=?", (key, period)
        ).fetchone()
        if cached and not force and time.time() - cached[0] < 300:
            return json.loads(cached[1])
        try:
            client = ShopifyClient(cfg)
            meta = metadata(client)
            fresh = report(client, meta, start, end, zone)
        except ToolError as exc:
            fresh = {"issues": {"connection": public_error(exc)}}
        issues = fresh["issues"]
        old = json.loads(cached[1]) if cached else None
        if (
            issues
            and old
            and (not old["issues"] or "connection" in issues or "orders" in issues)
        ):
            result = {**old, "stale": True, "refreshIssues": issues}
            conn.execute("UPDATE reports SET stamp=0 WHERE id=? AND period=?", (key, period))
        else:
            result = fresh
            if "meta" in fresh and (
                "orders" not in issues or "campaigns" not in issues
            ):
                conn.execute(
                    "INSERT OR REPLACE INTO reports VALUES(?,?,?,?)",
                    (key, period, time.time(), json.dumps(fresh)),
                )
                conn.execute(
                    "DELETE FROM reports WHERE id=? AND period NOT IN (SELECT period FROM reports WHERE id=? ORDER BY stamp DESC LIMIT 96)",
                    (key, key),
                )
        state = "offline" if "connection" in issues else "partial" if issues else "ok"
        conn.execute(
            """INSERT INTO health VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status,
                    meta=COALESCE(excluded.meta,health.meta),updated=COALESCE(excluded.updated,health.updated)""",
            (
                key,
                state,
                json.dumps(fresh["meta"]) if "meta" in fresh else None,
                result.get("syncedAt"),
            ),
        )
        return result


def form_config(body):
    stores = configs()
    domain = normalize_domain(body.get("domain", ""))
    key = config_id(domain)
    old = stores.get(key, {})
    if body.get("id") and (body["id"] != key or not old):
        raise StoreError("Tên miền cửa hàng đã lưu không thể thay đổi.")
    if old and not body.get("id"):
        raise StoreError("Tên miền này đã có trong danh sách.")
    cfg = old.copy()
    cfg.update(
        SHOPIFY_SHOP_DOMAIN=domain,
        DISPLAY_NAME=body.get("name", "").strip()[:80] or domain.split(".")[0],
    )
    defaults = base_env()
    for name in ("SHOPIFY_API_VERSION", "SHOPIFY_CA_BUNDLE"):
        cfg.setdefault(
            name, defaults.get(name, "2026-10" if name == "SHOPIFY_API_VERSION" else "")
        )
    for form, field in (
        ("clientId", "SHOPIFY_CLIENT_ID"),
        ("secret", "SHOPIFY_CLIENT_SECRET"),
        ("proxy", "PROXY_URL"),
    ):
        value = body.get(form, "").strip()
        if value:
            if field == "PROXY_URL" and "://" not in value:
                parts = value.split(":", 3)
                if len(parts) != 4:
                    raise ValueError("Proxy cần có host, port, username và password.")
                h, p, u, pw = parts
                value = f"http://{quote(u,safe='')}:{quote(pw,safe='')}@{h}:{p}"
            cfg[field] = value
    if body.get("secret") or body.get("clientId"):
        cfg.pop("SHOPIFY_ACCESS_TOKEN", None)
    return key, cfg


def change_store(action, body):
    domain = normalize_domain(body.get("domain", ""))
    with store_lock(config_id(domain)):
        return change_store_locked(action, body)


def change_store_locked(action, body):
    key, cfg = form_config(body)
    signature = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).digest()
    if action == "test":
        client = ShopifyClient(cfg)
        meta = metadata(client)
        today = datetime.now(ZoneInfo(meta["zone"])).date()
        issues = report(client, meta, today, today, meta["zone"])["issues"]
        token = secrets.token_urlsafe(24)
        with guard:
            for k in list(proofs):
                if proofs[k][0] < time.monotonic():
                    del proofs[k]
            proofs[token] = (time.monotonic() + 600, signature, meta, issues, key)
        return {"proof": token, "issues": issues, "meta": meta}
    with guard:
        proof = proofs.pop(body.get("proof", ""), None)
    if not proof or proof[0] < time.monotonic() or proof[1] != signature:
        raise ValueError("Kiểm tra kết nối sau khi thay đổi cấu hình.")
    with closing(database()) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO stores VALUES(?,?)",
            (key, protected(json.dumps(cfg).encode())),
        )
        conn.execute("UPDATE reports SET stamp=0 WHERE id=?", (key,))
        conn.execute(
            "INSERT OR REPLACE INTO health VALUES(?,?,?,?)",
            (key, "partial" if proof[3] else "ok", json.dumps(proof[2]), None),
        )
    return {"id": key}


def delete_store(key):
    if not re.fullmatch(r"[0-9a-f]{20}", key):
        raise StoreError("Không tìm thấy cửa hàng.")
    with store_lock(key):
        domain = base_env().get("SHOPIFY_SHOP_DOMAIN", "").strip().lower()
        if domain and config_id(domain) == key:
            raise StoreError("Cửa hàng này được cấu hình trong .env. Hãy xóa cấu hình đó trong .env trước.")
        with closing(database()) as conn, conn:
            if not conn.execute("SELECT 1 FROM stores WHERE id=?", (key,)).fetchone():
                raise StoreError("Không tìm thấy cửa hàng.")
            conn.execute("DELETE FROM reports WHERE id=?", (key,))
            conn.execute("DELETE FROM health WHERE id=?", (key,))
            conn.execute("DELETE FROM stores WHERE id=?", (key,))
        with guard:
            for token, proof in list(proofs.items()):
                if proof[4] == key:
                    del proofs[token]
    return {"ok": True}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, status, content, mime="application/json", cookie=None):
        if mime == "application/json":
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def dispatch(self, post=False):
        host = self.headers.get("Host", "")
        public_origin = os.environ.get("DASHBOARD_PUBLIC_ORIGIN", "")
        allowed_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if public_origin:
            allowed_hosts.add(urlsplit(public_origin).netloc)
        if host not in allowed_hosts:
            return self.send_data(403, {"error": "Host không hợp lệ."})
        origin = public_origin if public_origin and host == urlsplit(public_origin).netloc else "http://" + host
        url = urlsplit(self.path)
        if url.path.startswith("/api/") and (
            self.headers.get("Sec-Fetch-Site") == "cross-site"
            or self.headers.get("Origin", origin) != origin
        ):
            return self.send_data(403, {"error": "Yêu cầu phải xuất phát từ dashboard cục bộ."})
        try:
            if post:
                if (
                    self.headers.get("Origin") != origin
                    or self.headers.get("X-Report-UI") != "1"
                ):
                    return self.send_data(403, {"error": "Yêu cầu không hợp lệ."})
                if url.path not in ("/api/stores/test", "/api/stores/save", "/api/stores/delete", "/api/login", "/api/logout", "/api/setup"):
                    return self.send_data(404, {})
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= 16384:
                    raise ValueError("Kích thước cấu hình không hợp lệ.")
                body = json.loads(self.rfile.read(n))
                if not isinstance(body, dict) or not all(
                    isinstance(v, str) for v in body.values()
                ):
                    raise ValueError("Cấu hình không hợp lệ.")
                if url.path == "/api/setup":
                    if public_origin or host not in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}:
                        return self.send_data(403, {"error": "Chỉ khởi tạo trên máy cục bộ; trên VPS dùng lệnh admin.py."})
                    key = setup_admin(body.get("name", "").strip())
                    if key is None:
                        return self.send_data(409, {"error": "Admin đã được khởi tạo."})
                    return self.send_data(200, {"key": key})
                if url.path == "/api/login":
                    key = body.get("key", "")
                    if len(key) > 1024:
                        raise ValueError("Thông tin không hợp lệ.")
                    token, status = login(key)
                    if not token:
                        return self.send_data(status, {"error": "Quá nhiều lần thử. Vui lòng thử lại sau 15 phút." if status == 429 else "Admin key không đúng."})
                    cookie = f"dashboard_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={SESSION_SECONDS}" + ("; Secure" if origin.startswith("https://") else "")
                    return self.send_data(200, {"ok": True}, cookie=cookie)
                if not authenticated(self.headers.get("Cookie")):
                    return self.send_data(401, {"error": "Vui lòng đăng nhập."})
                if url.path == "/api/logout":
                    with closing(database()) as conn, conn:
                        conn.execute("DELETE FROM sessions WHERE token_hash=?", (session_hash(self.headers.get("Cookie")),))
                    return self.send_data(200, {"ok": True}, cookie="dashboard_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0" + ("; Secure" if origin.startswith("https://") else ""))
                if url.path == "/api/stores/delete":
                    return self.send_data(200, delete_store(body.get("id", "")))
                return self.send_data(
                    200, change_store(url.path.rsplit("/", 1)[1], body)
                )
            if url.path in STATIC:
                name, mime = STATIC[url.path]
                if url.path == "/" and not authenticated(self.headers.get("Cookie")):
                    name = "login.html" if has_admin() or public_origin else "setup.html"
                return self.send_data(200, (ROOT / "web" / name).read_bytes(), mime)
            if url.path.startswith("/api/") and not authenticated(self.headers.get("Cookie")):
                return self.send_data(401, {"error": "Vui lòng đăng nhập."})
            if url.path == "/api/stores":
                return self.send_data(200, store_list())
            if url.path == "/api/report":
                q = dict((k, v[0]) for k, v in parse_qs(url.query).items())
                start, end = (
                    date.fromisoformat(q["start"]),
                    date.fromisoformat(q["end"]),
                )
                if start > end or q["zone"] not in ZONES:
                    raise ValueError("Khoảng ngày hoặc múi giờ không hợp lệ.")
                return self.send_data(
                    200,
                    fetch_store(q["id"], start, end, q["zone"], q.get("force") == "1"),
                )
            self.send_data(404, {})
        except ToolError as exc:
            self.send_data(400, {"error": public_error(exc)})
        except StoreError as exc:
            self.send_data(400, {"error": str(exc)})
        except (ValueError, KeyError, OverflowError):
            self.send_data(
                400,
                {
                    "error": "Kiểm tra lại cấu hình, tên miền, khoảng ngày hoặc kết quả kiểm tra kết nối."
                },
            )
        except Exception:
            self.send_data(
                500, {"error": "Không đọc được dữ liệu cục bộ hoặc phản hồi Shopify."}
            )

    def do_GET(self):
        self.dispatch()

    def do_POST(self):
        self.dispatch(True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1", help="Listen address (default: loopback)")
    args = parser.parse_args()
    public_origin = os.environ.get("DASHBOARD_PUBLIC_ORIGIN", "")
    if public_origin:
        parsed = urlsplit(public_origin)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.path or parsed.query or parsed.fragment:
            parser.error("DASHBOARD_PUBLIC_ORIGIN must be an HTTPS origin without a path")
    init_db()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Dashboard: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
