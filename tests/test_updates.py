import contextlib
import hashlib
import io
import json
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from assetlibrary import updates
from assetlibrary.web import create_app


class UpdatesTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.updater = updates.Updater(self.home, current="1.6.2")
        self.root = self.home / "Library"
        self.app = create_app(self.root, updater=self.updater)
        self.client = self.app.test_client()
        self.headers = {"X-Library-Request":"1", "Host":"127.0.0.1"}

    def test_source_and_integrity(self):
        version = "1.7.0"
        filename = f"lancove-{version}-linux.tar.gz"
        content = b"dummy release bytes"
        asset = dict(name=filename, browser_download_url=f"{updates.REPOSITORY}/releases/download/v{version}/{filename}",
                     size=len(content), digest="sha256:"+hashlib.sha256(content).hexdigest())
        data = dict(tag_name="v"+version, body="Changes and impact", assets=[asset])
        with patch.object(updates,"fetch",side_effect=lambda url: io.BytesIO(json.dumps(data).encode())):
            result = updates.release_info("linux")
            self.assertEqual(result["version"], version)
            asset["browser_download_url"]="https://example.com/unrelated"
            with self.assertRaises(ValueError):
                updates.release_info("linux")
        with patch.object(updates,"fetch",return_value=io.BytesIO(b"x"*len(content))):
            with self.assertRaisesRegex(ValueError,"校验失败"):
                updates.download(result, self.home)

    def test_owner_and_preferences(self):
        post = lambda data: self.client.post("/api/updates",json=data,headers=self.headers)
        self.assertEqual(post({"action":"auto","enabled":False}).status_code,200)
        self.assertFalse(updates.Updater(self.home).auto)
        self.assertEqual(self.client.post("/api/updates",json={"action":"check"}).status_code,403)
        self.assertEqual(self.client.get("/api/updates",headers=self.headers,
                                        environ_base={"REMOTE_ADDR":"192.168.1.2"}).status_code,403)
        self.assertEqual(post({"action":"install","version":"9.0.0"}).status_code,409)
        with patch.object(updates,"release_info",return_value=dict(version="1.10.0",notes="impact")):
            post({"action":"check"})
            for _ in range(100):
                if self.updater.state != "checking": break
                time.sleep(.01)
        result = self.client.get("/api/updates",headers=self.headers).get_json()
        self.assertEqual((result["state"], result["notes"]), ("available","impact"))
        self.assertEqual(post({"action":"auto","enabled":True}).status_code,200)

    def test_rate_limited_feed_uses_official_tag_and_requires_a_unique_checksum(self):
        version = "1.8.4"
        name = f"LanCove-{version}-Windows-x64-Setup.exe"
        digest = hashlib.sha256(b"package").hexdigest()
        manifest = [f"{digest}  {name}\n".encode("ascii")]
        base = f"{updates.REPOSITORY}/releases"

        def simulate(url, method="GET"):
            if url == updates.FEED:
                raise HTTPError(url, 403, "rate limit exceeded", {"X-RateLimit-Remaining": "0"}, None)
            response = io.BytesIO()
            if url == f"{base}/latest":
                response.geturl = lambda: f"{base}/tag/v{version}"
            elif url == f"{base}/download/v{version}/SHA256SUMS.txt":
                response.write(b"".join(manifest))
                response.seek(0)
            elif url == f"{base}/download/v{version}/{name}":
                self.assertEqual(method, "HEAD")
                response.headers = {"Content-Length": "7"}
            else:
                self.assertIn(f"/v{version}/docs/release/{version}.md", url)
            return response

        with patch.object(updates, "fetch", side_effect=simulate):
            self.assertEqual(updates.release_info("win32"), dict(
                version=version, name=name, url=f"{base}/download/v{version}/{name}",
                digest=digest, size=7, notes="",
            ))
            manifest *= 2
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                updates.release_info("win32")

    def test_prepare_without_install_and_recheck_cached_bytes_before_handoff(self):
        data = b"test update package"
        release = dict(version="1.7.0", name="setup.exe", url="https://example.invalid/package",
                       size=len(data), digest=hashlib.sha256(data).hexdigest())
        self.updater.base = self.home
        (self.home / "AssetTeam.exe").write_bytes(b"previous program")
        self.updater.finish = self.fail
        self.updater.release = release
        self.updater.state = "available"
        def wait_until_idle():
            for _ in range(300):
                if self.updater.state not in ("downloading", "installing"):
                    return
                time.sleep(.01)
            self.fail("Updater thread did not finish")
        request = dict(action="download", version=release["version"])
        with patch.object(updates, "fetch", side_effect=OSError("offline")):
            self.assertEqual(self.client.post("/api/updates", headers=self.headers, json=request).status_code, 200)
            wait_until_idle()
            self.assertEqual(self.updater.state, "error")
            self.assertFalse(self.updater.status()["package_ready"])
        with patch.object(updates, "fetch", return_value=io.BytesIO(data)) as fetch:
            self.assertEqual(self.client.post("/api/updates", headers=self.headers, json=request).status_code, 200)
            wait_until_idle()
            self.assertTrue(self.updater.status()["package_ready"])
            self.assertEqual(self.updater.phase, "downloaded")
            self.assertFalse(self.updater.draining)
            self.assertFalse(self.updater.receipt_path.exists())
            self.assertEqual(self.client.get("/api/v1/info",headers=self.headers).status_code,200)
            self.updater.prepare_package(release["version"])
            cache = Path(self.updater.package_folder.name) / release["name"]
            cache.write_bytes(b"x" * len(data))
            with patch.object(self.updater, "require_ready"):
                self.updater.install(release["version"], self.root)
                wait_until_idle()
            self.assertIn("校验失败", self.updater.message)
            self.assertFalse(self.updater.status()["package_ready"])
            self.assertFalse(self.updater.draining)
            self.assertFalse(self.updater.receipt_path.exists())
            fetch.assert_called_once_with(release["url"])

    def test_open_desktop_settings_is_only_a_local_owner_action(self):
        opened = []
        self.updater.open_settings = lambda: opened.append(True)
        info = self.client.get("/api/v1/info",headers=self.headers).get_json()
        self.assertTrue(info["desktop_settings"])
        self.assertEqual(info["library_name"],self.root.name)
        path = "/api/v1/desktop/settings"
        self.assertEqual(self.client.post(path,json={},headers=self.headers).status_code,200)
        self.assertEqual(self.client.post(path,json={},headers=self.headers,environ_base={"REMOTE_ADDR":"192.168.1.2"}).status_code,403)
        self.assertEqual(self.client.post(path,json={},headers=dict(self.headers,Origin="https://example.org")).status_code,403)
        self.assertEqual(len(opened),1)

    def test_snapshot_preserves_private_records_and_objects(self):
        with contextlib.closing(sqlite3.connect(self.root / "library.sqlite3")) as db:
            original = list(db.iterdump())
        (self.home / "desktop.json").write_text('{"port":18888}')
        out = self.home / "before"
        out.mkdir()
        updates.snapshot(self.root,self.home,out)
        with contextlib.closing(sqlite3.connect(out / "library.sqlite3")) as copy:
            self.assertEqual(original, list(copy.iterdump()))
        self.assertEqual((out / "desktop.json").read_text(), '{"port":18888}')

    def test_automatic_check_requests_one_release_and_waits_for_confirmation(self):
        checked = threading.Event()
        def available(_):
            checked.set()
            return dict(version="1.7.0", notes="使用影响")
        with patch.object(updates, "release_info", side_effect=available) as feed:
            self.updater.schedule()
            try:
                self.assertTrue(checked.wait(12))
                for _ in range(100):
                    if self.updater.state == "available":
                        break
                    time.sleep(.01)
                self.assertEqual(self.updater.state, "available")
                self.assertEqual(feed.call_count, 1)
                self.assertFalse((self.home / "updates").exists())
            finally:
                self.updater.stop.set()

    def test_upgrade_checks_original_library_and_recovers_without_overwriting(self):
        from assetlibrary import update_recovery
        from assetlibrary.library import Library
        lib=self.app.extensions["library"]
        res=self.client.post("/api/v1/assets",headers=self.headers,data={"meta":json.dumps({"name":"原始工程"}),
            "files":(io.BytesIO(b"original project"),"project.txt")}).json
        folder=self.home/"updates"/"checkpoint"
        folder.mkdir(parents=True)
        updates.snapshot(self.root,self.home,folder)
        old=self.updater
        old.bind_library(self.root,"127.0.0.1",18900,False,False)
        before={"from":"1.6.1","to":old.current,"root":str(self.root),"launch":old.launch,
                "identity":update_recovery.identity(self.root),"checkpoint":str(folder),"status":"pending"}
        update_recovery.atomic_json(folder/"checkpoint.json",before)
        update_recovery.atomic_json(old.receipt_path,before)
        restarted=updates.Updater(self.home,current=old.current)
        restarted.bind_library(self.root,"127.0.0.1",18900,False,False)
        restarted.verify_restart(self.root,18901)
        self.assertTrue(restarted.status()["recovery"])
        gated=create_app(self.root,updater=restarted).test_client()
        self.assertEqual(gated.post("/api/v1/assets",headers=self.headers,json={}).status_code,503)
        self.assertEqual(gated.get("/api/updates",headers=self.headers).json["state"],"error")
        # Missing index rows must be detected even when the original file remains on disk.
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM files WHERE version=?",(res["version"],))
        restarted.verify_restart(self.root,18900)
        self.assertIn("附件",restarted.message)
        target=update_recovery.recover(folder)
        copy=Library(target)
        self.assertNotEqual(update_recovery.identity(target)["instance_id"],before["identity"]["instance_id"])
        with copy.connect() as db:
            row=db.execute("SELECT digest FROM files WHERE version=?",(res["version"],)).fetchone()
            self.assertEqual(copy.path(row[0]).read_bytes(),b"original project")
        with lib.connect() as db:
            self.assertIsNone(db.execute("SELECT 1 FROM files WHERE version=?",(res["version"],)).fetchone())

    def test_offline_retry_and_rejected_package_leave_service_open(self):
        with patch.object(updates, "release_info", side_effect=OSError("offline")):
            self.updater.check()
            for _ in range(100):
                if self.updater.state == "error":
                    break
                time.sleep(.01)
            self.assertIn("offline", self.updater.message)
        self.updater.base = self.home
        (self.home / "AssetTeam.exe").write_bytes(b"installed test program")
        self.updater.finish = lambda: self.fail("Unexpected restart")
        self.updater.state = "available"
        self.updater.release = dict(version="1.7.0", name="qa", url="test", digest="0"*64, size=3)
        with patch.object(updates,"fetch", return_value=io.BytesIO(b"bad")):
            self.updater.install("1.7.0", self.root)
            for _ in range(100):
                if self.updater.state == "error":
                    break
                time.sleep(.01)
            self.assertIn("校验失败", self.updater.message)
            self.assertFalse(self.updater.draining)
            self.assertFalse((self.home / "last-update.json").exists())
            self.assertEqual(self.client.get("/api/v1/info",headers=self.headers).status_code,200)
