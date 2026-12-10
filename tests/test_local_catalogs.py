import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

from unittest.mock import patch

from assetlibrary import known_libraries, maintenance
from assetlibrary.backup import backup_file, restore
from assetlibrary.desktop_service import DesktopService, read_identity, startup_library
from assetlibrary.library import Library


class LocalCatalogTest(unittest.TestCase):
    def test_secondary_restore_retry_and_move_keep_default_and_update_registry(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            profile = root / "profile"
            source = Library(root / "secondary")
            default = Library(root / "default")
            for lib in (source, default):
                known_libraries.remember(profile, lib.root, read_identity(lib.root))
            prefs = profile / "desktop.json"
            prefs.write_text(json.dumps(dict(read_identity(default.root), root=str(default.root))), "utf8")
            original = prefs.read_bytes()
            archive = root / "backup.zip"
            backup_file(source, archive)
            restored = root / "restored"
            with source.connect(write=True) as db:
                job = maintenance.preflight(source, db, dict(type="restore", archive=str(archive),
                                                           target=str(restored)), "lead")
            with patch.object(known_libraries, "remember", side_effect=OSError("busy")):
                maintenance.execute(source, job["id"], home=profile)
            first_identity = read_identity(restored)
            maintenance.execute(source, job["id"], home=profile)
            with source.connect() as db:
                self.assertEqual(maintenance.describe(db, job["id"])["state"], "committed")
            self.assertEqual(first_identity, read_identity(restored))
            self.assertNotEqual(first_identity["instance_id"], read_identity(source.root)["instance_id"])
            moved = root / "moved"
            with source.connect(write=True) as db:
                job = maintenance.preflight(source, db, dict(type="migrate", target=str(moved)), "lead")
            maintenance.execute(source, job["id"], home=profile)
            with source.connect() as db:
                self.assertEqual(maintenance.describe(db, job["id"])["state"], "committed")
            self.assertEqual({r["root"] for r in known_libraries.entries(profile)},
                             {str(default.root), str(restored), str(moved)})
            self.assertEqual(prefs.read_bytes(), original)
            self.assertEqual(startup_library(profile)[0], default.root)
            default.root.rename(root / "disconnected")
            self.assertIn(startup_library(profile)[0], (restored, moved))
            self.assertFalse(default.root.exists())

    def test_frozen_186_scene_and_pinned_model_open_from_separate_directory(self):
        fixture = Path(__file__).parent / "fixtures" / "1.8.6"
        archive = fixture / "assembly-1.8.6.zip"
        saved = json.loads((fixture / "assembly.json").read_text("utf8"))
        self.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(), saved["archive_sha256"])
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            home = root / "profile"
            restored = restore(archive, root / "assembly")
            known_libraries.remember(home, restored, read_identity(restored), opened=False)
            service = DesktopService(home / "desktop.json")
            service.activate(root / "default", False, "127.0.0.1", preferred_port=0)
            try:
                http = build_opener(ProxyHandler({}))
                def read(url):
                    with http.open(url, timeout=5) as response:
                        return response.read()
                home_url = service.server.admin_url + "api/v1/"
                listing = json.loads(read(home_url + "desktop/directories?items=scenes"))["directories"]
                directory = next(row for row in listing if row["root"] == str(restored))
                scene, = directory["items"]
                self.assertEqual((directory["asset_count"], directory["scene_count"]), (2, 1))
                self.assertEqual((scene["id"], scene["version"], scene["folder_id"]),
                                 (saved["scene"], saved["scene_version"], saved["folder"]))
                addr = json.loads(read(Request(home_url + "desktop/directories/" + directory["key"] + "/open",
                                      data=b"{}", headers={"Content-Type":"application/json","X-Library-Request":"1"})))
                api = addr["url"] + "api/v1/"
                manifest = read(api + "versions/" + scene["version"] + "/files/0")
                self.assertEqual(hashlib.sha256(manifest).hexdigest(), saved["scene_sha256"])
                part, = json.loads(manifest)["instances"]
                self.assertEqual((part["asset"], part["version"]), (saved["model"], saved["model_version"]))
                model = read(api + "versions/" + part["version"] + "/files/" + str(part["ordinal"]))
                self.assertEqual(hashlib.sha256(model).hexdigest(), saved["model_sha256"])
                self.assertEqual(service.lib.root, root / "default")
            finally:
                service.close()

    def test_owner_sees_both_folders_across_restart_and_remote_sees_only_shared_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp).resolve()
            prefs = base / "profile" / "desktop.json"
            project = Library(base / "project")
            with project.connect(write=True) as db:
                scene = project.add_asset(db, {"name": "Assembly", "category": "模型"})
                db.execute("UPDATE media SET kind='scene' WHERE asset=?", (scene,))
            known_libraries.remember(prefs.parent, project.root, read_identity(project.root))
            http = build_opener(ProxyHandler({}))

            def get(url):
                with http.open(url, timeout=5) as response:
                    return json.load(response)

            for _ in range(2):
                service = DesktopService(prefs)
                service.activate(base / "shared", True, "127.0.0.1", preferred_port=0, lan_browse=True)
                try:
                    home = service.server.admin_url + "api/v1/"
                    visitor = service.url + "api/v1/"
                    listing = get(home + "desktop/directories?items=scenes")["directories"]
                    other = next(item for item in listing if item["name"] == "project")
                    item, = other["items"]
                    self.assertEqual((item["id"], item["name"], item["folder_id"], item["kind"]),
                                     (scene, "Assembly", None, "scene"))
                    self.assertEqual((other["asset_count"], other["scene_count"]), (1, 1))
                    self.assertFalse(get(visitor + "info")["local_directories"])
                    with self.assertRaises(HTTPError) as denied:
                        get(visitor + "desktop/directories")
                    self.assertEqual(denied.exception.code, 403)
                    open_path = "desktop/directories/" + other["key"] + "/open"
                    def open_folder(address):
                        req = Request(address + open_path, data=b"{}", headers={"X-Library-Request":"1", "Content-Type":"application/json"})
                        return get(req)["url"]
                    with self.assertRaises(HTTPError):
                        open_folder(visitor)
                    local = open_folder(home)
                    self.assertEqual(open_folder(home), local)
                    self.assertEqual(get(local + "api/v1/assets/" + scene)["name"], "Assembly")
                    self.assertEqual(get(visitor + "info")["counts"].get("scene",0), 0)
                    self.assertEqual(Path(json.loads(prefs.read_text("utf8"))["root"]), base / "shared")
                    self.assertTrue(local.startswith("http://127.0.0.1:"))
                finally:
                    service.close()
                with self.assertRaises(OSError):
                    get(local + "api/v1/info")
