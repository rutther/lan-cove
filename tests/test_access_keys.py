import io
import json
import tempfile
import time
import unittest
import zipfile
from unittest.mock import patch

from assetlibrary.web import create_app
from assetlibrary import team

HEAD={"X-Library-Request":"1"}


class AccessKeyTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app=create_app(tmp.name,shared=True,lan_browse=True)
        self.lib=self.app.extensions["library"]
        self.admin=self.app.test_client()
        self.visitor=self.app.test_client()
        self.other=self.app.test_client()
        with self.lib.connect(write=True) as db:
            token=team.issue(db,"lead")
        self.post(self.admin,"/api/session/exchange",{"token":token})
        self.parent=self.folder("设备")
        self.child=self.folder("泵",self.parent)
        self.private=self.folder("内部")
        self.payload=dict(name="外协",unit="month",duration=1,can_download=True,can_create=True,can_group=False,can_upload=False,all_folders=False,folders=[self.parent])

    def post(self,c,path,data,status=200):
        r=c.post(path,json=data,headers=HEAD)
        self.assertEqual(r.status_code,status,r.json)
        return r.json

    def folder(self,name,parent=None):
        return self.post(self.admin,"/api/v1/folders",dict(name=name,parent=parent),201)["id"]

    def upload(self,c,folder,status=201):
        r=c.post("/api/v1/assets",data={"meta":json.dumps({"name":"demo","folder":folder,"tags":[folder] if folder else []}),
               "files":(io.BytesIO(b"content"),"part.txt")},headers=HEAD)
        self.assertEqual(r.status_code,status,r.json)
        return r.json

    def test_loopback_sharing_reports_actual_bind(self):
        policy = self.admin.get("/api/access/keys").json
        self.assertTrue(policy["shared"])
        self.assertFalse(policy["lan_bound"])

    def test_recycle_requires_owner_and_does_not_revive_access(self):
        key = self.post(self.admin, "/api/access/keys", self.payload, 201)
        self.post(self.visitor, "/api/access/login", {"code":key["code"]})
        url = "/api/v1/trash"
        target = {"folder":self.parent}
        plan = self.post(self.admin, url+"/preview", target)
        self.assertEqual(plan["grants"], 1)
        data = {**target, "token":plan["token"]}
        for client in (self.visitor, self.other):
            self.post(client, url+"/preview", target, 403)
            self.post(client, url, data, 403)
            self.assertEqual(client.get(url+"/folders").status_code, 403)
        archive = self.post(self.admin, url, data)["archive"]
        restore = url+"/folders/"+archive+"/restore"
        for client in (self.visitor, self.other):
            self.post(client, restore, {}, 403)
        self.post(self.admin, restore, {})
        self.assertFalse(self.visitor.get("/api/v1/info").json["folders"])

    def test_scene_navigation_and_package_respect_model_scope(self):
        def add(meta,files):
            response=self.admin.post("/api/v1/assets",headers=HEAD,data={
                "meta":json.dumps(meta),"files":[(io.BytesIO(content),name) for name,content in files]})
            self.assertEqual(response.status_code,201,response.json)
            return response.json
        model=add(dict(name="私有模型",folder=self.private),[("part.glb",b"model")])
        part=dict(asset=model["id"],version=model["version"],ordinal=0,name="设备",id="pump",
                  position=[0,0,0],rotation=[0,0,0],scale=[1,1,1])
        files=[("scene.json",json.dumps(dict(format="asset-team.scene/1",instances=[part])).encode())]
        scene=add(dict(name="场景",kind="scene",folder=self.child),files)
        add(dict(name="未公开场景",kind="scene",folder=self.private),files)
        key=self.post(self.admin,"/api/access/keys",self.payload,201)
        self.post(self.visitor,"/api/access/login",{"code":key["code"]})
        self.assertEqual(self.visitor.get("/api/v1/info").json["scene_counts"],{self.child:1})
        mine=self.visitor.get("/api/v1/assets?kind=scene&sort=size-desc").json
        self.assertEqual([(s["id"],s["bytes"]) for s in mine["items"]],[(scene["id"],len(files[0][1]))])
        self.assertEqual(self.admin.get("/api/v1/assets?kind=scene").json["items"][0]["bytes"],len(files[0][1])+5)
        path="/api/v1/versions/"+scene["version"]+"/scene-package"
        for suffix in ("","?check=1"):
            self.assertEqual(self.visitor.get(path+suffix).status_code,403)
        self.assertEqual(self.admin.get(path+"?check=1").json,{"models":1})

    def test_visible_paths_start_at_granted_root(self):
        leaf=self.folder("样例",self.child)
        key=self.post(self.admin,"/api/access/keys",dict(self.payload,folders=[self.child]),201)
        self.post(self.visitor,"/api/access/login",{"code":key["code"]})
        def paths(client):
            return {f["id"]: f["path"] for f in client.get("/api/v1/info").json["folders"]}
        self.assertEqual(paths(self.visitor),{self.child:["泵"],leaf:["泵","样例"]})
        self.assertEqual(paths(self.admin)[leaf],["设备","泵","样例"])

    def test_scene_package_exports_only_used_visible_group_colors(self):
        for folder, name, parent, color in [(self.parent,"设备",None,"#111111"),
                                             (self.child,"泵",self.parent,"#222222"),
                                             (self.private,"内部",None,"#333333")]:
            response=self.admin.patch("/api/v1/folders/"+folder,headers=HEAD,json={
                "color":color,"previous":{"name":name,"parent":parent,"color":None}})
            self.assertEqual(response.status_code,200,response.json)
        leaf=self.folder("样例",self.child)
        def add(name, kind, folder, filename, content):
            response=self.admin.post("/api/v1/assets",headers=HEAD,data={
                "meta":json.dumps(dict(name=name,kind=kind,folder=folder)),"files":(io.BytesIO(content),filename)})
            self.assertEqual(response.status_code,201,response.json)
            return response.json
        model=add("模型","model",leaf,"pump.glb",b"model")
        item=dict(id="one",name="水泵",asset=model["id"],version=model["version"],ordinal=0,
                  position=[0,0,0],rotation=[0,0,0],scale=[1,1,1])
        scene=add("场景","scene",self.child,"scene.json",json.dumps(dict(format="asset-team.scene/1",instances=[item])).encode())
        key=self.post(self.admin,"/api/access/keys",dict(self.payload,folders=[self.child]),201)
        self.post(self.visitor,"/api/access/login",{"code":key["code"]})
        with self.visitor.get("/api/v1/versions/"+scene["version"]+"/scene-package") as response:
            self.assertEqual(response.status_code,200)
            with zipfile.ZipFile(io.BytesIO(response.data)) as archive:
                groups=json.loads(archive.read("scene-package.json"))["storageGroups"]
        ref=json.dumps([model["id"],model["version"],0],separators=(",",":"))
        self.assertEqual(groups,{"scene":["泵"],"assets":{ref:["泵","样例"]},
            "colors":{"scene":["#222222"],"assets":{ref:["#222222",None]}}})

    def test_scoped_lifecycle(self):
        public=self.upload(self.admin,self.child)
        private=self.upload(self.admin,self.private)
        self.assertEqual(self.visitor.get("/api/v1/assets").json["total"],2)
        self.post(self.admin,"/api/access/policy",{"required":True})
        self.assertEqual(self.visitor.get("/api/v1/assets").status_code,401)
        key=self.post(self.admin,"/api/access/keys",self.payload,201)
        code=key["code"]
        self.assertRegex(code,r"^(?=.*[A-Z])(?=.*[0-9])[A-Z0-9!@#$%*+\-]{8}$")
        self.assertEqual(sum(not c.isalnum() for c in code),1)
        for browser in [self.visitor,self.other]:
            self.post(browser,"/api/access/login",{"code":code.lower()})
        info=self.visitor.get("/api/v1/info").json
        self.assertFalse(info["can_manage"])
        self.assertFalse(info["can_upload"])
        self.assertEqual(info["counts"],{"text":1})
        self.assertEqual({f["id"] for f in info["folders"]},{self.parent,self.child})
        self.assertEqual([t["name"] for t in info["tags"]],[self.child])
        self.assertEqual(self.visitor.get("/api/v1/assets?limit=1&offset=1").json["total"],1)
        for path in ["/api/v1/assets/"+private["id"],"/api/v1/versions/"+private["version"]+"/files/0",
                     "/api/v1/assets?trash=1","/api/v2/dependency-tree","/api/access/keys","/api/desk"]:
            self.assertEqual(self.visitor.get(path).status_code,403,path)
        with self.visitor.get("/api/v1/versions/"+public["version"]+"/files/0") as r:
            self.assertEqual(r.data,b"content")
        self.upload(self.visitor,self.child,403)
        self.post(self.visitor,"/api/access/keys",self.payload,403)
        endpoint="/api/access/keys/"+key["id"]
        self.assertEqual(self.post(self.admin,endpoint+"/reveal",{})["code"],code)
        self.post(self.visitor,endpoint+"/reveal",{},403)
        self.assertNotIn("code",self.admin.get("/api/access/keys").json["items"][0])
        self.assertEqual(self.admin.patch(endpoint,json={"name":"项目组"},headers=HEAD).status_code,200)
        self.assertEqual(self.visitor.get("/api/v1/info").json["member_name"],"项目组")
        self.assertTrue(self.admin.get("/api/access/keys").json["items"][0]["last_used"])
        self.assertEqual(self.admin.patch(endpoint,json={"revoke":True},headers=HEAD).status_code,200)
        self.post(self.admin,endpoint+"/reveal",{},409)
        for browser in [self.visitor,self.other]:
            self.assertEqual(browser.get("/api/v1/assets").status_code,401)
            self.post(browser,"/api/access/login",{"code":code},403)

    def test_upload_scope_duration_and_expiry(self):
        for duration,unit in [(0,"hour"),(2,"year"),(None,"day")]:
            self.post(self.admin,"/api/access/keys",dict(self.payload,duration=duration,unit=unit),400)
        key=self.post(self.admin,"/api/access/keys",dict(self.payload,can_upload=True,unit="hour"),201)
        self.post(self.visitor,"/api/access/login",{"code":key["code"]})
        item=self.upload(self.visitor,self.child)
        self.upload(self.visitor,self.private,403)
        self.upload(self.visitor,None,403)
        self.assertEqual(self.visitor.delete("/api/v1/assets/"+item["id"],json={"rev":item["rev"]},headers=HEAD).status_code,403)
        with patch("assetlibrary.access_keys.time.time",return_value=key["expires"]+1):
            self.assertEqual(self.visitor.get("/api/v1/assets").status_code,401)
        all_key=self.post(self.admin,"/api/access/keys",dict(self.payload,all_folders=True,can_upload=True,folders=[]),201)
        self.post(self.visitor,"/api/access/login",{"code":all_key["code"]})
        self.upload(self.visitor,None)
        self.upload(self.visitor,self.private)
        self.assertEqual(self.visitor.get("/api/v1/assets").json["total"],3)


    def test_owner_and_independent_permissions(self):
        local=dict(base_url="http://127.0.0.1",headers=HEAD)
        cred={"username":"owner","password":"test-passphrase"}
        self.assertEqual(self.admin.post("/api/access/owner-login",json=cred,**local).status_code,403)
        lib=self.lib
        with lib.connect(write=True) as db:
            token=team.issue(db,"lead")
        owner=self.app.test_client()
        owner.post("/api/session/exchange",json={"token":token},**local)
        self.assertEqual(owner.post("/api/access/owner",json=cred,**local).status_code,200)
        remote=dict(base_url="http://localhost",headers=HEAD,environ_overrides={"REMOTE_ADDR":"192.168.1.70"})
        self.assertEqual(self.other.post("/api/access/owner-login",json=cred,**remote).status_code,200)
        self.assertEqual(self.other.get("/api/access/keys",**remote).status_code,200)
        self.assertEqual(self.other.post("/api/access/owner",json=cred,**remote).status_code,403)
        end_sessions={"sign_out_all":True}
        self.assertEqual(self.other.post("/api/access/owner",json=end_sessions,**remote).status_code,403)
        self.assertEqual(owner.get("/api/access/owner",**local).json["sessions"],1)
        self.assertEqual(owner.post("/api/access/owner",json=end_sessions,**local).status_code,200)
        self.assertEqual(owner.get("/api/access/owner",**local).json["sessions"],0)
        self.assertEqual(self.other.post("/api/access/owner-login",json=cred,**remote).status_code,200)
        owner.post("/api/access/owner",json={"disable":True},**local)
        self.assertNotEqual(self.other.get("/api/access/keys",**remote).status_code,200)
        item=self.upload(self.admin,self.child)
        key=self.post(self.admin,"/api/access/keys",dict(self.payload,can_download=False,can_group=True,can_create=False),201)
        self.post(self.visitor,"/api/access/login",{"code":key["code"]})
        self.assertEqual(self.visitor.get("/api/v1/assets/"+item["id"]).status_code,200)
        self.assertEqual(self.visitor.get("/api/v1/versions/"+item["version"]+"/files/0?inline=1").status_code,403)
        self.post(self.visitor,"/api/v1/folders",{"name":"child","parent":self.child},201)
        self.post(self.visitor,"/api/v1/folders",{"name":"escape","parent":self.private},403)
        self.post(self.visitor,"/api/v1/folders",{"name":"top"},403)
        self.post(self.visitor,"/api/v1/assets",{"name":"blocked","folder":self.child},403)

