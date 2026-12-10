import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from assetlibrary import known_libraries
from assetlibrary.desktop_service import DesktopService, check_remembered, startup_library


class DesktopSwitchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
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
        path.rename(self.root / "disconnected")
        # A disconnected last-used library remains first in history. Startup uses the next accessible one.
        self.assertEqual(startup_library(self.root)[0], self.root / "original")
        self.assertEqual(known_libraries.entries(self.root)[0]["root"], str(path))
        (self.root / "original").rename(self.root / "also-disconnected")
        self.service.preferences.unlink()
        with self.assertRaisesRegex(ValueError,"曾打开"):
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
