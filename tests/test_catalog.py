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

    def test_scene_instances_pin_source_and_preserve_history(self):
        model = self.upload("/assets", {"name": "传感器"}, [("sensor.glb", b"model")])
        source = model["versions"][0]["id"]
        instance = dict(id="inlet", name="入口", asset=model["id"], version=source, ordinal=0,
                        position=[0, 0, 0], rotation=[0, 0, 0], scale=[1, 1, 1])
        items = [instance, dict(instance, id="outlet", name="出口")]
        def files():
            return [("scene.json", json.dumps({"format":"asset-team.scene/1", "instances":items}).encode())]
        scene = self.upload("/assets", {"kind":"scene", "name":"工位"}, files())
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
        newer = self.upload(path, rev, files())
        self.upload(path, rev, files(), 409)
        for vid, expected in [(first, 0), (newer["versions"][0]["id"], 1)]:
            with self.c.get(BASE+"/versions/"+vid+"/files/0") as response:
                saved = json.loads(response.data)["instances"]
            self.assertEqual([row["version"] for row in saved], [source,source])
            self.assertEqual([row["position"][0] for row in saved], [0,expected])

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
