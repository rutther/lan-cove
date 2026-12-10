import hashlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from assetlibrary.web import create_app


class ProductionContractTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "library"
        self.app = create_app(self.root)
        self.client = self.app.test_client()
        self.write_headers = {"X-Library-Request": "1"}
        self.spec = self.client.get("/api/v2/openapi.json").get_json()
        self.paths = self.spec["paths"]

    def test_documents_each_registered_route_and_its_inputs(self):
        expected = {}
        for rule in self.app.url_map.iter_rules():
            if not rule.rule.startswith("/api/v2/"):
                continue
            path = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule[7:])
            for method in rule.methods - {"HEAD", "OPTIONS"}:
                expected[path, method.lower()] = rule.endpoint.rsplit(".", 1)[1]
        actual = {
            (path, method): op["operationId"] for path, ops in self.paths.items() for method, op in ops.items()
        }
        self.assertEqual(expected, actual)
        self.assertEqual(len(set(actual.values())), len(actual))
        self.assertEqual(self.spec["servers"], [{"url": "/api/v2"}])

        for (path, method), name in expected.items():
            with self.subTest(operation=name):
                op = self.paths[path][method]
                self.assertRegex(op["summary"], r"[\u4e00-\u9fff]")
                self.assertRegex(op["x-access-zh"], r"[\u4e00-\u9fff]")
                self.assertRegex(op["x-summary-en"], "[A-Za-z]")
                self.assertRegex(op["x-access-en"], "[A-Za-z]")
                params = {(p["in"], p["name"]): p for p in op["parameters"]}
                self.assertEqual(
                    set(re.findall(r"{(\w+)}", path)),
                    {key for (location, key), p in params.items() if location == "path" and p["required"]},
                )
                self.assertEqual(("header", "X-Library-Request") in params, method != "get")
                self.assertEqual(("header", "Idempotency-Key") in params, op["x-idempotency-key"])
                if method != "get" and name != "discard_zip":
                    body = op["requestBody"]["content"]
                    if name in ("chunk", "add_zip_chunk"):
                        self.assertIn("application/octet-stream", body)
                    else:
                        self.assertIn("example", body["application/json"])
                self.assertTrue(any(code.startswith("2") for code in op["responses"]))
                self.assertIn("403", op["responses"])
                for response in op["responses"].values():
                    self.assertIn("X-Request-ID", response["headers"])

    def call(self, method, route, *, params=None, path=None, status=200, **kwargs):
        result = self.client.open(
            "/api/v2" + (path or route),
            method=method,
            query_string=params,
            headers=self.write_headers | kwargs.pop("headers", {}),
            **kwargs,
        )
        self.assertEqual(result.status_code, status, (route, result.get_data()[:500]))
        doc = self.paths[route][method.lower()]["responses"][str(status)]
        self.assertIn("X-Request-ID", result.headers)
        if result.is_json:
            value = result.get_json()
            schema = doc["content"]["application/json"]["schema"]
            if "oneOf" in schema:
                schema = schema["oneOf"][int("error" in value)]
            self.check_shape(value, schema)
            return value
        self.assertIn("*/*", doc.get("content", {}))
        payload = result.get_data()
        result.close()
        return payload

    def check_shape(self, value, schema):
        if "$ref" in schema:
            schema = self.spec["components"]["schemas"][schema["$ref"].split("/")[-1]]
        if "anyOf" in schema and not schema.get("type"):
            if value is None:
                self.assertTrue(any(s.get("type") == "null" for s in schema["anyOf"]))
                return
            return self.check_shape(value, schema["anyOf"][0])
        types = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
        if schema.get("type") in types:
            self.assertIs(type(value), types[schema["type"]], str(schema))
        if "enum" in schema:
            self.assertIn(value, schema["enum"])
        if isinstance(value, dict):
            self.assertTrue(set(schema.get("required", [])) <= value.keys(), (schema, value))
            for key in value.keys() & schema.get("properties", {}).keys():
                self.check_shape(value[key], schema["properties"][key])
        if isinstance(value, list) and "items" in schema:
            for item in value:
                self.check_shape(item, schema["items"])

    def test_switch_write_location_preserves_prior_objects(self):
        lib = self.app.extensions["library"]
        endpoint = "/storage/write-location"
        original = self.call("GET", endpoint)
        self.assertEqual(original, {"root_id": None, "path": str(lib.blobs), "online": True})
        roots = {}
        for name, purpose in (("first", "managed"), ("second", "managed"), ("external", "external")):
            path = self.root.parent / name
            path.mkdir()
            roots[name] = self.call("POST", "/roots", json={"path": str(path), "purpose": purpose}, status=201)
            if name == "first":
                previous, _ = lib.store(io.BytesIO(b"already filed on first disk"))
        first, second, external = (roots[name]["id"] for name in ("first", "second", "external"))
        chosen = self.call("POST", endpoint, json={"root_id": first})
        self.assertEqual(chosen["root_id"], first)
        self.call("POST", endpoint, json={"root_id": external}, status=422)
        (self.root.parent / "second" / ".asset-team-storage-id").write_bytes(b"\xff")
        self.call("POST", endpoint, json={"root_id": second}, status=503)
        self.assertEqual(self.call("GET", endpoint), chosen)
        self.assertEqual(self.call("POST", endpoint, json={"root_id": None}), original)
        newest, _ = lib.store(io.BytesIO(b"new file after selecting internal storage"))
        self.assertTrue(lib.path(newest).is_relative_to(lib.blobs))
        reopened = create_app(self.root)
        self.assertEqual(reopened.test_client().get("/api/v2" + endpoint).get_json(), original)
        self.assertEqual(reopened.extensions["library"].path(previous).read_bytes(), b"already filed on first disk")

    def test_real_work_retries_permissions_and_error_envelopes(self):
        self.call("GET", "/info")
        project = self.client.post("/api/projects", headers=self.write_headers, json={"name": "First season"}).json
        create = self.paths["/works"]["post"]["requestBody"]["content"]["application/json"]["example"]
        body = {**create, "project_id": project["id"]}
        headers = {"Idempotency-Key": "contract-create"}
        work = self.call("POST", "/works", json=body, headers=headers, status=201)
        duplicate = self.call("POST", "/works", json=body, headers=headers, status=201)
        self.assertEqual(work, duplicate)
        collision = self.call("POST", "/works", json={**body, "name": "Other"}, headers=headers, status=409)
        self.assertEqual(collision["code"], "KEY_REUSED")
        self.call("GET", "/works", params={"project": project["id"], "limit": 1})
        self.call("GET", "/works/{key}", path="/works/" + work["id"])
        self.call("GET", "/works", headers={"X-Library-ID": "different"}, status=409)
        self.call("POST", "/works", data="wrong media type", content_type="text/plain", status=415)
        grant = self.call("POST", "/agent-grants", json={"project_id": project["id"]}, status=201)
        bearer = {"Authorization": "Bearer " + grant["token"]}
        self.call("GET", "/works/{key}", path="/works/" + work["id"], headers=bearer)
        self.call("GET", "/works", headers=bearer, status=403)
        self.assertIn({"ProjectGrant": []}, self.paths["/works/{key}"]["get"]["security"])
        self.assertNotIn({"ProjectGrant": []}, self.paths["/works"]["get"]["security"])

    def test_multistep_import_file_range_and_maintenance(self):
        data = b"contract bytes"
        digest = hashlib.sha256(data).hexdigest()
        part = "parts/lamp.txt"
        job = self.call(
            "POST",
            "/imports",
            json={
                "source_mode": "managed",
                "name": "Lamp",
                "tags": ["contract-tag"],
                "files": [{"name": part, "size": len(data), "sha256": digest}],
            },
            status=201,
        )
        job_path = "/imports/" + job["id"]
        chunk = self.call(
            "PUT",
            "/imports/{key}/files/{idx}/chunks/{offset}",
            path=job_path + "/files/0/chunks/0",
            headers={"X-Chunk-SHA256": digest},
            data=data,
            content_type="application/octet-stream",
        )
        self.assertEqual(chunk["offset"], len(data))
        committed = self.call("POST", "/imports/{key}/commit", path=job_path + "/commit", json={})
        listing = self.call("GET", "/assets", params={"q": "Lamp"})
        self.assertEqual(listing["items"][0]["bytes"], len(data))
        self.assertEqual(listing["items"][0]["tags"], ["contract-tag"])
        vid = committed["version_id"]
        self.call(
            "GET",
            "/assets/{asset}/versions/{version}/members",
            path=f"/assets/{committed['asset_id']}/versions/{vid}/members",
        )
        info = self.call("GET", "/info")
        result = self.call(
            "POST",
            "/resolve",
            json={"library_id": info["library_id"], "members": [{"version_id": vid, "part_key": part}]},
        )
        body = self.call(
            "GET",
            "/content/{vid}/{part}",
            path=result["items"][0]["url"].removeprefix("/api/v2"),
            headers={"Range": "bytes=0-3"},
            status=206,
        )
        self.assertEqual(body, data[:4])
        self.call("GET", "/roots")
        self.call("GET", "/storage/usage")
        operation = self.call("POST", "/operations", json={"type": "inventory"}, status=201)
        path = "/operations/" + operation["id"]
        self.call("GET", "/operations/{key}", path=path)
        self.call("POST", "/operations/{key}/actions", path=path + "/actions", json={"action": "cancel"})

    def test_pinned_snapshot_receipt_and_delivery_shapes(self):
        project = self.client.post("/api/projects", headers=self.write_headers, json={"name": "Season"}).json
        work = self.call("POST", "/works", json={"project_id": project["id"], "name": "Episode"}, status=201)
        path = "/works/" + work["id"]
        shot = self.call(
            "POST",
            "/works/{key}/shots",
            path=path + "/shots",
            json={"name": "Opening", "expected_rev": work["rev"]},
            status=201,
        )
        data = b"studio"
        digest = hashlib.sha256(data).hexdigest()
        member = "a.txt"
        job = self.call(
            "POST",
            "/imports",
            json={
                "source_mode": "managed",
                "name": "Studio",
                "files": [{"name": member, "size": len(data), "sha256": digest}],
            },
            status=201,
        )
        job_path = "/imports/" + job["id"]
        self.call(
            "PUT",
            "/imports/{key}/files/{idx}/chunks/{offset}",
            path=job_path + "/files/0/chunks/0",
            headers={"X-Chunk-SHA256": digest},
            data=data,
            content_type="application/octet-stream",
        )
        committed = self.call("POST", "/imports/{key}/commit", path=job_path + "/commit", json={})
        binding = {"version_id": committed["version_id"], "part_key": member, "role": "reference"}
        frozen = self.call(
            "POST",
            "/works/{key}/snapshots",
            path=path + "/snapshots",
            status=201,
            json={
                "expected_rev": shot["work"]["rev"],
                "entry": member,
                "files": [
                    {**binding, "asset_id": committed["asset_id"], "mount": member, "required_for": ["playback"]}
                ],
                "shots": [{"shot_id": shot["id"], "mounts": [member]}],
            },
        )
        snapshot_path = "/snapshots/" + frozen["id"]
        self.call("GET", "/snapshots/{sid}/manifest", path=snapshot_path + "/manifest")
        self.call(
            "POST",
            "/snapshots/{sid}/reviews",
            path=snapshot_path + "/reviews",
            json={"expected_rev": frozen["rev"], "decision": "approve"},
            status=201,
        )
        self.call("GET", "/snapshots/{sid}", path=snapshot_path)
        self.call("GET", "/works/{key}/snapshots", path=path + "/snapshots")
        self.call(
            "POST",
            "/receipts",
            json={
                "work_id": work["id"],
                "shot_id": shot["id"],
                "snapshot_id": frozen["id"],
                "coverage": "Opening credits",
                "evidence": "observed",
                "members": [{**binding, "sha256": digest}],
            },
            status=201,
        )
        self.call("GET", "/uses", params={"work_id": work["id"]})
        self.call("GET", "/impact", params={"version_id": committed["version_id"]})
        self.call("GET", "/dependency-tree")
        check = self.call(
            "POST",
            "/deliveries/preflight",
            json={
                "snapshot_id": frozen["id"],
                "locale": "en",
                "channel": "studio",
                "scope": "playable",
                "audience": "internal",
            },
            status=201,
        )
        self.call(
            "POST",
            "/deliveries",
            json={
                "preflight_id": check["id"],
                "expected_rev": check["rev"],
                "recipient": "Director",
                "delivered_at": "2026-12-08T10:00:00Z",
            },
            status=201,
        )
        self.call("GET", "/works/{key}/deliveries", path=path + "/deliveries", params={"last_valid": "true"})
