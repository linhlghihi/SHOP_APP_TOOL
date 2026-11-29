import http.client
import json
import tempfile
import threading
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import dashboard
from cryptography.fernet import Fernet, InvalidToken

TEST_KEY = "shop_" + "a" * 43

class AuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(dashboard, "DB", Path(self.temp.name) / "data" / "db.sqlite")
        self.db_patch.start()
        dashboard.init_db()
        with closing(dashboard.database()) as conn, conn:
            conn.execute("INSERT INTO admin VALUES (1,?,?)", ("admin", dashboard.password_hasher.hash(TEST_KEY)))
        self.server = dashboard.ThreadingHTTPServer(("127.0.0.1", 0), dashboard.Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.origin = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.db_patch.stop()
        self.temp.cleanup()

    def request(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port)
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers or {})
        r = c.getresponse()
        result = (r.status, dict(r.getheaders()), r.read())
        c.close()
        return result

    def post(self, path, body, cookie=None, origin=None):
        headers = {"Origin": origin or self.origin, "X-Report-UI": "1", "Content-Type": "application/json"}
        if cookie:
            headers["Cookie"] = cookie
        return self.request("POST", path, body, headers)

    def test_login_protects_api_and_logout_revokes_session(self):
        self.assertEqual(self.request("GET", "/api/stores")[0], 401)
        self.assertEqual(self.post("/api/stores/delete", {"id": "0" * 20})[0], 401)
        self.assertIn(b"loginForm", self.request("GET", "/")[2])
        self.assertEqual(self.post("/api/login", {"key": "wrong"})[0], 401)
        status, headers, _ = self.post("/api/login", {"key": TEST_KEY})
        self.assertEqual(status, 200)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        self.assertIn("HttpOnly", headers["Set-Cookie"])
        self.assertEqual(self.request("GET", "/api/stores", headers={"Cookie": cookie})[0], 200)
        self.assertEqual(self.post("/api/logout", {}, cookie, "http://evil.example")[0], 403)
        self.assertEqual(self.post("/api/logout", {}, cookie)[0], 200)
        self.assertEqual(self.request("GET", "/api/stores", headers={"Cookie": cookie})[0], 401)

    def test_login_rate_limit(self):
        for _ in range(dashboard.LOGIN_LIMIT):
            self.assertEqual(self.post("/api/login", {"key": "wrong"})[0], 401)
        self.assertEqual(self.post("/api/login", {"key": TEST_KEY})[0], 429)

    def test_store_delete_requires_authenticated_same_origin(self):
        key = dashboard.config_id("sample.myshopify.com")
        with closing(dashboard.database()) as conn, conn:
            conn.execute("INSERT INTO stores VALUES (?,?)", (key, json.dumps({"SHOPIFY_SHOP_DOMAIN": "sample.myshopify.com"}).encode()))
        status, headers, _ = self.post("/api/login", {"key": TEST_KEY})
        self.assertEqual(status, 200)
        cookie = headers["Set-Cookie"].split(";", 1)[0]
        self.assertEqual(self.post("/api/stores/delete", {"id": key}, cookie, "http://evil.example")[0], 403)
        self.assertEqual(self.post("/api/stores/delete", {"id": key}, cookie)[0], 200)
        with closing(dashboard.database()) as conn:
            self.assertIsNone(conn.execute("SELECT id FROM stores WHERE id=?", (key,)).fetchone())

    def test_initial_setup_only_once(self):
        with closing(dashboard.database()) as conn, conn:
            conn.execute("DELETE FROM admin")
        self.assertIn(b"setupForm", self.request("GET", "/")[2])
        self.assertEqual(self.post("/api/setup", {"name": "Test"}, origin="http://evil.example")[0], 403)
        status, _, body = self.post("/api/setup", {"name": "Test Admin"})
        self.assertEqual(status, 200)
        key = json.loads(body)["key"]
        self.assertRegex(key, r"^shop_[A-Za-z0-9_-]{43}$")
        self.assertEqual(self.post("/api/setup", {"name": "Another Admin"})[0], 409)
        self.assertIn(b"loginForm", self.request("GET", "/")[2])
        self.assertEqual(self.post("/api/login", {"key": key})[0], 200)

    def test_store_credentials_encrypted_and_existing_rows_migrated(self):
        keyfile = Path(self.temp.name) / "key"
        keyfile.write_bytes(Fernet.generate_key())
        original = b'{"SHOPIFY_CLIENT_SECRET":"private-value"}'
        with closing(dashboard.database()) as conn, conn:
            conn.execute("INSERT INTO stores VALUES (?,?)", ("store", original))
        with patch.dict("os.environ", {"DASHBOARD_ENCRYPTION_KEY_FILE": str(keyfile)}):
            dashboard.init_db()
            with closing(dashboard.database()) as conn:
                blob = conn.execute("SELECT config FROM stores WHERE id='store'").fetchone()[0]
            self.assertTrue(blob.startswith(b"fernet:"))
            self.assertNotIn(b"private-value", blob)
            self.assertEqual(dashboard.protected(blob, decrypt=True), original)
            keyfile.write_bytes(Fernet.generate_key())
            with self.assertRaises(InvalidToken):
                dashboard.protected(blob, decrypt=True)


if __name__ == "__main__":
    unittest.main()
