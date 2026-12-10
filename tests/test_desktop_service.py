import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from assetlibrary import known_libraries
from assetlibrary.desktop_service import DesktopService, check_remembered, startup_library
from assetlibrary import update_recovery, updates


class DesktopSwitchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.service = DesktopService(self.root / "desktop.json")
        self.addCleanup(self.service.close)
        self.client = build_opener(ProxyHandler({}))
        self.service.activate(self.root / "original", False, "127.0.0.1", preferred_port=0)

    def info(self):
        with self.client.open(self.service.url + "api/v2/info", timeout=3) as resp:
            return json.load(resp)

    def test_idle_loop_waits_for_io_on_both_listeners(self):
        self.assertGreater(self.service.server.adj.asyncore_loop_timeout, 0)
        self.service.activate(self.root / "original", True, "127.0.0.1", preferred_port=0)
        for server in (self.service.server, self.service.server.console):
            self.assertGreater(server.adj.asyncore_loop_timeout, 0)

    def test_preference_failure_keeps_live_library(self):
        previous = self.info()
        url = self.service.url
        preferences = self.service.preferences.read_bytes()
        with patch("assetlibrary.desktop_service.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.service.activate(self.root / "other", False, "127.0.0.1", preferred_port=0)
        self.assertEqual(self.service.url, url)
        self.assertEqual(self.info(), previous)
        self.assertEqual(self.service.preferences.read_bytes(), preferences)

    def test_update_retry_returns_to_original_port_without_saving_fallback(self):
        self.service.close()
        root = self.root / "original"
        identity = update_recovery.identity(root)
        updater = updates.Updater(self.root)
        updater.desktop = True
        self.service.updater = updater
        folder = self.root / "updates" / "checkpoint"
        folder.mkdir(parents=True)
        with socket.socket() as blocker:
            blocker.bind(("127.0.0.1", 0))
            blocker.listen()
            port = blocker.getsockname()[1]
            self.service.save_preferences(identity, root, False, "127.0.0.1", port, False)
            preferences = self.service.preferences.read_bytes()
            updater.bind_library(root, "127.0.0.1", port, False, False)
            updates.snapshot(root, self.root, folder)
            record = dict(to=updater.current, status="pending", root=str(root), identity=identity,
                          launch=updater.launch.copy(), checkpoint=str(folder))
            update_recovery.atomic_json(folder / "checkpoint.json", record)
            update_recovery.atomic_json(updater.receipt_path, record)
            self.service.activate(root, False, "127.0.0.1", preferred_port=port, lan_browse=False, user_opened=False)
            fallback = self.service.url
            self.assertNotEqual(int(self.service.server.effective_port), port)
            self.assertEqual(self.service.preferences.read_bytes(), preferences)
            self.assertTrue(updater.status()["recovery"])
            with self.assertRaises(OSError):
                self.service.retry_update(record)
            self.assertEqual(self.service.url, fallback)
            self.assertTrue(updater.status()["recovery"])
            self.assertEqual(self.service.preferences.read_bytes(), preferences)
        self.service.retry_update(record)
        self.assertEqual(self.service.url, f"http://127.0.0.1:{port}/")
        self.assertEqual(self.info()["instance_id"], identity["instance_id"])
        self.assertEqual(json.loads(updater.receipt_path.read_text(encoding="utf8"))["status"], "verified")
        self.assertFalse(updater.status()["recovery"])
        self.assertEqual(startup_library(self.root)[1]["port"], port)

    def test_switch_separates_libraries_and_network_access(self):
        original = self.info()
        old_url = self.service.url
        self.service.activate(self.root / "other", True, "127.0.0.1", preferred_port=0, lan_browse=False)
        self.assertNotEqual(original["library_id"], self.service.identity["library_id"])
        self.assertEqual(check_remembered(self.root / "original", original)["name"], "original")
        with self.assertRaises(HTTPError) as exc:
            self.info()
        self.assertEqual(exc.exception.code, 401)
        with self.assertRaises(OSError):
            self.client.open(old_url + "api/v2/info", timeout=2)
        self.service.activate(self.root / "original", False, "127.0.0.1", preferred_port=0)
        self.assertEqual(self.info(), original)

    def test_restart_uses_selected_library_and_keeps_both_bookmarks(self):
        path = self.root / "factory"
        self.service.activate(path,False,"127.0.0.1",preferred_port=0)
        identity = self.service.identity
        self.service.close()
        selected, record = startup_library(self.root)
        self.assertEqual(selected,path)
        self.assertEqual(record["instance_id"],identity["instance_id"])
        self.service.activate(selected,False,"127.0.0.1",preferred_port=0)
        self.assertEqual(self.info()["library_id"],identity["library_id"])
        self.assertEqual({Path(r["root"]).name for r in known_libraries.entries(self.root)},{"original","factory"})
        self.service.close()
        detached = self.root / "disconnected-drive"
        detached.mkdir()
        path.rename(detached / "factory")
        # A disconnected last-used library remains first in history. Startup uses the next accessible one.
        self.assertEqual(startup_library(self.root)[0], self.root / "original")
        self.assertEqual(known_libraries.entries(self.root)[0]["root"], str(path))
        (self.root / "original").rename(detached / "original")
        self.service.preferences.unlink()
        with self.assertRaisesRegex(ValueError,"原磁盘"):
            startup_library(self.root)
        self.assertFalse((self.root / "Library").exists())

    def test_guest_switch_keeps_url_and_does_not_issue_session(self):
        path = self.root / "original"
        self.service.activate(path, True, "127.0.0.1", preferred_port=0)
        url = self.service.url
        with self.client.open(url + "api/v1/info") as res:
            self.assertTrue(json.load(res)["guest"])
            self.assertIsNone(res.headers.get("Set-Cookie"))
        self.service.activate(path, True, "127.0.0.1", lan_browse=False)
        self.assertEqual(self.service.url, url)
        self.assertFalse(json.loads(self.service.preferences.read_text())["lan_browse"])
        with self.assertRaises(HTTPError) as err:
            self.client.open(url + "api/v1/info")
        self.assertEqual(err.exception.code, 401)
        self.service.activate(path, True, "127.0.0.1", lan_browse=True)
        with self.client.open(url + "api/v1/info") as res:
            self.assertFalse(json.load(res)["can_manage"])
