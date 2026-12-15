"""Regression coverage for summaries and saved identity checks without a real installation."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

from assetlibrary import known_libraries, local_catalogs, production, work_index
from assetlibrary.desktop_service import read_identity
from assetlibrary.library import Library, Problem


class DirectoryRevisionTests(TestCase):
    def test_paging_with_repeated_ids_and_offline_directory(self):
        with TemporaryDirectory() as root:
            base = Path(root)
            desktop = SimpleNamespace(preferences=base / "prefs" / "desktop.json")
            a, b = Library(base / "A"), Library(base / "B")
            for lib in (a, b):
                with lib.connect(write=True) as db:
                    db.execute("insert into projects values('p','product','')")
                    for i in range(25):
                        work = production.create_work(
                            db, dict(name=f"Demo {i}", project_id="p")
                        )
                        db.execute(
                            "update works set id=? where id=?",
                            (f"w-{i:02}", work["id"]),
                        )
                known_libraries.remember(
                    desktop.preferences.parent, lib.root, read_identity(lib.root)
                )
            items = []
            args = {}
            for length in (24, 24, 2):
                page = work_index.page(a, desktop, args)
                self.assertEqual(len(page["items"]), length)
                items.extend((row["source"], row["id"]) for row in page["items"])
                args["cursor"] = page["next_cursor"]
            self.assertIsNone(args["cursor"])
            self.assertEqual(len(set(items)), 50)
            key = local_catalogs.catalog_key(a.root)
            result = work_index.page(a, desktop, dict(source=key, q="demo 24"))
            self.assertEqual(
                [(x["source"], x["id"]) for x in result["items"]], [(key, "w-24")]
            )
            saved = known_libraries.entries(desktop.preferences.parent)[0]
            with (
                self.assertRaises(Problem),
                local_catalogs.saved_index(dict(saved, instance_id="wrong")),
            ):
                self.fail("should not open a replacement directory")
            b.root.rename(base / "offline")
            result = work_index.page(a, desktop, dict(q="demo 24"))
            self.assertEqual([x["source"] for x in result["items"]], [key])
            self.assertEqual(
                sum(bool(d.get("offline")) for d in result["directories"]), 1
            )
