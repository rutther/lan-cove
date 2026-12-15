"""Stable release and same-version upgrade tests. No installer is started."""

import hashlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from assetlibrary import updates


class BuildUpdateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.name = "LanCove-1.8.7-Windows-x64-Setup.exe"
        self.base = updates.REPOSITORY + "/releases/download/v1.8.7/"
        self.content = b"sample-setup"
        self.digest = hashlib.sha256(self.content).hexdigest()
        self.manifest = dict(
            format="lancove.build/1",
            version="1.8.7",
            revision="R2",
            build=3,
            commit="c" * 40,
            packages={self.name: self.digest},
        )

    def feed(self, url, method="GET"):
        manifest = json.dumps(self.manifest).encode()
        files = {updates.BUILD_FILE: manifest, self.name: self.content}
        if url == updates.FEED:
            assets = [
                dict(
                    name=name,
                    browser_download_url=self.base + name,
                    digest="sha256:" + hashlib.sha256(data).hexdigest(),
                    size=len(data),
                )
                for name, data in files.items()
            ]
            return io.BytesIO(
                json.dumps(dict(tag_name="v1.8.7", assets=assets)).encode()
            )
        if url.endswith("releases/latest"):
            page = io.BytesIO()
            page.geturl = lambda: updates.REPOSITORY + "/releases/tag/v1.8.7"
            return page
        if url == self.base + "SHA256SUMS.txt":
            return io.BytesIO(
                "".join(
                    hashlib.sha256(data).hexdigest() + "  " + name + "\n"
                    for name, data in files.items()
                ).encode()
            )
        if url.startswith(self.base):
            data = files[url[len(self.base) :]]
            response = io.BytesIO(data)
            response.headers = {"Content-Length": str(len(data))}
            return response
        raise OSError("optional notes not present")

    def wait(self, obj):
        until = time.monotonic() + 3
        while (
            obj.status()["state"] in ("checking", "downloading")
            and time.monotonic() < until
        ):
            time.sleep(0.01)
        return obj.status()

    def test_same_version_and_new_product(self):
        with (
            patch.object(updates, "fetch", self.feed),
            patch.object(updates.sys, "platform", "win32"),
        ):
            for version, build, state in [
                ("1.8.6", 91, "available"),
                ("1.8.7", 2, "available"),
                ("1.8.7", 3, "current"),
                ("1.8.7", 4, "current"),
                ("1.8.8", 1, "current"),
            ]:
                updater = updates.Updater(self.home, version, build)
                updater.check()
                info = self.wait(updater)
                self.assertEqual(info["state"], state, info["message"])
                self.assertEqual(info["latest_build"], 3)
                self.assertEqual(info["latest_label"], "1.8.7 R2 · #3")
            self.assertEqual(updates.published_release("win32")["build"], 3)

    def test_check_then_download_requires_the_confirmed_digest(self):
        u = updates.Updater(self.home, "1.8.7", 2)
        u.base, u.finish = self.home, self.fail
        with (
            patch.object(updates, "fetch", self.feed),
            patch.object(updates.sys, "platform", "win32"),
        ):
            u.check()
            self.assertEqual(self.wait(u)["state"], "available")
            for invalid in (None, "0" * 64):
                with self.assertRaises(ValueError):
                    u.prepare_package("1.8.7", invalid)
                with self.assertRaises(ValueError):
                    u.install("1.8.7", self.home, digest=invalid)
            u.prepare_package("1.8.7", self.digest)
            self.assertTrue(self.wait(u)["package_ready"])
            u.package_folder.cleanup()
            u.build = 3
            with self.assertRaises(ValueError):
                u.validate_target("1.8.7", self.digest)

    def test_invalid_metadata_fails_closed(self):
        with patch.object(updates, "fetch", self.feed):
            original = self.manifest.copy()
            for key, value in [
                ("build", True),
                ("build", -1),
                ("build", 65536),
                ("commit", "x"),
                ("revision", "preview"),
                ("version", "1.8.8"),
                ("packages", {}),
            ]:
                self.manifest = dict(original, **{key: value})
                with self.assertRaises(ValueError):
                    updates.release_info("win32")
            with self.assertRaises(ValueError):
                updates.with_build({"url": self.base + self.name}, "0" * 64)

    def test_receipt_must_match_executing_build(self):
        u = updates.Updater(self.home, "1.8.7", 3)
        self.assertTrue(u.matches_install({"to": "1.8.7"}))
        self.assertFalse(u.matches_install(dict(to="1.8.7", to_build=4)))
        self.assertFalse(
            u.matches_install(dict(to="1.8.7", to_build=3, to_commit="a" * 40))
        )
        self.assertTrue(
            u.matches_install(dict(to="1.8.7", to_build=3, to_commit=updates.COMMIT))
        )
