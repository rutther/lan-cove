"""Exercise actual home ZIP downloads, native File drops and write receipts in two disposable libraries."""
import argparse
import hashlib
import io
import json
import logging
import sys
import tempfile
import threading
import zipfile
from contextlib import ExitStack
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary.maintenance import directory_report
from assetlibrary.web import create_app


def service(root, stack):
    app=create_app(root)
    server=make_server("127.0.0.1",0,app,threaded=True)
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    stack.callback(server.server_close)
    stack.callback(server.shutdown)
    return app,"http://127.0.0.1:"+str(server.server_port)


def asset(client,name,kind,files,folder=None):
    r=client.post("/api/v1/assets",headers={"X-Library-Request":"1"},data={
        "meta":json.dumps(dict(name=name,folder=folder,kind=kind)),
        "files":[(io.BytesIO(data),filename) for filename,data in files]})
    assert r.status_code==201,r.json
    return r.json


def seed(app):
    client=app.test_client()
    folders=[]
    for name,color in [("装配","#1955cc"),("说明","#aa5522")]:
        r=client.post("/api/v1/folders",headers={"X-Library-Request":"1"},json=dict(name=name,color=color))
        folders.append(r.json["id"])
    geometry=(ROOT/"assetlibrary/demo/sensor.glb").read_bytes()
    model=asset(client,"同名泵","model",[("note.txt",b"notes"),("parts/pump.glb",geometry)],folders[0])
    doc=asset(client,"说明文档","text",[("one.txt",b"notes"),("sub/two.txt",b"instructions")],folders[1])
    part=dict(id="pump",name="进水口",asset=model["id"],version=model["version"],ordinal=1,
              position=[3,2,1],rotation=[0,.5,0],scale=[1,2,1],systemPath=["生产线","动力"])
    manifest=dict(format="asset-team.scene/1",instances=[part,dict(part,id="two",name="排水口",position=[-2,0,3])])
    scene=asset(client,"场景甲","scene",[("scene.json",json.dumps(manifest).encode())],folders[0])
    other=asset(client,"保留场景","scene",[("scene.json",json.dumps(manifest).encode())],folders[1])
    return model,doc,scene,other,manifest


def drop(page,path):
    """The browser supplies a real File handle even for the 489 MB legacy ZIP."""
    carrier=page.evaluate_handle("""() => {const i=document.createElement('input');i.type='file';
      i.id='qa-native-file';i.hidden=true;document.body.append(i);return i}""")
    carrier.as_element().set_input_files(path)
    carrier.evaluate("""el=>{const dt=new DataTransfer();dt.items.add(el.files[0]);
      window.dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}));el.remove()}""")
    carrier.dispose()


def inspect(page, path, scenes, assets):
    drop(page,path)
    dialog=page.locator("#scene-import-dialog")
    expect(dialog.locator("[data-cmd=scenes]")).to_contain_text(str(scenes),timeout=120000)
    expect(dialog.locator("[data-cmd=assets]")).to_contain_text(str(assets))
    expect(dialog.locator(".imp-head")).to_contain_text(path.name)
    return dialog


def commit(page,dialog):
    dialog.locator("[data-cmd=locations]").click()
    with page.expect_response(lambda r:r.url.endswith("/api/v1/scene-import"),timeout=300000) as response:
        dialog.locator("[data-cmd=commit]").click()
    res=response.value
    assert res.status==201,res.text()
    expect(dialog.locator("h3")).to_have_text("导入完成")
    dialog.locator("[data-cmd=close]").click()
    return res.json()


