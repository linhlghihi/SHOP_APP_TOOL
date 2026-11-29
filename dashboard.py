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
import sqlite3
from threading import Lock
import time
from urllib.parse import parse_qs, quote, urlsplit
from zoneinfo import ZoneInfo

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
}
guard = Lock()
locks = {}
proofs = {}


def database():
    return sqlite3.connect(DB, timeout=15)


def init_db():
    DB.parent.mkdir(mode=0o700, exist_ok=True)
    with closing(database()) as conn, conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS stores (id TEXT PRIMARY KEY, config BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS health (id TEXT PRIMARY KEY, status TEXT, meta TEXT, updated TEXT);
        CREATE TABLE IF NOT EXISTS reports (id TEXT, period TEXT, stamp REAL, payload TEXT, PRIMARY KEY(id,period));
        """)
    os.chmod(DB, 0o600)


def protected(data, decrypt=False):
    if os.name == "nt":
        import win32crypt

        if decrypt:
            return win32crypt.CryptUnprotectData(data, None, None, None, 1)[1]
        return win32crypt.CryptProtectData(data, "Shopify report", None, None, None, 1)
    return data  # On POSIX the directory and DB are owner-only.


def config_id(domain):
    return hashlib.sha256(domain.lower().encode()).hexdigest()[:20]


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
            }
        )
    return result


def fetch_store(key, start, end, zone, force):
    cfg = configs().get(key)
    if cfg is None:
        raise ValueError("Không tìm thấy cửa hàng.")
    period = f"ledger2/{start}/{end}/{zone}"
    with guard:
        lock = locks.setdefault(key, Lock())
    with lock, closing(database()) as conn, conn:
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
    domain = body.get("domain", "").strip().lower()
    key = config_id(domain)
    old = stores.get(key, {})
    if body.get("id") and (body["id"] != key or not old):
        raise ValueError("Tên miền cửa hàng đã lưu không thể thay đổi.")
    if old and not body.get("id"):
        raise ValueError("Tên miền này đã có trong danh sách.")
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
            proofs[token] = (time.monotonic() + 600, signature, meta, issues)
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


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_data(self, status, content, mime="application/json"):
        if mime == "application/json":
            content = json.dumps(content, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def dispatch(self, post=False):
        host = self.headers.get("Host", "")
        if host not in {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }:
            return self.send_data(403, {"error": "Host không hợp lệ."})
        url = urlsplit(self.path)
        if url.path.startswith("/api/") and (
            self.headers.get("Sec-Fetch-Site") == "cross-site"
            or self.headers.get("Origin", "http://" + host) != "http://" + host
        ):
            return self.send_data(403, {"error": "Yêu cầu phải xuất phát từ dashboard cục bộ."})
        try:
            if post:
                if (
                    self.headers.get("Origin") != "http://" + host
                    or self.headers.get("X-Report-UI") != "1"
                ):
                    return self.send_data(403, {"error": "Yêu cầu không hợp lệ."})
                if url.path not in ("/api/stores/test", "/api/stores/save"):
                    return self.send_data(404, {})
                n = int(self.headers.get("Content-Length", 0))
                if not 0 < n <= 16384:
                    raise ValueError("Kích thước cấu hình không hợp lệ.")
                body = json.loads(self.rfile.read(n))
                if not isinstance(body, dict) or not all(
                    isinstance(v, str) for v in body.values()
                ):
                    raise ValueError("Cấu hình không hợp lệ.")
                return self.send_data(
                    200, change_store(url.path.rsplit("/", 1)[1], body)
                )
            if url.path in STATIC:
                name, mime = STATIC[url.path]
                return self.send_data(200, (ROOT / "web" / name).read_bytes(), mime)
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
    args = parser.parse_args()
    init_db()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Dashboard: http://127.0.0.1:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
