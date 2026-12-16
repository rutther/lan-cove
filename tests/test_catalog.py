import concurrent.futures
import hashlib
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path

from assetlibrary import catalog
from assetlibrary.backup import restore, write_snapshot
from assetlibrary.library import Library
from assetlibrary.web import create_app

H={"X-Library-Request":"1"}
BASE="/api/v1"


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.app=create_app(self.root/"data")
        self.c=self.app.test_client()
        self.lib=self.app.extensions["library"]

    def req(self,method,path,code=200,**kw):
        res=self.c.open(BASE+path,method=method,headers=kw.pop("headers",H),**kw)
        self.assertEqual(res.status_code,code,(res.status_code,res.get_data(as_text=True)[:500]))
        return res.json

    def upload(self,path,data,files,code=201,headers=H):
        return self.req("POST",path,code,data={"meta":json.dumps(data),"files":[(io.BytesIO(value),name) for name,value in files]},headers=headers)

    def test_ingest_guidance_and_series_upload(self):
        info=self.c.get(BASE+"/info")
        guide=info.json["ingest_guide"]
        self.assertIn("<"+guide+">",info.headers["Link"])
        with self.c.get(guide) as response:
            self.assertIn("镜头套件",response.get_data(as_text=True))
        self.assertEqual(self.req("GET","/openapi.json")["externalDocs"]["url"],guide)
        files=[("index.html",b"<main>one</main>"),("second.html",b"<main>two</main>")]
        collection=self.upload("/assets",{"name":"套件","kind":"component"},files)
        self.assertEqual(len(collection["ingest_notes"]),2)
        folder=self.req("POST","/folders",201,json={"name":"镜头套件"})["id"]
        for name in ("前后对照卡","连续读热图"):
            asset=self.upload("/assets",{"name":name,"kind":"component","folder":folder},files[:1])
            self.assertNotIn("ingest_notes",asset)
            self.assertEqual(asset["versions"][0]["entry_ordinal"],0)
        self.assertEqual(self.req("GET","/assets?folder="+folder)["total"],2)

    def test_nested_scene_assemblies_keep_world_placements_and_reject_broken_trees(self):
        model = self.upload("/assets", {"name":"阀"}, [("valve.glb", b"model")])
        parts = [dict(id=uid, name="阀", asset=model["id"], version=model["version"], ordinal=0,
                      position=[n,0,1], rotation=[0,0,0], scale=[1,2,1]) for n,uid in enumerate(("a","b","c"))]
        def group(uid, *ids):
            return dict(id=uid, name="机组", members=list(ids), position=[1,0,1], rotation=[0,90,0])
        def files(groups):
            data = dict(format="asset-team.scene/1", instances=parts, assemblies=groups)
            return [("scene.json", json.dumps(data).encode())]
        bad = [
            None, {}, [None], [group("a","b")], [group("m","a","a")], [group("m")],
            [group("m","gone")], [group("m","a"),group("m","b")],
            [group("u","a"),group("m","a","b")], [group("u","m"),group("m","u")],
            [dict(group("m","a"),rotation=[True,0,1])], [dict(group("m","a"),position=[0,1])],
            [group("g"+str(n),"g"+str(n-1) if n else "a") for n in range(17)]]
        for groups in bad:
            with self.subTest(groups=groups):
                self.upload("/assets", dict(kind="scene",name="错误组合"), files(groups), 400)
        groups = [group("machine","a","b"),group("line","machine","c")]
        scene = self.upload("/assets", dict(kind="scene",name="测试装配"), files(groups))
        with self.c.get(BASE+"/versions/"+scene["version"]+"/scene-package") as res:
            self.assertEqual(res.status_code,200)
            payload=res.data
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            self.assertEqual(json.loads(archive.read("scene-package.json"))["assemblies"],groups)
        receiver = create_app(self.root/"other").test_client()
        plan=dict(sceneIndices=[0],extraModelKeys=[],assetDestination={"mode":"original"},
                  sceneDestination={"mode":"original"})
        with receiver.post(BASE+"/scene-import",headers=H,data={
                "plan":json.dumps(plan),"file":(io.BytesIO(payload),"工位.zip")}) as response:
            self.assertEqual(response.status_code,201,response.json)
            scene_id=response.json["scenes"][0]["id"]
        version=receiver.get(BASE+"/assets/"+scene_id).json["version"]
        with receiver.get(BASE+"/versions/"+version+"/files/0") as response:
            copy=json.loads(response.data)
            self.assertEqual(copy["assemblies"],groups)
            self.assertNotEqual(copy["instances"][0]["asset"],model["id"])
            self.assertEqual([i["position"] for i in copy["instances"]], [i["position"] for i in parts])

    def test_scene_instances_pin_source_and_preserve_history(self):
        model = self.upload("/assets", {"name": "传感器"}, [("sensor.glb", b"model")])
        source = model["versions"][0]["id"]
        instance = dict(id="inlet", name="入口", asset=model["id"], version=source, ordinal=0,
                        position=[0, 0, 0], rotation=[0, 0, 0], scale=[1, 1, 1])
        items = [instance, dict(instance, id="outlet", name="出口")]
        def files():
            return [("scene.json", json.dumps({"format":"asset-team.scene/1", "instances":items}).encode())]
        scene = self.upload("/assets", {"kind":"scene", "name":"工位"}, files())
        review = self.req("POST", "/trash/preview", json={"items":[{"id":model["id"],"rev":model["rev"]}]})
        self.assertEqual(review["items"], [{"id":scene["id"],"name":"工位","version":1,"count":2}])
        path = "/assets/"+scene["id"]+"/versions"
        rev = {"rev":scene["rev"]}
        first = scene["versions"][0]["id"]
        items[1]["position"] = [1, 0, 0]
        items[1]["id"] = "inlet"
        self.upload(path, rev, files(), 400)
        items[1]["id"] = "outlet"
        items[1]["version"] = "missing"
        self.upload(path, rev, files(), 400)
        items[1]["version"] = source
        for invalid in ("回转", [""] , ["工位"]*17):
            items[1]["systemPath"] = invalid
            self.upload(path, rev, files(), 400)
        items[1].update(systemPath=["吹瓶系统","回转工位"], locked=True)
        newer = self.upload(path, rev, files())
        self.upload(path, rev, files(), 409)
        for vid, expected in [(first, 0), (newer["versions"][0]["id"], 1)]:
            with self.c.get(BASE+"/versions/"+vid+"/files/0") as response:
                saved = json.loads(response.data)["instances"]
            self.assertEqual([row["version"] for row in saved], [source,source])
            self.assertEqual([row["position"][0] for row in saved], [0,expected])
            self.assertEqual(saved[1].get("systemPath",[]), ["吹瓶系统","回转工位"] if expected else [])

    def test_home_sizes_pin_deduplicate_and_sort_before_paging(self):
        model = self.upload("/assets", {"name":"模型"}, [("left.glb",b"1234"), ("right.glb",b"1234")])
        part = dict(id="a",name="设备",asset=model["id"],version=model["version"],ordinal=0,
                    position=[0,0,0],rotation=[0,0,0],scale=[1,1,1])
        manifest = json.dumps(dict(format="asset-team.scene/1",instances=[
            part, dict(part,id="b"), dict(part,id="c",ordinal=1)])).encode()
        scene = self.upload("/assets", {"kind":"scene","name":"现场"}, [
            ("scene.json",manifest),("attachment.glb",b"1234"),("notes.txt",b"abcd")])
        self.upload("/assets/"+model["id"]+"/versions", {"rev":model["rev"]}, [("new.glb",b"x"*1000)])
        empty = self.req("POST","/assets",201,json={"name":"待上传"})
        expected = [(empty["id"],0),(scene["id"],len(manifest)+8),(model["id"],1000)]
        for order, values in (("size-asc",expected),("size-desc",list(reversed(expected)))):
            for offset, (key, amount) in enumerate(values):
                row = self.req("GET",f"/assets?sort={order}&limit=1&offset={offset}")["items"][0]
                self.assertEqual((row["id"],row["bytes"]), (key,amount))
        # Reopen a pre-index library and verify old scenes get the same size.
        with self.lib.connect(write=True) as db:
            db.execute("DROP TABLE scene_model_files")
        Library(self.lib.root)
        self.assertEqual(self.req("GET","/assets?kind=scene")["items"][0]["bytes"],len(manifest)+8)

    def test_scene_package_keeps_surface_images_out_of_source_manifest(self):
        import base64

        model = self.upload("/assets", {"name": "工位"}, [("part.glb", b"model")])
        item = dict(id="one", asset=model["id"], version=model["version"], ordinal=0,
                    name="工位", position=[0, 0, 0], rotation=[0, 0, 0], scale=[1, 1, 1])
        sidecar = "lancove-surfaces-2.json"
        manifest = dict(format="asset-team.scene/1", instances=[item], surfaceFile=sidecar)
        surfaces = dict(ground={"mode": "solid"}, marks={"one": [{"name": "铭牌"}]})
        scene = self.upload("/assets", {"name": "车间", "kind": "scene"}, [
            ("scene.json", json.dumps(manifest).encode()), (sidecar, json.dumps(surfaces).encode()),
            ("lancove-surfaces.json", b"ordinary attachment")])
        with self.c.get(BASE+"/versions/"+scene["version"]+"/scene-package") as response:
            self.assertEqual(response.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(response.data)) as package:
                self.assertEqual(json.loads(package.read("source/scene.json")), manifest)
                self.assertEqual(package.read("source/lancove-surfaces.json"), b"ordinary attachment")
                archived = json.loads(package.read("scene-package.json"))
                self.assertNotIn("decals", archived["instances"][0])
                archived["instances"][0]["decals"] = surfaces["marks"]["one"]
                archived["ground"] = surfaces["ground"]
                self.assertIn(base64.b64encode(json.dumps(archived, ensure_ascii=False).encode()),
                              package.read("打开场景.html"))

    def test_large_scene_version_attachments_archive_and_usage(self):
        model=self.upload("/assets",{"name":"水泵"},[("pump.glb",b"model")])
        part=dict(asset=model["id"],version=model["version"],ordinal=0,name="泵",position=[0,0,0],
                  scale=[1,1,1],rotation=[0,0,0])
        limit=self.req("GET","/info")["scene_limit"]
        def manifest(count):
            parts=[dict(part,id=str(i)) for i in range(count)]
            return [("scene.json",json.dumps(dict(format="asset-team.scene/1",instances=parts)).encode())]
        scene=self.upload("/assets",{"name":"泵房","kind":"scene"},manifest(limit)+[
            ("cover.png",b"cover"),("工程.blend",b"original"),("现场.jpg",b"photo")])
        self.upload("/assets",{"name":"超限","kind":"scene"},manifest(limit+1),400)
        second=self.upload("/assets/"+scene["id"]+"/versions",{"rev":scene["rev"],"scene_base":scene["version"],
                           "omit_files":[3]},manifest(2))
        files=second["versions"][0]["files"]
        self.assertEqual([f["name"] for f in files],["scene.json","cover.png","工程.blend"])
        self.assertEqual(len(second["versions"][1]["files"]),4)
        usage=self.req("GET","/assets/"+model["id"]+"/scene-usage")
        self.assertEqual([v["count"] for v in usage["items"]],[2,limit])
        path="/versions/"+second["version"]+"/scene-package"
        self.assertEqual(self.req("GET",path+"?check=1"),{"models":1})
        with self.c.get(BASE+path) as response, zipfile.ZipFile(io.BytesIO(response.data)) as archive:
            self.assertEqual(archive.read("source/工程.blend"),b"original")
            manifest=json.loads(archive.read("scene-package.json"))
            self.assertEqual(len(set(p["file"] for p in manifest["instances"])),1)
            self.assertEqual(archive.read(manifest["instances"][0]["file"]),b"model")

    def test_scene_selection_group_roundtrip_between_libraries(self):
        def group(name, color, parent=None):
            return self.req("POST","/folders",201,json=dict(name=name,color=color,parent=parent))["id"]

        roots = [group("甲","#110011"), group("乙",None)]
        automatic = next(f["automatic_color"] for f in self.req("GET","/info")["folders"] if f["id"] == roots[1])
        leaves = [group("设备","#aa1100",roots[0]), group("设备","#bb2200",roots[1])]
        models = [self.upload("/assets",dict(name="泵",folder=leaf),[("pump.glb",b"same bytes")]) for leaf in leaves]
        items = [dict(id=str(i),name="泵",asset=m["id"],version=m["version"],ordinal=0,
                      position=[0,0,0],rotation=[0,0,0],scale=[1,1,1]) for i,m in enumerate(models)]
        lamp = dict(id=1, name="主光", type="spot", enabled=True, target=[1,2,3], shadow=True,
                    power=75, kelvin=3200, height=4, distance=2.7, angle=-25, width=1, beam=45, range=10)
        env = dict(environment="studio",strength=45,preset="side",background="#55aafe",mainShadow=False)
        scene_data = dict(format="asset-team.scene/1", instances=items, lancoveHidden=["0"], lancoveLights=[lamp], lancoveEnvironment=env)
        for invalid in ({"lancoveHidden":["bad"]}, {"lancoveHidden":["0","0"]}, {"lancoveHidden":False},
                        {"lancoveLights":[lamp,lamp]}, {"lancoveLights":[dict(lamp, target=[1,2])]},
                        {"lancoveEnvironment":dict(env, strength=999)}):
            bad=json.dumps(scene_data | invalid).encode()
            self.upload("/assets",dict(kind="scene",name="错误布光"),[("scene.json",bad)],400)
        data = json.dumps(scene_data).encode()
        outer = io.BytesIO()
        with zipfile.ZipFile(outer,"w") as batch:
            for i,leaf in enumerate(leaves):
                scene = self.upload("/assets",dict(kind="scene",name="泵房",folder=leaf),[("scene.json",data)])
                with self.c.get(BASE+"/versions/"+scene["version"]+"/scene-package") as response:
                    self.assertEqual(response.status_code,200)
                    single = response.data
                batch.writestr(f"{i}/完整场景.zip",single)

        self.c = create_app(self.root/"receiving").test_client()
        local = group("甲","#abcdef")
        existing = group("设备",None,local)
        def receive(blob, indices):
            plan = dict(sceneIndices=indices,extraModelKeys=[],assetDestination={"mode":"original"},
                        sceneDestination={"mode":"original"})
            with self.c.post(BASE+"/scene-import",headers=H,data={
                    "plan":json.dumps(plan),"file":(io.BytesIO(blob),"工位.zip")}) as response:
                self.addCleanup(response.request.input_stream.close)
                self.assertEqual(response.status_code,201,response.json)
                return response.json

        imported = receive(outer.getvalue(),[0,1])
        folders = {tuple(f["path"]):f for f in self.req("GET","/info")["folders"]}
        expected = {("甲",):"#abcdef",("甲","设备"):None,("乙",):automatic,("乙","设备"):"#bb2200"}
        self.assertEqual({p:f["color"] for p,f in folders.items()},expected)
        self.assertEqual(folders["甲","设备"]["id"],existing)
        leaf_ids = [folders[(name,"设备")]["id"] for name in ("甲","乙")]
        self.assertEqual([s["folder"] for s in imported["scenes"]],leaf_ids)
        self.assertEqual([s["sourceIndex"] for s in imported["scenes"]],[0,1])
        self.assertEqual([m["folder"] for m in imported["assets"]],leaf_ids)
        model_ids = [m["id"] for m in imported["assets"]]
        self.assertNotEqual(*model_ids)
        for scene in imported["scenes"]:
            version = self.req("GET","/assets/"+scene["id"])["version"]
            with self.c.get(BASE+"/versions/"+version+"/files/0") as response:
                stored = json.loads(response.data)
                self.assertEqual(stored["lancoveHidden"],["0"])
                self.assertEqual(stored["lancoveLights"],[lamp])
                self.assertEqual(stored["lancoveEnvironment"],env)
                self.assertEqual([item["asset"] for item in stored["instances"]],model_ids)
        again = receive(outer.getvalue(),[0,1])
        self.assertEqual(again["assets"],[])
        self.assertEqual(again["scenes"],[])
        self.assertEqual(again["reused"],imported["assets"])
        self.assertEqual(again["reusedScenes"],imported["scenes"])

        # Old exporters did not record folder paths or colors.
        legacy = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(single)) as source, zipfile.ZipFile(legacy,"w") as archive:
            for name in source.namelist():
                content = source.read(name)
                if name == "scene-package.json":
                    manifest = json.loads(content)
                    del manifest["storageGroups"]
                    content = json.dumps(manifest).encode()
                archive.writestr(name,content)
        old = receive(legacy.getvalue(),[0])
        self.assertIsNone(old["scenes"][0]["folder"])
        self.assertEqual(old["reused"],imported["assets"])

        # Another scene may be the only one that recorded a shared model's group.
        mixed=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(outer.getvalue())) as original, zipfile.ZipFile(mixed,"w") as output:
            for index,entry in enumerate(original.namelist()):
                if index:
                    output.writestr(entry,original.read(entry))
                    continue
                partial=io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(original.read(entry))) as scene, zipfile.ZipFile(partial,"w") as changed:
                    for name in scene.namelist():
                        data=scene.read(name)
                        if name=="scene-package.json":
                            manifest=json.loads(data)
                            manifest["storageGroups"].pop("assets")
                            manifest["storageGroups"]["colors"].pop("assets")
                            data=json.dumps(manifest).encode()
                        changed.writestr(name,data)
                output.writestr(entry,partial.getvalue())
        self.c=create_app(self.root/"partial-records").test_client()
        selected=receive(mixed.getvalue(),[0])
        folders={f["id"]:f["path"] for f in self.req("GET","/info")["folders"]}
        self.assertEqual([folders[m["folder"]] for m in selected["assets"]],[["甲","设备"],["乙","设备"]])
        self.assertEqual(len(selected["scenes"]),1)

    def test_component_entry_and_versioned_formats(self):
        files = [("ui/script/main.mjs", b"export default 1"), ("ui/index.html", b"<main>"),
                 ("photos/handwriting.jpg", b"scan"), ("engineering/detail.dwg", b"drawing")]
        asset = self.upload("/assets", {"name": "组件"}, files)
        self.assertEqual(asset["kind"], "component")
        version = asset["versions"][0]
        self.assertEqual(version["entry_ordinal"], 1)
        self.assertEqual([f["preview_mode"] for f in version["files"]], ["text", "web", "image", "original"])
        self.assertEqual(self.req("GET", "/assets?extension=.DWG&kind=component")["total"], 1)
        self.upload("/assets/"+asset["id"]+"/versions", {"rev":asset["rev"]}, [("source.vue", b"<template/>")])
        self.assertEqual(self.req("GET", "/assets?extension=dwg")["total"], 0)
        for i,(name,content) in enumerate(files):
            with self.c.get(f"{BASE}/versions/{version['id']}/files/{i}") as res:
                self.assertEqual(res.data, content)
        self.assertEqual(catalog.preview_mode("layered.psd"), "original")
        self.assertEqual(catalog.preview_mode("rig.glb"), "model")
        self.assertEqual(catalog.kind_for("motor.step"), "cad")

    def test_portable_download_uses_verified_external_originals(self):
        directory=self.root/"external"
        directory.mkdir()
        file=directory/"instructions.txt"
        file.write_bytes(b"original instructions")
        def post(path,data):
            response=self.c.post("/api/v2/"+path,json=data,headers=H)
            self.assertIn(response.status_code,(200,201),response.json)
            return response.json
        root=post("roots",dict(path=str(directory),purpose="external"))
        digest=hashlib.sha256(file.read_bytes()).hexdigest()
        job=post("imports",dict(source_mode="referenced",root_id=root["id"],name="说明",kind="text",
                                 files=[dict(name=file.name,size=file.stat().st_size,sha256=digest)]))
        added=post("imports/"+job["id"]+"/commit",{})
        version=self.req("GET","/assets/"+added["asset_id"])["versions"][0]
        self.assertEqual(version["transfer_files"],[dict(name=file.name,digest=digest,size=21,ordinal=0)])
        path=BASE+"/versions/"+version["id"]+"/files/0?original=1"
        with self.c.get(path) as response:
            self.assertEqual(response.data,b"original instructions")
        file.write_bytes(b"modified instructions")
        self.assertEqual(self.c.get(path).status_code,409)
        file.unlink()
        self.assertEqual(self.c.get(path).status_code,422)
        directory.rename(self.root/"offline")
        self.assertEqual(self.c.get(path).status_code,503)
        note=post("imports",dict(name="来源",source_mode="source_only",source="Supplier catalogue",kind="document"))
        record=post("imports/"+note["id"]+"/commit",{})
        self.assertEqual(self.req("GET","/assets/"+record["asset_id"])["versions"][0]["transfer_files"],[])

    def test_full_asset_completes_an_earlier_scene_only_delivery(self):
        payload=[("说明.txt",b"manual"),("模型.glb",b"geometry")]
        model=self.upload("/assets",dict(name="泵",kind="model"),payload)
        part=dict(id="part",name="入口",asset=model["id"],version=model["version"],ordinal=1,
                  position=[0,0,0],rotation=[0,0,0],scale=[1,1,1])
        scene=self.upload("/assets",dict(name="产线",kind="scene"),[
            ("scene.json",json.dumps(dict(format="asset-team.scene/1",instances=[part])).encode())])
        with self.c.get(BASE+"/versions/"+scene["version"]+"/scene-package") as response:
            scene_zip=response.data
        self.c=create_app(self.root/"incomplete-model").test_client()
        def consume(blob,scenes,extras):
            plan=dict(sceneIndices=scenes,extraModelKeys=extras,sceneDestination={"mode":"original"},assetDestination={"mode":"original"})
            with self.c.post(BASE+"/scene-import",headers=H,data={"plan":json.dumps(plan),"file":(io.BytesIO(blob),"选集.zip")}) as response:
                self.addCleanup(response.request.input_stream.close)
                self.assertEqual(response.status_code,201,response.json)
                return response.json
        partial=consume(scene_zip,[0],[])
        first=self.req("GET","/assets/"+partial["assets"][0]["id"])
        self.assertEqual(len(first["versions"][0]["files"]),1)
        group=self.req("POST","/folders",201,json={"name":"本库组"})["id"]
        self.req("POST","/assets/move",json={"folder":group,"items":[{"id":first["id"],"rev":first["rev"]}]})
        files=[dict(name=n,hash=hashlib.sha256(content).hexdigest(),size=len(content)) for n,content in payload]
        key=json.dumps([model["id"],model["version"],"asset"],separators=(",",":"))
        self.assertTrue(self.req("POST","/scene-import/matches",json={"models":[dict(key=key,files=files)]})["matches"][key]["extend"])
        single=io.BytesIO()
        with zipfile.ZipFile(single,"w") as archive:
            record=dict(asset=model["id"],version=model["version"],dir="泵",name="泵",kind="model",files=files)
            archive.writestr("selection-package.json",json.dumps(dict(format="lancove.selection/1",assets=[record],scenes=[])))
            for filename,data in payload:
                archive.writestr("泵/"+filename,data)
        completed=consume(single.getvalue(),[],[key])
        self.assertEqual(completed["completedAssets"],[first["id"]])
        self.assertEqual(completed["reused"],[dict(id=first["id"],folder=group)])
        now=self.req("GET","/assets/"+first["id"])
        self.assertEqual(len(now["versions"]),2)
        self.assertEqual(now["versions"][1]["id"],first["version"])
        self.assertEqual([f["name"] for f in now["versions"][0]["files"]],[n for n,_ in payload])
        repeated=consume(single.getvalue(),[],[key])
        self.assertEqual(repeated["newFileBytes"],0)
        self.assertNotIn("completedAssets",repeated)

    def test_filters_version_identity_concurrency_and_backup(self):
        groups=[]
        for name in ("工业","车间","动力"):
            groups.append(self.req("POST","/folders",201,json={"name":name,"parent":groups[-1] if groups else None})["id"])
        meta={"name":"气动执行器","kind":"model","folder":groups[-1],"tags":["设备","气动"],"note":"首版"}
        files=[("a.glb",b"A"),("说明.txt","首版".encode())]
        key=H|{"Idempotency-Key":"run-1"}
        a=self.upload("/assets",meta,files,headers=key)
        self.assertEqual(self.upload("/assets",meta,files,headers=key)["id"],a["id"])
        self.upload("/assets",meta,[("a.glb",b"other")],409,headers=key)
        path="/assets/"+a["id"]
        for word in ("气","气动","执行器","说明.txt","A.GLB"):
            page=self.req("GET","/assets",query_string=[("q",word),("folder",groups[0]),("kind","model"),("tag","设备"),("tag","气动")])
            self.assertEqual(page["total"],1)
        self.assertEqual(self.req("GET","/assets?kind=image")["total"],0)
        self.assertEqual(self.req("GET","/assets?tag=x")["total"],0)
        src=self.root/"新文件.glb";src.write_bytes(b"B")
        new=self.req("POST",path+"/versions",201,json={"rev":a["rev"],"paths":[str(src)],"note":"复核"})
        primary=new["versions"][0]["files"][0]
        self.assertEqual(Path(primary["path"]).read_bytes(),src.read_bytes())
        self.assertEqual(primary["source"],str(src))
        export="/versions/"+new["versions"][0]["id"]+"/files/0/export"
        copy=Path(self.req("POST",export,json={})["path"])
        self.assertEqual(copy.name,src.name)
        self.assertEqual(copy.read_bytes(),src.read_bytes())
        copy.write_bytes(b"my edit")
        self.req("POST",export,409,json={})
        self.assertEqual(Path(primary["path"]).read_bytes(),b"B")
        self.assertEqual(self.req("GET","/assets",query_string={"q":"说明.txt"})["total"],0)
        self.req("PATCH",path,409,json={"rev":a["rev"],"name":"old"})
        self.req("PATCH",path,428,json={"name":"missing"})
        def change(title):
            c=self.app.test_client()
            return c.patch(BASE+path,headers=H,json={"rev":new["rev"],"name":title}).status_code
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            self.assertEqual(sorted(ex.map(change,["并发甲","并发乙"])),[200,409])
        current=self.req("GET",path)
        old=a["versions"][0]
        restored=self.req("POST",path+"/versions/"+old["id"]+"/restore",201,json={"rev":current["rev"]})
        self.assertEqual([v["num"] for v in restored["versions"]],[3,2,1])
        self.assertEqual(restored["versions"][0]["files"][1]["digest"],old["files"][1]["digest"])
        d=self.req("DELETE",path,json={"rev":restored["rev"]})
        self.assertEqual(self.req("GET","/assets")["total"],0)
        self.assertEqual(self.req("GET","/assets?trash=1")["total"],1)
        back=self.req("POST",path+"/restore",json={"rev":d["rev"]})
        self.assertIsNone(back["deleted"])
        t=self.req("GET","/info")["tags"][0]
        self.req("PATCH","/tags/"+t["id"],json={"name":"新标签"})
        self.assertEqual(self.req("GET","/assets",query_string={"q":"新标"})["total"],1)
        pin=self.req("POST","/filters",201,json={"name":"过滤","query":"kind=model&tag=新标签"})
        self.assertEqual(self.req("GET","/info")["saved"][0]["id"],pin["id"])
        self.req("DELETE","/folders/"+groups[0],409)
        self.req("PATCH","/folders/"+groups[0],400,json={"parent":groups[-1],"previous":{"name":"工业","parent":None}})
        self.req("PATCH","/folders/"+groups[1],json={"name":"新车间","parent":None,"previous":{"name":"车间","parent":groups[0]}})
        self.assertEqual(self.req("GET","/assets?folder="+groups[1])["total"],1)
        self.assertEqual(self.req("GET","/assets?folder="+groups[0])["total"],0)
        archive=self.root/"backup.zip"
        with archive.open("wb") as stream:write_snapshot(self.lib,stream)
        dest=restore(archive,self.root/"restored")
        recovered=create_app(dest).test_client()
        self.assertEqual(recovered.get(BASE+"/info").json["saved"][0]["id"],pin["id"])
        with recovered.get(BASE+"/versions/"+old["id"]+"/files/1") as res:
            self.assertEqual(res.data,files[1][1])
        with self.c.get(BASE+"/versions/"+old["id"]+"/files/0") as res:
            self.assertEqual(hashlib.sha256(res.data).hexdigest(),old["files"][0]["digest"])

    def test_group_colors_persist_and_follow_backup(self):
        group=self.req("POST","/folders",201,json={"name":"表面","color":"#123ABC"})
        path="/folders/"+group["id"]
        self.assertEqual(group["color"],"#123abc")
        self.req("POST","/folders",400,json={"name":"无效","color":"red"})
        previous={"name":group["name"],"parent":None,"color":group["color"]}
        self.req("PATCH",path,json={"color":"#ba5413","previous":previous})
        self.req("PATCH",path,409,json={"color":None,"previous":previous})
        archive=self.root/"colors.zip"
        with archive.open("wb") as stream:
            write_snapshot(self.lib,stream)
        recovered=create_app(restore(archive,self.root/"colors-restored")).test_client()
        self.assertEqual(recovered.get(BASE+"/info").json["folders"][0]["color"],"#ba5413")
        previous["color"]="#ba5413"
        self.assertIsNone(self.req("PATCH",path,json={"color":None,"previous":previous})["color"])
        self.req("PATCH",path,json={"color":"#111111","previous":dict(previous,color=None)})
        self.req("DELETE",path)
        self.assertEqual(self.req("GET","/info")["folders"],[])

    def test_purge_checks_revision_ownership_and_shared_bytes(self):
        def group(name, parent=None):
            return self.req("POST", "/folders", 201, json={"name":name,"parent":parent})["id"]
        root = group("工业设备")
        leaf = group("图纸", group("输送线", root))
        content = b"shared bytes"
        digest = hashlib.sha256(content).hexdigest()
        a = self.upload("/assets", {"name":"A","folder":leaf}, [("a.txt",content)])
        b = self.upload("/assets", {"name":"B"}, [("b.txt",content)])
        self.assertEqual(self.req("GET","/info")["empty_folders"], [])
        def remove(row):
            receipt = self.req("DELETE","/assets/"+row["id"],json={"rev":row["rev"]})
            return {"id":row["id"],"rev":receipt["rev"]}
        item = remove(a)
        self.assertEqual(len(self.req("GET","/info")["empty_folders"]), 3)
        self.req("POST","/trash/purge",400,json={"items":[item]})
        self.req("POST","/trash/purge",409,json={"items":[item,{"id":b["id"],"rev":b["rev"]}],"confirm":True})
        restored = self.req("POST","/assets/"+a["id"]+"/restore",json={"rev":item["rev"]})
        self.assertEqual(restored["folder"],leaf)
        self.assertFalse(self.req("GET","/info")["empty_folders"])
        updated = remove(restored)
        self.req("POST","/trash/purge",409,json={"items":[item],"confirm":True})
        for _ in range(2):
            self.req("POST","/trash/purge",json={"items":[updated],"confirm":True},headers=H|{"Idempotency-Key":"purge-1"})
        self.req("GET","/assets/"+a["id"],404)
        self.assertEqual(self.lib.path(digest).read_bytes(),content)
        self.req("POST","/trash/purge",json={"items":[remove(b)],"confirm":True})
        self.assertFalse(self.lib.path(digest).exists())
        with self.lib.connect() as db:
            self.assertFalse(db.execute("PRAGMA foreign_key_check").fetchall())

    def test_purge_protects_even_recycled_scene(self):
        model = self.upload("/assets", {"name":"模型"}, [("m.glb",b"glb")])
        part = dict(id="m",name="模型",asset=model["id"],version=model["version"],ordinal=0,
                    position=[0]*3,rotation=[0]*3,scale=[1]*3)
        payload = json.dumps({"format":"asset-team.scene/1","instances":[part]}).encode()
        scene = self.upload("/assets", {"name":"场景","kind":"scene"}, [("scene.json",payload)])
        removed = []
        for row in (model, scene):
            r = self.req("DELETE","/assets/"+row["id"],json={"rev":row["rev"]})
            removed.append({"id":row["id"],"rev":r["rev"]})
            self.req("POST","/trash/purge",409,json={"items":removed[:1],"confirm":True})
        self.req("POST","/trash/purge",json={"items":removed,"confirm":True})
        self.assertEqual(self.req("GET","/info")["trash"],0)

    def test_reviewed_batch_trash_is_atomic_and_retryable(self):
        a, b = [self.upload("/assets", {"name":name}, [(name+".txt", b"x")]) for name in ("A", "B")]
        items = [{"id":r["id"], "rev":r["rev"]} for r in (a, b)]
        plan = self.req("POST", "/trash/preview", json={"items":items})
        self.assertCountEqual(plan["names"], ["A", "B"])
        self.req("POST", "/trash/preview", 400, json={"items":items*2})
        self.req("POST", "/trash", 409, json={"items":items[:1], "token":plan["token"]})
        self.assertEqual(self.req("GET", "/info")["trash"], 0)
        data = {"items":items, "token":plan["token"]}
        for _ in range(2):
            result = self.req("POST", "/trash", json=data, headers=H|{"Idempotency-Key":"review-1"})
            self.assertEqual(result, {"count":2, "archive":None})
        self.assertEqual(self.req("GET", "/info")["trash"], 2)

    def test_purge_empty_group_preserves_dependent_archives(self):
        parent = self.req("POST", "/folders", 201, json={"name":"A"})["id"]
        child = self.req("POST", "/folders", 201, json={"name":"B","parent":parent})["id"]
        asset = self.upload("/assets", {"name":"A","folder":child}, [("a.txt", b"note")])
        def archive(folder):
            token = self.req("POST", "/trash/preview", json={"folder":folder})["token"]
            key = self.req("POST", "/trash", json={"folder":folder,"token":token})["archive"]
            return {"archive":key, "confirm":True}
        branch = archive(child)
        root = archive(parent)
        url = "/trash/purge"
        self.req("POST",url,409,json=branch)
        self.req("POST",url,409,json=root)
        self.req("POST",url,json={"items":[{"id":asset["id"],"rev":asset["rev"]+1}], "confirm":True})
        groups = self.req("GET", "/trash/folders")["items"]
        self.assertEqual([(g["count"],g["can_forget"]) for g in groups],[(0,False),(0,True)])
        self.req("POST",url,400,json={**branch,"items":[]})
        self.req("POST",url,400,json={**branch,"confirm":False})
        self.req("POST",url,json=branch)
        self.req("POST",url,json=root)
        self.assertFalse(self.req("GET", "/trash/folders")["items"])

    def test_group_archive_conflicts_backup_and_independent_restores(self):
        parent = self.req("POST", "/folders", 201, json={"name":"A","color":"#123abc"})["id"]
        child = self.req("POST", "/folders", 201, json={"name":"B","parent":parent})["id"]
        target = {"folder":parent}
        preview = self.req("POST", "/trash/preview", json=target)
        a,b,c = [self.upload("/assets", {"name":name,"folder":child}, [(name+".txt", b"text")])
                 for name in ("one", "two", "three")]
        self.req("DELETE", "/assets/"+c["id"], json={"rev":c["rev"]})
        self.req("POST", "/trash", 409, json={**target,"token":preview["token"]})
        plan = self.req("POST", "/trash/preview", json=target)
        self.assertEqual((plan["groups"],plan["count"],plan["subgroups"]), (2,2,["B"]))
        receipt = self.req("POST", "/trash", json={**target,"token":plan["token"]})
        url = "/trash/folders/"+receipt["archive"]+"/restore"
        self.assertEqual(self.req("GET", "/info")["folders"], [])
        self.assertEqual(self.req("GET", "/trash/folders")["items"][0]["count"], 2)
        archive = self.root/"recycled.zip"
        with archive.open("wb") as stream:
            write_snapshot(self.lib, stream)
        copy = create_app(restore(archive, self.root/"restored")).test_client()
        self.assertEqual(copy.post(BASE+url, headers=H,json={}).json, {"id":parent})
        self.assertEqual(copy.get(BASE+"/assets?folder="+parent).json["total"], 2)
        self.req("POST", "/assets/"+a["id"]+"/restore", json={"rev":a["rev"]+1})
        other = self.req("POST", "/folders", 201, json={"name":"A"})["id"]
        self.req("POST", url, 409, json={})
        self.assertEqual(self.req("GET", "/trash/folders")["items"][0]["id"], receipt["archive"])
        self.req("DELETE", "/folders/"+other)
        self.assertEqual(self.req("POST", url, json={}), {"id":parent})
        by_id = {r["id"]:r for r in self.req("GET", "/info")["folders"]}
        self.assertEqual(by_id[child]["parent"], parent)
        self.assertEqual(by_id[parent]["color"].lower(), "#123abc")
        self.assertIsNone(self.req("GET","/assets/"+a["id"])["folder"])
        self.assertEqual(self.req("GET","/assets/"+b["id"])["folder"], child)
        self.assertEqual(self.req("GET","/assets?trash=1&folder="+child)["items"][0]["id"], c["id"])
        self.assertFalse(self.req("GET", "/trash/folders")["items"])

    def test_group_scopes_and_atomic_move(self):
        group=self.req("POST","/folders",201,json={"name":"设备"})["id"]
        child=self.req("POST","/folders",201,json={"name":"参考","parent":group})["id"]
        first=self.upload("/assets",{"name":"甲","tags":["图纸"]},[("a.txt",b"original")])
        second=self.req("POST","/assets",201,json={"name":"乙","folder":child})
        def ids(**params):
            return [a["id"] for a in self.req("GET","/assets",query_string=params)["items"]]
        self.assertEqual(ids(folder="unassigned",tag="图纸",q="a.txt"),[first["id"]])
        self.assertEqual(ids(folder=group),[second["id"]])
        self.assertEqual(ids(folder=group,include_children="0"),[])
        self.assertEqual(self.req("GET","/info")["unassigned"],1)
        self.req("GET","/assets?include_children=wrong",400)
        items=[{"id":a["id"],"rev":a["rev"]} for a in (first,second)]
        endpoint="/assets/move"
        self.req("POST",endpoint,400,json={"items":items})
        self.req("POST",endpoint,400,json={"folder":False,"items":items})
        self.req("POST",endpoint,404,json={"folder":"missing","items":items})
        self.req("POST",endpoint,400,json={"folder":group,"items":[items[0],items[0]]})
        self.req("POST",endpoint,428,json={"folder":group,"items":[items[0],{"id":second["id"]}]})
        self.req("POST",endpoint,409,json={"folder":group,"items":[items[0],items[1]|{"rev":-1}]})
        self.assertEqual(self.req("GET","/assets/"+first["id"])["rev"],first["rev"])
        self.assertEqual(ids(folder="unassigned"),[first["id"]])
        payload={"folder":group,"items":items}
        headers=H|{"Idempotency-Key":"move-1"}
        moved=self.req("POST",endpoint,json=payload,headers=headers)
        self.assertEqual(moved,{"folder":group,"moved":2,"unchanged":0})
        self.assertEqual(self.req("POST",endpoint,json=payload,headers=headers),moved)
        self.req("POST",endpoint,409,json=payload|{"folder":None},headers=headers)
        self.assertEqual(set(ids(folder=group,include_children="0")),{first["id"],second["id"]})
        after=self.req("GET","/assets/"+first["id"])
        self.assertEqual(after["versions"],first["versions"])
        self.assertEqual(after["rev"],first["rev"]+1)
        self.assertEqual(after["tags"],first["tags"])
        one=[{"id":after["id"],"rev":after["rev"]}]
        self.assertEqual(self.req("POST",endpoint,json={"folder":group,"items":one})["unchanged"],1)
        self.assertEqual(self.req("POST",endpoint,json={"folder":None,"items":one})["moved"],1)
        self.assertEqual(ids(folder="unassigned"),[first["id"]])
        current=self.req("GET","/assets/"+first["id"])
        trash=self.req("DELETE","/assets/"+first["id"],json={"rev":current["rev"]})
        self.req("POST",endpoint,409,json={"folder":child,"items":[{"id":trash["id"],"rev":trash["rev"]}]})
        self.assertEqual(ids(folder="unassigned"),[])
        self.assertEqual(ids(folder="unassigned",trash="1"),[first["id"]])
        self.assertEqual(self.req("GET","/info")["unassigned"],0)
        self.req("POST","/filters",201,json={"name":"本组","query":"folder="+group+"&include_children=0"})
        self.assertIn("include_children=0",self.req("GET","/info")["saved"][0]["query"])

    def test_static_website_and_failures(self):
        def archive(entries):
            out=io.BytesIO()
            with zipfile.ZipFile(out,"w") as z:
                for name,text in entries:z.writestr(name,text)
            return out.getvalue()
        data=archive([("nested/index.html","<p>demo</p>"),("nested/style.css","p{color:green}")])
        a=self.upload("/assets",{"name":"小站"},[("demo.zip",data)])
        self.assertEqual(a["kind"],"site")
        v=a["versions"][0]["id"]
        with self.c.get(BASE+"/versions/"+v+"/open/0",follow_redirects=True) as page:
            self.assertIn(b"<p>demo</p>",page.data)
            self.assertIn("sandbox allow-scripts",page.headers["Content-Security-Policy"])
        with self.c.get(BASE+"/view/"+v+"/0/nested/style.css") as css:
            self.assertEqual(css.data,b"p{color:green}")
        self.upload("/assets",{"name":"broken","kind":"site"},[("x.zip",archive([("notindex.md","x")]))],400)
        self.upload("/assets",{"name":"names"},[("x.txt",b"one"),("X.TXT",b"two")],400)
        self.assertFalse(self.lib.path(hashlib.sha256(b"one").hexdigest()).exists())
        self.assertFalse(list(self.lib.blobs.glob(".upload-*")))
        self.assertEqual(self.req("GET","/assets")["total"],1)
        empty=self.upload("/assets",{"name":"空文本"},[("empty.txt",b"")])
        self.assertEqual(empty["versions"][0]["files"][0]["size"],0)
        self.req("POST","/assets",403,headers={},json={"name":"upload"})
        self.req("POST","/assets",403,headers=H|{"Origin":"http://example.com"},json={"name":"upload"})
        shared=create_app(self.root/"data",shared=True).test_client()
        self.assertEqual(shared.get(BASE+"/assets").status_code,401)

    def test_v1_migration_backup_and_shared_reader(self):
        from assetlibrary.library import SCHEMA
        from assetlibrary.team import TEAM_TABLES
        from assetlibrary import team
        old=self.root/"old";old.mkdir()
        db=sqlite3.connect(old/"library.sqlite3")
        db.executescript(SCHEMA+TEAM_TABLES)
        data=b"previous";digest=hashlib.sha256(data).hexdigest()
        db.execute("INSERT INTO assets VALUES('old','旧版图像','图像','','','2025-01-01')")
        db.execute("INSERT INTO versions(id,asset,num,filename,digest,size,rights,note,created) VALUES('v','old',1,'photo.jpg',?,?,'unknown','','2025-01-01')",(digest,len(data)))
        db.execute("PRAGMA user_version=1");db.commit();db.close()
        archive=self.root/"v1.zip"
        table=(old/"library.sqlite3").read_bytes()
        with zipfile.ZipFile(archive,"w") as z:
            z.writestr("manifest.json",json.dumps({"format":"asset-team/1","database_sha256":hashlib.sha256(table).hexdigest()}))
            z.writestr("library.sqlite3",table);z.writestr("objects/"+digest,data)
        dest=restore(archive,self.root/"from-v1")
        app=create_app(dest,shared=True);lib=app.extensions["library"]
        with lib.connect(write=True) as conn:
            member=team.named(conn,"members",{"name":"read"})
            token=team.issue(conn,member)
        c=app.test_client()
        self.assertEqual(c.post("/api/session/exchange",headers=H,json={"token":token}).status_code,200)
        result=c.get(BASE+"/assets/old").json
        self.assertEqual(result["versions"][0]["files"][0]["name"],"photo.jpg")
        self.assertNotIn("path",result["versions"][0]["files"][0])
        self.assertIsNone(c.get(BASE+"/info").json["root"])
        self.assertEqual(c.post(BASE+"/assets",headers=H,json={"name":"新"}).status_code,403)
        self.assertEqual(c.get(BASE+"/assets?q=photo").json["total"],1)
