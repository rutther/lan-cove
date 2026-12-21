"""Exercise the desktop service with isolated profiles and real loopback requests."""
import json
from pathlib import Path
import socket
import tempfile
import unittest
from urllib.request import ProxyHandler, build_opener

from assetlibrary import known_libraries, update_recovery, updates
from assetlibrary.desktop_service import DesktopService, read_identity
from assetlibrary.library import Library, Problem
from assetlibrary.desktop_workspace import DesktopWorkspace
from assetlibrary.desktop_language import LanguagePreference


class DesktopStartupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.home = self.base / "profile"
        self.home.mkdir()
        self.prefs = self.home / "desktop.json"
        self.http = build_opener(ProxyHandler({}))
        self.service = None
        self.addCleanup(self.stop)

    def stop(self):
        if self.service:
            self.service.close()

    def updater(self):
        updater = updates.Updater(self.home)
        updater.desktop = True
        updater.base = self.base / "installation"
        return updater

    def start(self):
        self.stop()
        self.service = DesktopService(self.prefs, self.updater())
        path = self.service.start_desktop(["127.0.0.1"])
        self.assertTrue(self.service.running)
        self.assertFalse(self.service.shared)
        with self.http.open(self.service.server.admin_url, timeout=5) as response:
            self.assertEqual(response.status, 200)
        return path

    def listing(self):
        url = self.service.server.admin_url + "api/v1/desktop/directories?items=assets"
        with self.http.open(url, timeout=5) as response:
            return {Path(row["root"]): row for row in json.load(response)["directories"]}

    def add(self, library, name):
        with library.connect(write=True) as db:
            return library.add_asset(db, {"name": name, "category": "模型"})

    def original(self):
        lib = Library(self.base / "project")
        self.add(lib, "旧项目")
        identity = read_identity(lib.root)
        known_libraries.remember(self.home, lib.root, identity)
        self.prefs.write_text(json.dumps(dict(identity, root=str(lib.root))), "utf8")
        return lib.root

    def test_settings_home_is_usable_with_only_stale_preferences(self):
        self.prefs.write_text('{"port": 8786}', "utf8")
        current = self.start()
        workspace = DesktopWorkspace(self.service, LanguagePreference(self.home), lambda: [], {}, lambda: "")
        snapshot = workspace.snapshot(library_counts=True)
        self.assertEqual(snapshot["current"]["root"], str(current))
        self.assertTrue(snapshot["current"]["address"])
        self.assertTrue(snapshot["current"]["write"]["online"])
        self.assertTrue(snapshot["libraries"][0]["available"])
        self.assertNotIn("请连接原磁盘", snapshot["warning"])

    def test_old_unreadable_database_left_untouched(self):
        old = self.home / "Library"
        old.mkdir()
        db = old / "library.sqlite3"
        db.write_bytes(b"unreadable")
        self.prefs.write_text(json.dumps({"root": str(old)}), "utf8")
        new = self.start()
        self.assertNotEqual(new, old)
        self.assertEqual(self.start(), new)
        self.assertEqual(db.read_bytes(), b"unreadable")

    def test_explicitly_removed_original_cannot_be_reopened_by_pending_receipt(self):
        root = self.original()
        receipt = self.checkpoint(root)
        known_libraries.forget(self.home, root)
        self.assertNotEqual(self.start(), root)
        self.assertNotIn(root, self.listing())
        self.assertEqual(json.loads(receipt.read_bytes())["status"], "pending")

    def test_clean_install_and_same_version_reinstall(self):
        path = self.start()
        self.assertEqual(path, self.home / "Library")
        self.add(self.service.lib, "保留")
        self.stop()
        self.prefs.unlink()
        (self.home / "library-history.sqlite3").unlink()
        self.assertEqual(self.start(), path)
        self.assertEqual(self.listing()[path]["asset_count"], 1)

    def test_old_profile_without_root_and_invalid_update_receipt(self):
        self.prefs.write_text("{}", "utf8")
        self.updater().profile_receipt(None, "", 0).write_text("{", "utf8")
        path = self.start()
        self.add(self.service.lib, "新资产")
        self.prefs.write_text("{", "utf8")
        self.assertEqual(self.start(), path)
        self.assertEqual([item["name"] for item in self.listing()[path]["items"]], ["新资产"])

    def test_all_offline_replug_during_use_then_restart(self):
        root = self.original()
        original = self.prefs.read_bytes()
        away = root.rename(self.base / "away")
        new = self.start()
        self.assertFalse(root.exists())
        self.assertNotIn("asset_count", self.listing()[root])
        self.assertEqual(self.prefs.read_bytes(), original)
        self.add(self.service.lib, "离线期间新增")
        self.assertEqual(self.start(), new)
        away.rename(root)
        self.assertEqual({row["items"][0]["name"] for row in self.listing().values()}, {"旧项目", "离线期间新增"})
        self.assertEqual(self.start(), root)
        self.assertEqual(set(self.listing()), {new, root})

    def test_another_online_folder_precedes_creating_a_new_one(self):
        other = Library(self.base / "other")
        known_libraries.remember(self.home, other.root, read_identity(other.root),
                                 network=dict(bind="127.0.0.1", shared=True, port=28991, lan_browse=True))
        root = self.original()
        root.rename(self.base / "removed-drive")
        self.assertEqual(self.start(), other.root)
        self.assertEqual(len(self.listing()), 2)
        self.assertEqual(json.loads(self.prefs.read_text())["root"], str(root))

    def test_forgotten_and_unrecognized_locations_are_never_reused(self):
        path = self.home / "Library"
        Library(path)
        known_libraries.remember(self.home, path, read_identity(path))
        known_libraries.forget(self.home, path)
        path.rename(self.base / "forgotten")
        occupied = self.home / "Library-2"
        occupied.mkdir()
        (occupied / "notes").write_text("keep")
        new = self.start()
        self.assertFalse(path.exists())
        self.assertEqual(list(occupied.iterdir()), [occupied / "notes"])
        self.assertEqual(set(self.listing()), {new})

    def test_replaced_directory_is_not_adopted_or_modified(self):
        root = self.original()
        root.rename(self.base / "away")
        Library(root)
        before = (root / "library.sqlite3").read_bytes()
        self.assertNotEqual(self.start(), root)
        self.assertEqual((root / "library.sqlite3").read_bytes(), before)
        self.assertNotIn("asset_count", self.listing()[root])

    def checkpoint(self, root):
        up = self.updater()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        up.bind_library(root, "127.0.0.1", port, False, False)
        folder = self.home / "updates" / "1.8.6"
        folder.mkdir(parents=True)
        updates.snapshot(root, self.home, folder)
        record = {"from":"1.8.6", "to":up.current, "status":"pending", "root":str(root),
                  "launch":up.launch, "identity":read_identity(root), "checkpoint":str(folder)}
        update_recovery.atomic_json(folder / "checkpoint.json", record)
        update_recovery.atomic_json(up.receipt_path, record)
        return up.receipt_path

    def test_pending_186_upgrade_can_use_an_independent_directory(self):
        root = self.original()
        receipt = self.checkpoint(root)
        before = receipt.read_bytes()
        away = root.rename(self.base / "detached")
        new = self.start()
        self.assertNotEqual(root, new)
        self.add(self.service.lib, "新项目")
        self.assertEqual(receipt.read_bytes(), before)
        away.rename(root)
        self.assertIn(root, self.listing())
        self.service.open_local_view(self.listing()[root]["key"])
        self.assertEqual(receipt.read_bytes(), before)
        self.assertEqual(self.start(), root)
        self.assertEqual(json.loads(receipt.read_bytes())["status"], "verified")
        self.assertEqual(self.listing()[new]["asset_count"], 1)

    def test_failed_verification_does_not_block_new_work_or_acknowledge_old_data(self):
        root = self.original()
        receipt = self.checkpoint(root)
        checkpoint = Path(json.loads(receipt.read_bytes())["checkpoint"])
        (checkpoint / "library.sqlite3").rename(checkpoint / "unavailable")
        self.assertNotEqual(self.start(), root)
        self.add(self.service.lib, "独立项目")
        self.assertEqual(json.loads(receipt.read_bytes())["status"], "pending")
        with self.assertRaises(Problem):
            self.service.open_local_view(self.listing()[root]["key"])

    def test_legacy_setup_with_missing_root_keeps_previous_executable(self):
        previous = self.base / "previous.exe"
        previous.write_bytes(b"old program")
        self.prefs.write_text("{}", "utf8")
        update_recovery.legacy_desktop_checkpoint(self.home, self.base, previous, "1.8.6", "1.8.11")
        retained, = (self.home / "updates").glob("previous-*/AssetTeam.exe")
        self.assertEqual(retained.read_bytes(), previous.read_bytes())
        self.assertFalse(list(self.home.glob("update-*.json")))
        self.start()