def run(args):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    evidence = Path(args.evidence) if args.evidence else None
    if evidence:
        evidence.mkdir(parents=True,exist_ok=True)
    def capture(page,name):
        if evidence:
            page.screenshot(path=evidence/(name+".png"))
    measurements = {}
    with tempfile.TemporaryDirectory(prefix="lancove-transfer-") as temp, sync_playwright() as pw, ExitStack() as stack:
        root=Path(temp)
        source,a=service(root/"sender",stack)
        receiver,b=service(root/"receiver",stack)
        model,doc,scene,other,manifest=seed(source)
        browser=pw.chromium.launch(executable_path=args.chrome,headless=True,
                                   args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"])
        stack.callback(browser.close)
        page=browser.new_page(accept_downloads=True,viewport={"width":1208,"height":850})
        page.goto(a+"/")
        page.locator("[data-act=list]").click()
        page.locator("[data-act=pick]").click()
        for entry in (scene,model,doc):
            page.locator('[data-pick="'+entry["id"]+'"]').check(force=True)
        with page.expect_download() as download:
            page.locator("#download-picked").click()
        path=root/download.value.suggested_filename
        download.value.save_as(path)
        with zipfile.ZipFile(path) as outer:
            index=json.loads(outer.read("selection-package.json"))
        assert len(index["scenes"])==1 and len(index["assets"])==2,index
        page.goto(b+"/#/?kind=scene")
        expect(page.locator("[data-act=scene-import]")).to_be_visible()
        dialog=inspect(page,path,1,2)
        dialog.locator("[data-cmd=assets]").click()
        expect(dialog.locator("[data-m]:disabled")).to_have_count(1)
        extra=dialog.locator("[data-m]:enabled")
        extra.uncheck()
        expect(dialog.locator(".imp-foot")).to_contain_text("1 项资产")
        extra.check()
        page.evaluate("LanCoveI18n.setLanguage('en')")
        expect(dialog.locator("h2")).to_have_text("Import scene")
        expect(dialog.locator(".imp-foot")).to_contain_text("Shared files counted once")
        expect(dialog.locator(".imp-row summary").filter(has_text="说明文档")).to_have_count(1)
        capture(page,"07-english-selection")
        page.evaluate("LanCoveI18n.setLanguage('zh-CN')")
        capture(page,"01-mixed-assets")
        first=commit(page,dialog)
        assert len(first["assets"])==2 and len(first["scenes"])==1,first
        target=receiver.test_client()
        assets={target.get("/api/v1/assets/"+r["id"]).json["name"]:r for r in first["assets"]}
        def current(client,key):
            return client.get("/api/v1/assets/"+key).json
        pump=current(target,assets["同名泵"]["id"])
        text=current(target,assets["说明文档"]["id"])
        for remote,local in [(model,pump),(doc,text)]:
            triples=lambda m:[(f["name"],f["digest"],f["size"]) for f in m["versions"][0]["files"]]
            assert triples(remote)==triples(local)
        move=target.post("/api/v1/assets/move",headers={"X-Library-Request":"1"},
                         json={"folder":text["folder"],"items":[{"id":pump["id"],"rev":pump["rev"]}]})
        assert move.status_code==200,move.json
        imported=current(target,first["scenes"][0]["id"])
        with target.get("/api/v1/versions/"+imported["version"]+"/files/0") as res:
            received=json.loads(res.data)
        assert received==dict(manifest,instances=[dict(i,asset=pump["id"],version=pump["version"]) for i in manifest["instances"]])
        def view_scene(origin,record,count):
            page.goto(origin+"/library-ui/scene.html?asset="+record["id"]+"&version="+record["version"])
            expect(page.locator("#count")).to_have_text(str(count),timeout=90000)
            expect(page.locator("#add")).to_be_enabled(timeout=90000)
            expect(page.locator("#missing")).to_be_hidden()
            expect(page.locator("#canvas canvas").first).to_be_visible()
        view_scene(b,imported,2)
        capture(page,"05-receiver-moved-model")
        view_scene(a,other,2)
        page.goto(b+"/#/?kind=scene")
        expect(page.locator("[data-act=scene-import]")).to_be_visible()
        with source.test_client().get("/api/v1/versions/"+other["version"]+"/scene-package?check=1") as res:
            assert res.json=={"models":1}
        # File previews must use the available CSS width, even when the render buffer is 1920px.
        with source.test_client().get("/api/v1/versions/"+other["version"]+"/scene-package") as res:
            with zipfile.ZipFile(io.BytesIO(res.data)) as archive:
                archive.extractall(root/"portable")
        preview=browser.new_page(viewport={"width":1060,"height":800},device_scale_factor=1.5,offline=True)
        preview.goto((root/"portable"/"打开场景.html").as_uri())
        preview.locator("#choose input").set_input_files(root/"portable"/"models")
        expect(preview.get_by_role("status")).to_contain_text("已加载 2 / 2",timeout=30000)
        for width in (1060,510,1300):
            preview.set_viewport_size({"width":width,"height":800})
            preview.wait_for_function("""() => {
                const canvas=document.querySelector("#canvas canvas");
                return canvas.clientWidth===innerWidth && canvas.getBoundingClientRect().bottom<=innerHeight
                    && document.documentElement.scrollWidth===innerWidth && canvas.clientHeight>0;
            }""")
        preview.close()
        second=commit(page,inspect(page,path,1,2))
        assert not second["assets"] and not second["scenes"] and second["newFileBytes"]==0,second
        assert any(r["id"]==pump["id"] and r["folder"]==text["folder"] for r in second["reused"])
        page.goto(b+"/#/")
        page.locator("[data-act=list]").click()
        page.locator("[data-act=pick]").click()
        page.locator("#pick-all").check()
        with page.expect_download() as returning:
            page.locator("#download-picked").click()
        back=root/"return.zip"
        returning.value.save_as(back)
        page.goto(a+"/#/?kind=scene")
        expect(page.locator("[data-act=scene-import]")).to_be_visible()
        returned=commit(page,inspect(page,back,1,2))
        assert {r["id"] for r in returned["reused"]}=={model["id"],doc["id"]},returned
        assert [r["id"] for r in returned["reusedScenes"]]==[scene["id"]],returned
        assert returned["newFileBytes"]==0 and not returned["scenes"] and not returned["assets"],returned
        page.goto(a+"/#/")
        page.locator("[data-act=list]").click()
        page.locator("[data-act=pick]").click()
        page.locator('[data-pick="'+doc["id"]+'"]').check()
        with page.expect_download() as single:
            page.locator("#download-picked").click()
        document_only=root/"documents.zip"
        single.value.save_as(document_only)
        page.goto(b+"/#/?kind=scene")
        expect(page.locator("[data-act=scene-import]")).to_be_visible()
        alone=commit(page,inspect(page,document_only,0,1))
        assert not alone["scenes"] and alone["reused"][0]["id"]==text["id"] and alone["newFileBytes"]==0,alone
        linked_dir=root/"external-files"
        linked_dir.mkdir()
        external=linked_dir/"supplier.txt"
        external.write_bytes(b"verified external contents")
        client=source.test_client()
        def storage_post(endpoint,data):
            res=client.post("/api/v2/"+endpoint,headers={"X-Library-Request":"1"},json=data)
            assert res.status_code in (200,201),res.json
            return res.json
        registered=storage_post("roots",dict(path=str(linked_dir),purpose="external"))
        job=storage_post("imports",dict(name="外部说明",kind="text",source_mode="referenced",root_id=registered["id"],
            files=[dict(name=external.name,size=external.stat().st_size,sha256=hashlib.sha256(external.read_bytes()).hexdigest())]))
        linked=storage_post("imports/"+job["id"]+"/commit",{})
        page.goto(a+"/#/")
        page.locator("[data-act=list]").click()
        page.locator("[data-act=pick]").click()
        page.locator('[data-pick="'+linked["asset_id"]+'"]').check()
        with page.expect_download() as selected_file:
            page.locator("#download-picked").click()
        originals=root/"external.zip"
        selected_file.value.save_as(originals)
        with zipfile.ZipFile(originals) as zipped:
            entry=json.loads(zipped.read("selection-package.json"))["assets"][0]
            assert zipped.read(entry["dir"]+"/"+external.name)==external.read_bytes()
            assert not any("原件位置说明" in n for n in zipped.namelist())
        page.goto(b+"/#/?kind=scene")
        expect(page.locator("[data-act=scene-import]")).to_be_visible()
        brought=commit(page,inspect(page,originals,0,1))
        assert len(brought["assets"])==1 and brought["newFileBytes"]==external.stat().st_size,brought
        demo_path = Path(args.demo).resolve() if args.demo else ROOT/"design/storage-rethink/scene-import.html"
        if args.demo and not demo_path.is_file():
            raise FileNotFoundError(demo_path)
        if demo_path.is_file():
            page.goto(demo_path.as_uri())
            expect(page.locator("[data-open-import]")).to_be_visible()
            demo=inspect(page,path,1,2)
            capture(page,"02-offline-mixed-preview")
            demo.locator("[data-cmd=locations]").click()
            demo.locator("[data-cmd=commit]").click()
            expect(demo.locator("h3")).to_have_text("模拟导入完成")
        print("Mixed ZIP:",path.stat().st_size,"bytes; added objects:",first["newFileBytes"],"bytes; repeat:",second["newFileBytes"])
        measurements["mixed"]={"archiveBytes":path.stat().st_size,"firstNewFileBytes":first["newFileBytes"],
            "repeatNewFileBytes":second["newFileBytes"],"returnNewFileBytes":returned["newFileBytes"],
            "returnReusedAssets":len(returned["reused"]),"returnReusedScenes":len(returned["reusedScenes"]),
            "documentOnlyReused":len(alone["reused"]),"preservedOrdinal":received["instances"][0]["ordinal"],
            "externalOriginalBytes":brought["newFileBytes"]}
        if args.legacy:
            old=Path(args.legacy).resolve()
            if demo_path.is_file():
                demo.locator("[data-cmd=close]").click()
                demo=inspect(page,old,19,129)
                capture(page,"03-offline-legacy-preview")
                demo.locator("[data-cmd=locations]").click()
                demo.locator("[data-cmd=commit]").click()
                expect(demo.locator("h3")).to_have_text("模拟导入完成")
            page.goto(b+"/#/?kind=scene")
            expect(page.locator("[data-act=scene-import]")).to_be_visible()
            # Exercise the real browser fallback that LAN HTTP needs without changing the host's network mode.
            page.evaluate("Object.defineProperty(crypto,'subtle',{value:undefined,configurable:true})")
            old_first=commit(page,inspect(page,old,19,129))
            assert page.evaluate("typeof window.sha256==='function'")
            page.evaluate("delete crypto.subtle")
            legacy_again=inspect(page,old,19,129)
            capture(page,"04-library-legacy-preview")
            old_second=commit(page,legacy_again)
            assert (len(old_first["scenes"]),len(old_first["assets"]))==(19,129)
            assert (len(old_second["reusedScenes"]),len(old_second["reused"]),old_second["newFileBytes"])==(19,129,0)
            factory=current(target,old_first["scenes"][0]["id"])
            with target.get("/api/v1/versions/"+factory["version"]+"/files/0") as response:
                actual_instances=len(json.loads(response.data)["instances"])
            view_scene(b,factory,actual_instances)
            capture(page,"06-legacy-rendered-scene")
            print("Legacy ZIP:",old.stat().st_size,"bytes; added objects:",old_first["newFileBytes"],"bytes")
            with old.open("rb") as original:
                checksum=hashlib.file_digest(original,"sha256").hexdigest()
            measurements["legacy"]={"archiveBytes":old.stat().st_size,"sha256":checksum,
                "scenes":len(old_first["scenes"]),"assets":len(old_first["assets"]),
                "firstNewFileBytes":old_first["newFileBytes"],"repeatNewFileBytes":old_second["newFileBytes"],
                "reopenedSceneInstances":actual_instances}
        report=directory_report(receiver.extensions["library"])
        print("Integrity:",report)
        assert report["objects_verified"]>=4,report
        if evidence:
            (evidence/"results.json").write_text(json.dumps(dict(measurements,integrity=report),indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--chrome")
    parser.add_argument("--demo",help="local offline scene-import demonstrator")
    parser.add_argument("--legacy",help="previously exported 19-scene package")
    parser.add_argument("--evidence",help="write the observed sizes and actual screenshots here")
    run(parser.parse_args())
