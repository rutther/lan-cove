import hashlib
import json
import sqlite3
import tempfile
from contextlib import closing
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

    def test_guest_can_read_pre_identity_files_without_modifying_the_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            home = root / "profile"
            legacy = home / "Example-0.1.0"
            data = b"legacy file"
            digest = hashlib.sha256(data).hexdigest()
            original = legacy / "objects" / digest[:2] / digest
            original.parent.mkdir(parents=True)
            original.write_bytes(data)
            index = legacy / "library.sqlite3"
            with closing(sqlite3.connect(index)) as db:
                db.executescript("""
                    CREATE TABLE assets(id TEXT PRIMARY KEY,name TEXT,category TEXT,owner TEXT,description TEXT,created TEXT);
                    CREATE TABLE versions(id TEXT PRIMARY KEY,asset TEXT,num INTEGER,filename TEXT,digest TEXT,size INTEGER);
                    INSERT INTO assets VALUES ('old','Original','文档','lead','','2020-01-01');
                """)
                db.execute("INSERT INTO versions VALUES ('old-v','old',1,'readme.txt',?,?)", (digest,len(data)))
                db.commit()
            before = index.read_bytes()
            service = DesktopService(home / "desktop.json")
            service.activate(root / "primary", True, "127.0.0.1", preferred_port=0, lan_browse=True)
            try:
                known_libraries.share_directories(home, service.identity["instance_id"], True)
                http = build_opener(ProxyHandler({}))
                def get(path):
                    with http.open(service.url+"api/v1/"+path, timeout=5) as response:
                        return response.read()
                rows = json.loads(get("shared-directories?items=assets"))["directories"]
                item, = next(d for d in rows if d["name"]==legacy.name)["items"]
                detail = json.loads(get("assets/"+item["id"]))
                self.assertEqual(detail["versions"][0]["id"], item["version"])
                self.assertEqual(get("versions/"+item["version"]+"/files/0"), data)
                self.assertEqual(index.read_bytes(), before)
            finally:
                service.close()

    def test_guest_directory_sharing_is_opt_in_read_only_and_revocable(self):
        fixture = Path(__file__).parent / "fixtures" / "1.8.6"
        expected = json.loads((fixture / "assembly.json").read_text("utf8"))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            home = root / "profile"
            source = restore(fixture / "assembly-1.8.6.zip", root / "assembly")
            known_libraries.remember(home, source, read_identity(source))
            http = build_opener(ProxyHandler({}))

            def read(url, data=None):
                headers = {"X-Library-Request":"1", "Content-Type":"application/json"}
                body = json.dumps(data).encode() if data is not None else None
                with http.open(Request(url, data=body, headers=headers), timeout=5) as res:
                    return res.read()

            def denied(url, data=None):
                with self.assertRaises(HTTPError) as error:
                    read(url, data)
                self.assertIn(error.exception.code, (401,403,404,409))

            for first in (True, False):
                service = DesktopService(home / "desktop.json")
                service.activate(root / "primary", True, "127.0.0.1", preferred_port=0, lan_browse=True)
                try:
                    owner = service.server.admin_url + "api/access/policy"
                    guest = service.url + "api/v1/"
                    url = guest + "shared-directories?items=scenes"
                    if first:
                        denied(url)
                        denied(service.url + "api/access/policy", {"required":False, "share_directories":True})
                        read(owner, {"required":False, "share_directories":True})
                    self.assertIn("shared_directories", json.loads(read(guest+"info"))["features"])
                    denied(guest+"desktop/directories")
                    rows = json.loads(read(url))["directories"]
                    self.assertEqual(len(rows), 2)
                    self.assertTrue(all("root" not in row for row in rows))
                    project = next(row for row in rows if row["scene_count"])
                    scene, = project["items"]
                    item_url = guest+"assets/"+scene["id"]
                    asset = json.loads(read(item_url))
                    self.assertEqual(asset["versions"][0]["id"], scene["version"])
                    denied(item_url, {})
                    version = guest+"versions/"+scene["version"]
                    manifest = read(version+"/files/0")
                    self.assertEqual(hashlib.sha256(manifest).hexdigest(), expected["scene_sha256"])
                    part, = json.loads(manifest)["instances"]
                    model_url = guest+"versions/"+project["key"]+"~"+part["version"]+"/files/"+str(part["ordinal"])
                    self.assertEqual(hashlib.sha256(read(model_url)).hexdigest(), expected["model_sha256"])
                    self.assertEqual(json.loads(read(version+"/scene-package?check=1"))["models"], 1)
                    if not first:
                        read(owner, {"required":False, "share_directories":False})
                        denied(model_url)
                        denied(url)
                        read(owner, {"required":False, "share_directories":True})
                        with Library(source).connect(write=True) as db:
                            db.execute("UPDATE access_settings SET require_key=1")
                        denied(item_url)
                        self.assertEqual(len(json.loads(read(url))["directories"]), 1)
                        known_libraries.forget(home, source)
                        denied(model_url)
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
