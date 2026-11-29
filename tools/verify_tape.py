"""Exercise the work snapshot flow in a new isolated library, using original tape footage."""
import argparse
import copy
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary.web import create_app


def run(home, project, template):
    home.mkdir(parents=True,exist_ok=False)
    app=create_app(home/"library")
    c=app.test_client()
    headers={"X-Library-Request":"1"}
    def call(route,data=None,code=200,**kwargs):
        res=c.open(route,method="GET" if data is None else "POST",json=data,headers=headers,**kwargs)
        assert res.status_code==code,(route,res.status_code,res.get_data(as_text=True)[:500])
        return res.json
    def create_asset(name,parts,kind):
        ret=c.post("/api/v1/assets",headers=headers,data={"meta":json.dumps({"name":name,"kind":kind}),
                   "files":[(io.BytesIO(content),path) for path,content in parts]})
        assert ret.status_code==201,ret.data
        return ret.json
    model=json.loads(template.read_text(encoding="utf8"))
    project_id=call("/api/projects",{"name":"工具原理样片"},201)["id"]
    work=call("/api/v2/works",{"name":"活动尺钩","project_id":project_id},201)
    wp="/api/v2/works/"+work["id"]
    shot=call(wp+"/shots",{"name":"挂板与顶墙","expected_rev":1},201)["id"]
    base=Path(model["entry"]).parent.parent
    versions=[]
    for n in (1,2):
        folder=base/f"V{n:03d}"
        parts=[(f,(project/folder/f).read_bytes()) for f in ("index.html","film.js","model.js")]
        a=create_asset(f"活动尺钩旧片 V{n:03d}",parts,"site")
        members=[dict(mount=f,asset_id=a["id"],version_id=a["versions"][0]["id"],part_key=f,
                      role="web_entry" if f=="index.html" else "animation",required_for=["playback","editing"]) for f,_ in parts]
        versions.append(call(wp+"/snapshots",{"expected_rev":call(wp)["rev"],"files":members,"entry":"index.html",
                             "shots":[{"shot_id":shot,"mounts":[f for f,_ in parts],"timebase":{"num":1,"den":1000},"in_tick":0,"out_tick":24000}],
                             "note":"原工程历史版"},201))
    groups={}
    for f in model["files"]:
        data=(project/f["mount"]).read_bytes()
        assert len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"]
        groups.setdefault(f["asset_id"],[]).append((f["part_key"],data))
    mapping={key:create_asset(name,groups[key],kind) for key,name,kind in
             [("sample-gfx","部件引线与图形","other"),("sample-voice","卷尺旁白","audio"),
              ("sample-shot","挂板镜头","site"),("sample-model","活动尺钩程序几何","other")]}
    for f in model["files"]:
        asset=mapping[f["asset_id"]]
        f.update(asset_id=asset["id"],version_id=asset["versions"][0]["id"])
    model["shots"][0]["shot_id"]=shot
    v3=call(wp+"/snapshots",dict(model,expected_rev=call(wp)["rev"],note="随片锁定引线、模型、旁白与源工程。"),201)
    assert v3["seq"]==3
    snap="/api/v2/snapshots/"+v3["id"]
    before=c.get(snap+"/manifest").data
    call(snap+"/reviews",{"decision":"approve","expected_rev":call(wp)["rev"]},201)
    def deliver(locale,when):
        p=call("/api/v2/deliveries/preflight",{"snapshot_id":v3["id"],"locale":locale,"channel":"内部审片","scope":"editable","audience":"internal"},201)
        return call("/api/v2/deliveries",{"preflight_id":p["id"],"expected_rev":p["rev"],"delivered_at":when,
                                          "recipient":"内部试验席"},201)
    deliver("zh-CN","2026-11-23T08:00:00Z")
    latest=deliver("zh-CN","2026-11-25T08:00:00Z")
    deliver("en","2026-11-24T08:00:00Z")
    deliver("zh-CN","2026-11-21T08:00:00Z")
    last=wp+"/deliveries?locale=zh-CN&channel=内部审片&last_valid=true"
    assert call(last)["items"][0]["id"]==latest["id"]
    call("/api/v2/deliveries/"+latest["id"]+"/withdraw",{"expected_rev":call(wp)["rev"],"reason":"测试撤回较晚登记"},200)
    assert call(last)["items"][0]["delivered_at"].startswith("2026-11-23")
    gfx=mapping["sample-gfx"]
    new_parts=[(name,content+(b"\n/* isolated candidate */\n" if name=="graphics.js" else b"")) for name,content in groups["sample-gfx"]]
    res=c.post("/api/v1/assets/"+gfx["id"]+"/versions",headers=headers,data={"meta":json.dumps({"rev":gfx["rev"],"note":"隔离候选版本"}),
               "files":[(io.BytesIO(content),name) for name,content in new_parts]})
    assert res.status_code==201,res.data
    next_model=copy.deepcopy(model)
    for f in next_model["files"]:
        if f["asset_id"]==gfx["id"]:f["version_id"]=res.json["versions"][0]["id"]
    v4=call(wp+"/snapshots",dict(next_model,label="卷尺 V004",expected_rev=call(wp)["rev"],parent_snapshot_id=v3["id"],note="更新图形组件候选"),201)
    target=home/"复开旧版"
    library=call("/api/v2/info")
    call("/api/v2/checkouts",{"library_id":library["library_id"],"snapshot_id":v3["id"],"target":str(target.resolve())},201)
    for f in model["files"]:
        assert hashlib.sha256((target/f["mount"]).read_bytes()).hexdigest()==f["sha256"]
    assert c.get(snap+"/manifest").data==before
    sample=next(f for f in model["files"] if f["role"]=="runtime_core")
    path=app.extensions["library"].path(sample["sha256"])
    moved=path.with_suffix(".offline");path.rename(moved)
    try:
        unavailable=call(snap)["availability"]
        assert not unavailable["playable"] and unavailable["missing"][0]["mount"]==sample["mount"]
        assert call("/api/v2/checkouts",{"library_id":library["library_id"],"snapshot_id":v3["id"],
                    "target":str((home/"missing").resolve())},422)["code"]=="DEPENDENCY_MISSING"
        assert not (home/"missing").exists()
    finally:
        moved.rename(path)
    result={"library":library,"work_id":work["id"],"shot_id":shot,"v3":v3,"v4":v4,"original_files_verified":9,
            "v3_callouts_version":gfx["versions"][0]["id"],"missing_dependency_test":unavailable,
            "view":"/works/#"+work["id"]+"/"+v3["id"],"fixture":"隔离验收登记，实际源件来自卷尺工程"}
    (home/"receipt.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(home.resolve(),result["view"])


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("--project",type=Path,default=ROOT.parent/"3d-video-a")
    p.add_argument("--template",type=Path,default=ROOT/"docs/product/制作资产与作品版本/产品与工程交接V1/04-卷尺清单示例.json")
    args=p.parse_args()
    run(args.directory,args.project,args.template)

