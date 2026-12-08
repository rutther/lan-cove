import ctypes
import json
import os
from pathlib import Path
import tempfile
import unittest

from assetlibrary import update_recovery, updates
from assetlibrary.web import create_app


class LegacyReceiptPathTest(unittest.TestCase):
    def test_tray_and_server_resume_the_original_directory_through_an_old_alias(self):
        with tempfile.TemporaryDirectory(prefix="lancove legacy update ") as temp:
            home = Path(temp)
            root = home / "Original Library"
            create_app(root)
            alias = root / ".." / root.name
            if os.name == "nt":
                # CI on Windows stores TEMP with an 8.3 username (RUNNER~1).
                short = ctypes.create_unicode_buffer(32768)
                length = ctypes.windll.kernel32.GetShortPathNameW(str(root), short, len(short))
                if 0 < length < len(short) and Path(short.value) != root:
                    alias = Path(short.value)
            self.assertNotEqual(alias, root)
            self.assertTrue(alias.samefile(root))
            for desktop in (False, True):
                with self.subTest(desktop=desktop):
                    updater = updates.Updater(home, current="1.8.4")
                    updater.base = home / "Program Files"
                    updater.desktop = desktop
                    updater.bind_library(root, "127.0.0.1", 18786, False, False)
                    checkpoint = home / "updates" / str(desktop)
                    checkpoint.mkdir(parents=True)
                    updates.snapshot(root, home, checkpoint)
                    record = {"root": str(alias), "launch": updater.launch, "from": "1.8.3",
                              "to": "1.8.4", "status": "pending", "checkpoint": str(checkpoint),
                              "identity": update_recovery.identity(root)}
                    update_recovery.atomic_json(checkpoint / "checkpoint.json", record)
                    update_recovery.atomic_json(updater.receipt_path, record)
                    updater.bind_library(root, "127.0.0.1", 18786, False, False)
                    updater.verify_restart(root, 18786)
                    self.assertEqual(json.loads(updater.receipt_path.read_text("utf8"))["status"],
                                     "verified", updater.message)
                    # Even a matching identity on a copied database must not authorize a new path.
                    record["root"] = str(home)
                    update_recovery.atomic_json(updater.receipt_path, record)
                    with self.assertRaisesRegex(ValueError, "请选择更新前的资料库"):
                        updater.bind_library(root, "127.0.0.1", 18786, False, False)
