"""Upgrade and independent-server regression tests using disposable user profiles."""
import hashlib
import json
import os
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from assetlibrary import cli, known_libraries
from assetlibrary.desktop_service import DesktopService, check_remembered, read_identity, startup_library
from assetlibrary.library import Library


class HistoryTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.home = self.directory / "profile"
        self.home.mkdir()

    def library(self, relative):
        root = self.directory / relative
        Library(root)
        return root, read_identity(root)

    def write(self, path, record, age):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record), encoding="utf8")
        os.utime(path, (age, age))

    def legacy(self, path, identity, age):
        digest = hashlib.sha256(os.fsencode(str(path))).hexdigest()
        self.write(self.home / f"library-{digest}.json", identity, age)

    def test_migrate_desktop_independent_and_unlocated_without_replacing_or_creating(self):
        a, first = self.library("external/project-a")
        b, second = self.library("external/project-b")
        c, third = self.library("other-drive/deep/offsite")
        self.write(self.home/"desktop.json", dict(first, root=str(a), bind="192.168.1.13", port=1234, shared=True), 100)
        self.legacy(b, second, 200)
        self.legacy(c, third, 150)
        records = known_libraries.entries(self.home)
        self.assertEqual([r["library_id"] for r in records], [second["library_id"], third["library_id"], first["library_id"]])
        self.assertEqual(records[0]["root"], str(b))
        self.assertFalse(records[0]["shared"])
        self.assertTrue(records[1]["needs_location"])
        self.assertEqual(records[1]["root"], "")
        self.assertTrue(records[2]["shared"])
        self.assertEqual(startup_library(self.home)[0], b)
        self.assertEqual(known_libraries.entries(self.home), records)
        b.rename(b.with_name("offline"))
        self.assertEqual(startup_library(self.home)[0], a)
        self.assertFalse(b.exists())
        located = known_libraries.at_path(self.home, c)
        self.assertEqual(located["instance_id"], third["instance_id"])
        self.assertEqual(len(known_libraries.entries(self.home)), 3)
        c.rename(c.with_name("offline"))
        Library(c)
        with self.assertRaisesRegex(ValueError, "已更换"):
            check_remembered(c, located)
        self.assertEqual(startup_library(self.home)[0], a)

    def test_private_profile_pre_identity_library_is_only_migrated_on_selection(self):
        root = self.home / "Example-0.1.0"
        root.mkdir()
        with closing(sqlite3.connect(root / "library.sqlite3")) as conn:
            conn.executescript("CREATE TABLE assets(id TEXT PRIMARY KEY,name TEXT,category TEXT,owner TEXT,description TEXT,created TEXT);"
                               "CREATE TABLE versions(id TEXT PRIMARY KEY,asset TEXT,num INTEGER,filename TEXT,digest TEXT,size INTEGER);")
        for ignored in ("Backups", "updates"):
            (self.home / ignored).mkdir()
            (self.home / ignored / "library.sqlite3").write_bytes((root / "library.sqlite3").read_bytes())
        records = known_libraries.entries(self.home)
        self.assertEqual([(row["source"], row["name"], row["opened"]) for row in records],
                         [("discovered", "Example-0.1.0", False)])
        self.assertEqual(check_remembered(root, records[0]), {"name": "Example-0.1.0"})
        with self.assertRaisesRegex(ValueError, "已有资料库"):
            startup_library(self.home)
        with closing(sqlite3.connect(root / "library.sqlite3")) as conn:
            self.assertFalse(conn.execute("SELECT 1 FROM sqlite_schema WHERE name='library_identity'").fetchone())

    def test_unopened_first_run_default_reopens_without_chooser(self):
        path, identity = self.library("profile/Library")
        known_libraries.remember(self.home, path, identity, opened=False)
        self.write(self.home / "desktop.json", dict(identity, root=str(path)), 100)
        self.assertEqual(startup_library(self.home)[0], path)

    def test_newer_legacy_bookmark_keeps_the_listeners_saved_settings(self):
        path, identity = self.library("visited/original")
        self.write(self.home / "desktop.json",
                   dict(identity, root=str(path), shared=True, bind="192.168.1.23", port=65316, lan_browse=False), 100)
        self.write(self.home / "known-libraries/original.json", dict(identity, root=str(path), opened=True), 120)
        reopened, record = startup_library(self.home)
        self.assertEqual(reopened, path)
        self.assertEqual(record["last_used_ns"], 120_000_000_000)
        self.assertEqual((record["shared"], record["bind"], record["port"], record["lan_browse"]),
                         (True, "192.168.1.23", 65316, False))

    def test_disconnected_desktop_preferences_without_name_retain_location_and_ids(self):
        root, identity = self.library("remote/original")
        root.rename(root.with_name("detached"))
        with_ids = {k: identity[k] for k in ("library_id", "instance_id")}
        for subdir, saved in (("full", with_ids), ("partial", {"instance_id": identity["instance_id"]}), ("path", {})):
            with self.subTest(subdir):
                profile = self.home / subdir
                self.write(profile / "desktop.json", dict(saved, root=str(root)), 100)
                row, = known_libraries.entries(profile)
                self.assertEqual((row["root"],row["name"]), (str(root),root.name))
                self.assertTrue(all(row[k] == v for k, v in saved.items()))
                with self.assertRaises(ValueError):
                    startup_library(profile)
                self.assertFalse(root.exists())
                self.assertFalse((profile / "Library").exists())

    def test_unlocated_only_does_not_create_an_empty_default(self):
        path, identity = self.library("remote/deep/library")
        self.legacy(path, identity, 100)
        with self.assertRaisesRegex(ValueError, "原磁盘"):
            startup_library(self.home)
        self.assertFalse((self.home / "Library").exists())
        self.assertEqual(known_libraries.entries(self.home)[0]["name"], identity["name"])

    def test_explicit_open_takes_priority_and_background_fallback_preserves_it(self):
        a, first = self.library("project/a")
        b, second = self.library("project/b")
        known_libraries.remember(self.home, a, first, source="serve")
        known_libraries.remember(self.home, b, second, source="serve")
        initial = known_libraries.entries(self.home)[0]["last_used_ns"]
        b.rename(b.with_name("offline-b"))
        service = DesktopService(self.home / "desktop.json")
        self.addCleanup(service.close)
        self.assertEqual(startup_library(self.home)[0], a)
        service.activate(a, False, "127.0.0.1", preferred_port=0, user_opened=False)
        self.assertEqual(known_libraries.entries(self.home)[0]["last_used_ns"], initial)
        service.note_opened()
        self.assertEqual(known_libraries.entries(self.home)[0]["root"], str(a))
        self.assertFalse(b.exists())

    def test_concurrent_bookmarks_and_restored_unopened_copy(self):
        originals = [self.library(f"libs/{i}") for i in range(5)]
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda entry: known_libraries.remember(self.home, *entry), originals))
        root, info = originals[-1]
        stamp = next(r["last_used_ns"] for r in known_libraries.entries(self.home) if r["root"] == str(root))
        known_libraries.remember(self.home, root, info, opened=False)
        records = known_libraries.entries(self.home)
        self.assertEqual(len(records), 5)
        self.assertEqual(next(r["last_used_ns"] for r in records if r["root"] == str(root)), stamp)
        new, info = self.library("new-copy")
        known_libraries.remember(self.home, new, info, opened=False)
        self.assertFalse(known_libraries.entries(self.home)[-1]["opened"])

    def test_source_checkout_serve_is_registered_and_resume_does_not_promote(self):
        root, info = self.library("standalone")
        server = SimpleNamespace(admin_url="http://127.0.0.1:8786/", run=lambda: None)
        def run():
            return cli.main(["serve", "--data-dir", str(root), "--no-browser"])
        with (patch.object(cli, "app_home", return_value=self.home),
              patch.object(cli, "make_server", return_value=(server, SimpleNamespace(root=root), server.admin_url)),
              patch("assetlibrary.updates.Updater.schedule")):
            self.assertEqual(run(), 0)
            row = known_libraries.entries(self.home)[0]
            self.assertEqual((row["root"], row["instance_id"], row["source"], row["shared"]),
                             (str(root), info["instance_id"], "serve", False))
            self.assertEqual(cli.main(["serve", "--data-dir", str(root), "--no-browser"], resuming=True), 0)
            self.assertEqual(known_libraries.entries(self.home)[0]["last_used_ns"], row["last_used_ns"])
