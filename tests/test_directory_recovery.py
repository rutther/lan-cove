"""Recover directory registrations using only disposable profile and install folders."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from assetlibrary import directory_history, known_libraries


class DirectoryRecoveryTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.home = root / "user"
        self.project = root / "other-disk" / "project"
        self.project.mkdir(parents=True)
        self.original = self.project / "scene.json"
        self.original.write_bytes(b"original scene")
        self.identity = {"name": "Project", "library_id": "shared", "instance_id": "original"}
        self.primary = self.home / directory_history.FILE
        self.mirror = root / "installation" / directory_history.FILE
        self.patch = patch.object(directory_history, "destinations", return_value=[self.primary, self.mirror])
        self.patch.start()
        self.addCleanup(self.patch.stop)
        known_libraries.remember(self.home, self.project, self.identity)
        self.db = self.home / "library-history.sqlite3"

    def test_each_copy_recovers_independently_and_preserves_recency(self):
        saved = known_libraries.entries(self.home)
        for missing in (self.primary, self.mirror):
            self.db.unlink()
            missing.unlink()
            self.assertEqual(known_libraries.entries(self.home), saved)
            self.assertEqual(self.primary.read_bytes(), self.mirror.read_bytes())

    def test_corrupt_sqlite_and_truncated_main_recovered_from_install_copy(self):
        self.db.write_bytes(b"damaged sqlite")
        self.primary.write_bytes(b'{"')
        recovered, = known_libraries.entries(self.home)
        self.assertEqual(recovered["instance_id"], "original")
        self.assertTrue(list(self.home.glob("history-damaged-*/library-history.sqlite3")))
        self.assertEqual(self.primary.read_bytes(), self.mirror.read_bytes())

    def test_old_copy_and_legacy_bookmark_do_not_revive_removed_project(self):
        stale = self.primary.read_bytes()
        (self.home / "desktop.json").write_text(json.dumps(dict(self.identity, root=str(self.project))), encoding="utf8")
        known_libraries.forget(self.home, self.project)
        self.db.unlink()
        self.primary.write_bytes(stale)
        self.assertEqual(known_libraries.entries(self.home), [])
        known_libraries.remember(self.home, self.project, self.identity, opened=False)
        self.assertEqual(known_libraries.entries(self.home), [])
        self.assertEqual(self.original.read_bytes(), b"original scene")
        known_libraries.remember(self.home, self.project, self.identity, opened=False, reinstate=True)
        self.assertEqual(len(known_libraries.entries(self.home)), 1)

    def test_relocation_removes_old_entry_in_same_transaction(self):
        new = self.project.with_name("renamed")
        self.project.rename(new)
        known_libraries.remember(self.home, new, self.identity, opened=False, replaces=self.project)
        self.db.unlink()
        self.assertEqual([r["root"] for r in known_libraries.entries(self.home)], [str(new.resolve())])
        self.assertEqual((new / "scene.json").read_bytes(), b"original scene")

    @unittest.skipUnless(os.name == "nt", "Windows directory aliases")
    def test_existing_short_name_bookmark_cannot_override_explicit_removal(self):
        short = str(self.project.parent / "PROJEC~1")
        short_key = os.path.normcase(short)
        from contextlib import closing
        import sqlite3
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("""INSERT INTO libraries SELECT ?,?,name,library_id,instance_id,last_used_ns,
                          source,network,native FROM libraries WHERE key=?""",
                       (short_key, short, os.path.normcase(str(self.project.resolve()))))
        expand = known_libraries._canonical_root
        def expand_old(path):
            return str(self.project.resolve()) if str(path) == short else expand(path)
        with patch.object(known_libraries, "_canonical_root", side_effect=expand_old):
            known_libraries.forget(self.home, self.project)
            self.assertEqual(known_libraries.entries(self.home), [])
            self.db.unlink()
            self.assertEqual(known_libraries.entries(self.home), [])

    def test_future_manifest_is_preserved(self):
        future = b'{"format":"lancove.directory-history/2"}'
        self.primary.write_bytes(future)
        self.assertEqual(len(known_libraries.entries(self.home)), 1)
        self.assertEqual(self.primary.read_bytes(), future)

    @unittest.skipUnless(os.name == "nt", "Windows directory names")
    def test_read_published_format_fixture_without_adding_removed_folder(self):
        self.primary.unlink()
        self.db.unlink()
        fixture = Path(__file__).parent / "fixtures" / "1.8.6" / directory_history.FILE
        self.mirror.write_bytes(fixture.read_bytes())
        row, = known_libraries.entries(self.home)
        self.assertEqual((row["root"], row["instance_id"]), (r"G:\Projects\Bottling", "example-instance-1"))
        records = json.loads(self.primary.read_bytes())["records"]
        self.assertEqual({r["name"]:r["removed"] for r in records}, {"Bottling":False, "Archive":True})
