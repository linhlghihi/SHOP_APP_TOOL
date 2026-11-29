import json
import tempfile
import threading
import time
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import dashboard


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(dashboard, "DB", Path(self.temp.name) / "db" / "local.db")
        self.db_patch.start()
        self.env_patch = patch.object(dashboard, "base_env", return_value={})
        self.env_patch.start()
        dashboard.init_db()
        self.key = dashboard.config_id("sample.myshopify.com")
        with closing(dashboard.database()) as conn, conn:
            conn.execute("INSERT INTO stores VALUES (?,?)", (self.key, json.dumps({"SHOPIFY_SHOP_DOMAIN": "sample.myshopify.com"}).encode()))
            conn.execute("INSERT INTO reports VALUES (?,?,?,?)", (self.key, "old", 1, "{}"))
            conn.execute("INSERT INTO health VALUES (?,?,?,?)", (self.key, "ok", "{}", "today"))

    def tearDown(self):
        self.env_patch.stop()
        self.db_patch.stop()
        self.temp.cleanup()

    def test_domain_normalization_and_validation(self):
        for value in (" Sample ", "sample.myshopify.com/", "https://admin.shopify.com/store/SAMPLE/"):
            self.assertEqual(dashboard.normalize_domain(value), "sample.myshopify.com")
        for value in ("", "-sample", "sample-", "https://evil.com/store/sample", "https://admin.shopify.com/store/sample?x=1", "sample.myshopify.com.evil.com", "a" * 64):
            with self.subTest(value=value), self.assertRaises(dashboard.StoreError):
                dashboard.normalize_domain(value)
        with self.assertRaisesRegex(dashboard.StoreError, "đã có"):
            dashboard.form_config({"domain": "SAMPLE"})

    def test_delete_removes_store_cache_and_health(self):
        dashboard.delete_store(self.key)
        with closing(dashboard.database()) as conn:
            for table in ("stores", "reports", "health"):
                self.assertEqual(conn.execute(f"SELECT COUNT(*) FROM {table} WHERE id=?", (self.key,)).fetchone()[0], 0)
        with self.assertRaises(dashboard.StoreError):
            dashboard.delete_store(self.key)

    def test_env_store_cannot_be_deleted(self):
        with patch.object(dashboard, "base_env", return_value={"SHOPIFY_SHOP_DOMAIN": "sample.myshopify.com"}):
            self.assertTrue(dashboard.store_list()[0]["fromEnv"])
            with self.assertRaisesRegex(dashboard.StoreError, r"\.env"):
                dashboard.delete_store(self.key)
        self.assertIn(self.key, dashboard.configs())

    def test_delete_waits_for_inflight_report_then_removes_it(self):
        started = threading.Event()
        release = threading.Event()
        def slow_report(*args):
            started.set()
            self.assertTrue(release.wait(5))
            return {"meta": {}, "orders": [], "issues": {}, "syncedAt": "now"}
        with patch.object(dashboard, "ShopifyClient"), patch.object(dashboard, "metadata", return_value={}), patch.object(dashboard, "report", side_effect=slow_report):
            worker = threading.Thread(target=dashboard.fetch_store, args=(self.key, "2026-01-01", "2026-01-02", "UTC", True))
            worker.start()
            self.assertTrue(started.wait(5))
            deleted = threading.Event()
            remover = threading.Thread(target=lambda: (dashboard.delete_store(self.key), deleted.set()))
            remover.start()
            time.sleep(.1)
            self.assertFalse(deleted.is_set())
            release.set()
            worker.join(5)
            remover.join(5)
            self.assertTrue(deleted.is_set())
        with closing(dashboard.database()) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM reports WHERE id=?", (self.key,)).fetchone()[0], 0)


if __name__ == "__main__":
    unittest.main()
