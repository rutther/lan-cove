import io
import json
import re
import tempfile
import unittest

from assetlibrary import team
from assetlibrary.web import create_app


class CatalogContractTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.app = create_app(temporary.name, shared=True)
        self.owner = self.app.test_client()
        self.viewer = self.app.test_client()
        self.headers = {"X-Library-Request": "1"}
        self.spec = self.viewer.get("/api/v1/openapi.json").json

    def test_every_route_and_example_is_visible_to_the_manual(self):
        routes = set()
        for rule in self.app.url_map.iter_rules():
            if rule.rule.startswith("/api/v1/"):
                path = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule[7:]).replace("{key}", "{id}")
                routes.update((method.lower(), path) for method in rule.methods - {"HEAD", "OPTIONS"})
        self.assertEqual(routes, {(method, path) for path, methods in self.spec["paths"].items() for method in methods})
        for method, path in routes:
            with self.subTest(method=method, path=path):
                op = self.spec["paths"][path][method]
                for field in ("summary","x-summary-en","x-access-zh","x-access-en"):
                    self.assertTrue(op[field])
                for block in [*op["responses"].values(), *([op["requestBody"]] if "requestBody" in op else [])]:
                    self.assertTrue(block["description"])
                    self.assertTrue(block["x-description-en"])
                    for media, record in block.get("content", {}).items():
                        if media in ("application/json","multipart/form-data","text/plain"):
                            self.assertIn("example", record)
                self.assertIn("X-Request-ID", op["responses"]["default"]["headers"])

    def test_owner_and_folder_session_examples_match_real_fields(self):
        with self.app.extensions["library"].connect(write=True) as db:
            token = team.issue(db, "lead")
        self.owner.post("/api/session/exchange", json={"token":token}, headers=self.headers)
        folder = self.owner.post("/api/v1/folders", json={"name":"Studio"}, headers=self.headers).json["id"]
        key = self.owner.post("/api/access/keys", headers=self.headers, json={"name":"Fixture viewer","unit":"hour",
            "duration":1,"all_folders":False,"folders":[folder],"can_manage":False,"can_download":False,
            "can_create":False,"can_upload":False,"can_group":False}).json
        self.viewer.post("/api/access/login", json={"code":key["code"]}, headers=self.headers)
        schema = self.spec["components"]["schemas"]["Info"]
        for client, example in zip([self.owner,self.viewer],schema["examples"]):
            live = client.get("/api/v1/info").json
            self.assertEqual(set(live),set(schema["properties"]))
            self.assertEqual(set(live),set(example))
            flags = [k for k in live if k.startswith("can_")] + ["restricted_folders","access_key"]
            self.assertEqual({k:live[k] for k in flags},{k:example[k] for k in flags})
            self.assertEqual(set(live["folders"][0]),set(example["folders"][0]))
        upload = self.owner.post("/api/v1/assets", headers=self.headers, data={
            "meta":json.dumps({"name":"Studio notes","folder":folder,"tags":["studio"]}),
            "files":(io.BytesIO(b"demo\n"),"notes.txt")})
        self.assertEqual(upload.status_code,201)
        item = upload.json
        expected = self.spec["paths"]["/assets/{id}"]["get"]["responses"]["200"]["content"]["application/json"]["example"]
        self.assertEqual(set(item),set(expected))
        file = item["versions"][0]["files"][0]
        self.assertEqual(file["digest"], expected["versions"][0]["files"][0]["digest"])
        self.assertEqual(set(file),set(expected["versions"][0]["files"][0]))
        path = "/api/v1/versions/"+item["version"]+"/files/0"
        denied = self.viewer.get(path)
        self.assertEqual(denied.status_code,403)
        self.assertEqual(denied.json["request_id"],denied.headers["X-Request-ID"])
        self.assertEqual(set(denied.json),set(self.spec["components"]["schemas"]["CatalogError"]["required"]))
        with self.owner.get(path) as response:
            self.assertEqual(response.data,b"demo\n")
        self.assertEqual(self.owner.get(path+"?original=1").status_code,404)
