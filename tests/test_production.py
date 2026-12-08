import io
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from assetlibrary.backup import backup_file, restore
from assetlibrary.desktop import check_remembered
from assetlibrary.web import create_app


class ProductionTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.root = self.home / "作品主库"
        self.app = create_app(self.root)
        self.client = self.app.test_client()
        self.headers = {"X-Library-Request":"1"}
        self.project = self.client.post("/api/projects",json={"name":"第一季"},headers=self.headers).json["id"]

    def send(self, method, path, data, code=200, key=None):
        headers = self.headers.copy()
        if key:
            headers["Idempotency-Key"] = key
        response = self.client.open("/api/v2"+path,method=method,json=data,headers=headers)
        self.assertEqual(response.status_code,code,response.get_data(as_text=True))
        return response.json

    def test_backup_preflight_blocks_insufficient_space_without_creating_output(self):
        from collections import namedtuple
        target = self.home / "backup.zip"
        usage = namedtuple("Usage", ["total", "used", "free"])(1000, 1000, 0)
        with patch("assetlibrary.storage.shutil.disk_usage", return_value=usage):
            response = self.send("POST", "/operations", {"type":"backup", "target":str(target)}, 507)
        self.assertEqual(response["code"], "SPACE_INSUFFICIENT")
        self.assertFalse(target.exists())
        with self.app.extensions["library"].connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM maintenance_jobs").fetchone()[0], 0)

    def test_identity_reconnect_and_recovery(self):
        info = self.client.get("/api/v2/info").json
        check_remembered(self.root,info)
        renamed = self.home/"offline"
        self.root.rename(renamed)
        with self.assertRaises(ValueError):
            check_remembered(self.root,info)
        other = create_app(self.root)
        with self.assertRaises(ValueError):
            check_remembered(self.root,info)
        check_remembered(renamed,info)
        lib = create_app(renamed).extensions["library"]
        backup_file(lib,self.home/"copy.zip")
        copy = restore(self.home/"copy.zip",self.home/"copy")
        identity = create_app(copy).test_client().get("/api/v2/info").json
        self.assertEqual(identity["library_id"],info["library_id"])
        self.assertNotEqual(identity["instance_id"],info["instance_id"])
        wrong = other.test_client().get("/api/v2/works",headers={"X-Library-ID":info["library_id"]})
        self.assertEqual(wrong.json["code"],"WRONG_LIBRARY")

    def test_work_identity_order_and_retries(self):
        payload = {"project_id":self.project,"name":"卷尺"}
        work = self.send("POST","/works",payload,201,"create")
        self.assertEqual(work,self.send("POST","/works",payload,201,"create"))
        self.send("POST","/works",dict(payload,name="其他"),409,"create")
        other = self.send("POST","/works",payload,201)
        self.assertNotEqual(work["id"],other["id"])
        path = "/works/"+work["id"]+"/shots"
        first = self.send("POST",path,{"name":"挂板","expected_rev":1},201)
        second = self.send("POST",path,{"name":"顶墙","position":0,"expected_rev":2},201)
        result = self.send("PATCH",path+"/"+first["id"],{"name":"尺钩","position":0,"expected_rev":3})
        self.assertEqual([s["id"] for s in result["work"]["shots"]],[first["id"],second["id"]])
        self.send("PATCH",path+"/"+first["id"],{"name":"过期","expected_rev":3},409)
        self.assertEqual(self.client.get("/api/v2"+path).json["items"][0]["name"],"尺钩")

