"""Exercise edge cases on a new copy of the tape sample. Never touches the active library."""
import argparse
import hashlib
import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary.backup import restore
from assetlibrary.web import create_app


def run(backup,output):
    report={}
    with tempfile.TemporaryDirectory(dir=output.resolve().parent) as scratch:
        home=Path(scratch)
        libpath=restore(backup,home/"库")
        app=create_app(libpath);lib=app.extensions["library"]
        def call(method,path,data=None,expect=200,headers=None):
            r=app.test_client().open(path,method=method,json=data,headers={"X-Library-Request":"1",**(headers or {})})
            assert r.status_code==expect,(method,path,r.status_code,r.get_data(as_text=True)[:300]);return r.json
        def get(path,**kwargs):return call("GET",path,**kwargs)
        def post(path,data,**kwargs):return call("POST",path,data,**kwargs)
        def new(path,data,**kwargs):return post(path,data,expect=201,**kwargs)
        work=get("/api/v2/works")["items"][0];wp="/api/v2/works/"+work["id"]
        snaps=get(wp+"/snapshots")["items"];v3=next(v["id"] for v in snaps if v["seq"]==3);v4=next(v["id"] for v in snaps if v["seq"]==4)
        snap="/api/v2/snapshots/"+v3;manifest=get(snap+"/manifest");shot=manifest["shots"][0]
        new("/api/v2/snapshots/"+v4+"/reviews",{"decision":"return","note":"留用引线旧版","expected_rev":get(wp)["rev"]})
        body={"expected_rev":get(wp)["rev"],"parent_snapshot_id":v3}
        def freeze(n):
            return app.test_client().post(wp+"/snapshots",json=body,headers={"X-Library-Request":"1","Idempotency-Key":"freeze-"+str(n)}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool: statuses=sorted(pool.map(freeze,range(2)))
        assert statuses==[201,409] and get(snap+"/manifest")==manifest
        report["A03"]={"parallel":statuses,"parent_retained":True}
        # Isolate one editor-only dependency in a derived work version.
        data=dict(manifest,expected_rev=get(wp)["rev"])
        item=next(f for f in data["files"] if f["mount"].endswith("graphics.css"));item["required_for"]=["editing"]
        newver=new(wp+"/snapshots",data);blob=lib.path(item["sha256"]);hidden=blob.with_suffix(".offline");blob.rename(hidden)
        try:
            availability=get("/api/v2/snapshots/"+newver["id"])["availability"]
            assert availability["playable"] and not availability["editable"] and availability["missing"][0]["mount"]==item["mount"]
        finally:hidden.rename(blob)
        report["A05"]=availability
        paths={}
        for purpose in ("managed","cache","backup","external"):
            path=home/purpose;path.mkdir()
            paths[purpose]=new("/api/v2/roots",{"purpose":purpose,"path":str(path),"name":"验收"+purpose})
        source=home/"external"/"部件.txt";source.write_bytes(b"shared component v1")
        payload=source.read_bytes();digest=hashlib.sha256(payload).hexdigest()
        member={"name":source.name,"size":len(payload),"sha256":digest}
        def ingest(mode,name,extras):
            job=new("/api/v2/imports",dict(source_mode=mode,name=name,kind="text",**extras))
            return post("/api/v2/imports/"+job["id"]+"/commit",{})
        opts={"files":[member],"root_id":paths["external"]["id"],"role":"component","source":"受控机械素材","range":"2.60-5.60"}
        managed=ingest("managed","双重授权的部件",opts);ext=ingest("referenced","双重授权的部件",opts)
        location=ingest("source_only","只记出处",{"source":"齿轮测绘笔记第七册","files":[]})
        assert get("/api/v2/assets?q=齿轮测绘笔记第七册")["items"][0]["id"]==location["asset_id"]
        assert (home/"managed/objects"/digest[:2]/digest).read_bytes()==payload
        assert lib.path(manifest["files"][0]["sha256"]).is_file()
        old=source.parent;renamed=home/"外链改名";old.rename(renamed);old.mkdir()
        relink="/api/v2/roots/"+paths["external"]["id"]+"/relink"
        post(relink,{"path":str(old)},expect=503);post(relink,{"path":str(renamed)})
        respath="/api/v2/resolve";libid=get("/api/v2/info")["library_id"]
        request={"library_id":libid,"members":[{"version_id":ext["version_id"],"part_key":source.name}]}
        assert post(respath,request)["items"][0]["sha256"]==digest
        (renamed/source.name).write_bytes(b"different original")
        post(respath,request,expect=409);(renamed/source.name).write_bytes(payload)
        report["A06_A08"]={"reference_changed_rejected":True,"library_identity":libid,"source_only_searchable":True,"managed_sha256":digest}
        writable={"source_mode":"managed","name":"取消测试","kind":"text","files":[member]}
        with patch("assetlibrary.storage.shutil.disk_usage",return_value=SimpleNamespace(free=0)):
            post("/api/v2/imports",writable,expect=507)
        job=new("/api/v2/imports",writable)
        call("DELETE","/api/v2/imports/"+job["id"],{})
        assert get("/api/v2/imports/"+job["id"])["state"]=="cancelled"
        assert not get("/api/v2/assets?q=取消测试")["items"];report["A07"]={"out_of_space":507,"cancelled_no_publication":True}
        # Scope a credential to one project; a different project has no visible assets.
        other=new("/api/projects",{"name":"独立未授权库内项目"})
        grant=new("/api/v2/agent-grants",{"project_id":other["id"]});auth={"Authorization":"Bearer "+grant["token"]}
        get(snap+"/manifest",expect=404,headers=auth)
        assert not get("/api/v2/assets?q=挂板",headers=auth)["items"]
        call("DELETE","/api/v2/agent-grants/"+grant["id"],{});get("/api/v2/info",expect=401,headers=auth)
        report["A17"]={"other_project":404,"after_revoke":401}
        from assetlibrary import team
        shared=create_app(libpath,shared=True)
        h={"X-Library-Request":"1"}
        rights="/api/v2/assets/"+managed["asset_id"]+"/versions/"+managed["version_id"]+"/rights"
        new(rights,{"audience":"internal","source_download":"owner","basis":"验收用内部许可"})
        for role in ("maker","viewer"):
            with lib.connect(write=True) as db:
                db.execute("INSERT INTO members VALUES(?,?,'member')",(role,role))
                token=team.issue(db,role)
            if role=="maker":
                new("/api/jobs",{"project":work["project_id"],"title":"工程取件验收","place":"出料端",
                    "kind":"镜头","scope":"internal","owner":role,"reviewer":"lead","priority":"normal"})
            c=shared.test_client()
            assert c.post("/api/session/exchange",headers=h,json={"token":token}).status_code==200
            assert c.get("/api/backup").status_code==403
            assert c.get("/api/v2/content/"+managed["version_id"]+"/"+member["name"]).status_code==403
            assert c.get("/api/v1/versions/"+managed["version_id"]+"/files/0").status_code==403
            metadata=c.get("/api/v1/assets/"+managed["asset_id"]).json["versions"][0]["files"][0]
            assert not {"source","path"}.intersection(metadata)
        report["A17"].update(shared_original=403,shared_backup=403,shared_paths="omitted")
        gfx=next(f for f in manifest["files"] if f["part_key"]=="graphics.js")
        intents=[("活动尺钩旧片 V001",True),("活动尺钩旧片 V002",True),("graphics.js",True),("卷尺旁白",True),
                 ("挂板镜头",True),("活动尺钩程序几何",True),("齿轮测绘笔记第七册",True),("2.60-5.60",True),("未登记的音色样本",False),("不存在的 STEP 装配",False)]
        from urllib.parse import urlencode
        matches={}
        for term,exists in intents:
            rows=get("/api/v2/assets?"+urlencode({"q":term,"limit":5}))["items"]
            assert bool(rows)==exists,term
            matches[term]=[r["name"] for r in rows]
            if term in ("graphics.js","齿轮测绘笔记第七册","2.60-5.60"):
                expected={"graphics.js":{gfx["asset_id"]},"齿轮测绘笔记第七册":{location["asset_id"]},
                          "2.60-5.60":{managed["asset_id"],ext["asset_id"]}}[term]
                assert expected <= {r["id"] for r in rows},term
            elif exists:
                assert term in matches[term],(term,matches[term])
        assert managed["asset_id"] in {r["id"] for r in get("/api/v2/assets?rights=internal&q=双重授权")["items"]}
        report["A12"]={"first_page_matches":matches}
        # Immutable receipts keep separate role, scope, and override evidence for each observed shot.
        newshots=[new(wp+"/shots",{"name":n,"expected_rev":get(wp)["rev"]})["id"] for n in ("挂板复用","静态外形")]
        sign={"version_id":gfx["version_id"],"part_key":gfx["part_key"],"sha256":gfx["sha256"]}
        members=[("animation",shot["shot_id"]),("animation",newshots[0]),("geometry",newshots[1])]
        for role,shotid in members:
            rq={"work_id":work["id"],"shot_id":shotid,"evidence":"declared","coverage":"只覆盖当前镜头","expected_rev":get(wp)["rev"],"members":[dict(sign,role=role)],"overrides":{"camera":shotid}}
            key={"Idempotency-Key":"receipt-"+shotid}
            assert new("/api/v2/receipts",rq,headers=key)["id"]==new("/api/v2/receipts",rq,headers=key)["id"]
            post("/api/v2/receipts",dict(rq,coverage="不同的声明"),headers=key,expect=409)
        hits=get("/api/v2/impact?"+urlencode({"version_id":gfx["version_id"],"role":"animation"}))["receipts"]
        assert {r["shot_id"] for r in hits}=={shot["shot_id"],newshots[0]}
        report["A13_A18"]={"isolated_animation_shots":2,"idempotent_receipts":True}
        # A frozen second work reuses exactly the same bytes, including after catalog trash.
        import time
        fields=get(snap+"/manifest")
        before=get("/api/v2/storage/usage")
        second=new("/api/v2/works",{"project_id":work["project_id"],"name":"副片"})
        second_url="/api/v2/works/"+second["id"]
        new(second_url+"/snapshots",dict(fields,shots=[],expected_rev=second["rev"]))
        after=get("/api/v2/storage/usage")
        assert after["work_logical"]-before["work_logical"]==sum(f["bytes"] for f in fields["files"])
        assert after["managed_bytes"]==before["managed_bytes"]
        asset="/api/v1/assets/"+gfx["asset_id"]
        call("DELETE",asset,{"rev":get(asset)["rev"]})
        cache=home/"cache/generated";cache.mkdir();(cache/"old.cache").write_bytes(b"cache")
        altered=cache/"changed.cache";altered.write_bytes(b"old")
        job=new("/api/v2/operations",{"type":"cleanup"})
        altered.write_bytes(b"changed after preflight")
        action="/api/v2/operations/"+job["id"]
        post(action+"/actions",{"action":"execute"},expect=202)
        for _ in range(150):
            result=get(action)
            if result["state"]=="committed":break
            time.sleep(.04)
        assert result["result"]["freed"]==5 and altered.exists() and get(snap)["availability"]["playable"]
        report["A11"]={"cleaned":result["result"],"single_physical_copy":True,"trash_logical":get("/api/v2/storage/usage")["trash_logical"]}
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
    print("Verified",list(report))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("backup",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();run(a.backup,a.output)

