"""Exercise the local demo through a clean Chromium browser profile."""
import argparse
import hashlib
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic, sleep

from playwright.sync_api import expect, sync_playwright


def check(base, captures=None):
    repo = Path(__file__).resolve().parents[1]
    sample = repo / "assetlibrary/demo"
    if captures:
        captures.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as profile, sync_playwright() as playwright:
        launch = {"headless": True, "viewport": {"width": 1216, "height": 820}, "args": ["--enable-unsafe-swiftshader"]}
        if os.name == "nt":
            chrome = Path(os.environ["ProgramFiles"]) / "Google/Chrome/Application/chrome.exe"
            if chrome.exists():
                launch["executable_path"] = str(chrome)
        ctx = playwright.chromium.launch_persistent_context(profile, **launch)
        p = ctx.pages[0]
        errors = []
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.set_default_timeout(10000)

        def click(name):
            p.get_by_role("button", name=name, exact=True).click()

        def show(name):
            p.get_by_role("link", name="查看 " + name, exact=True).click()

        def heading(name):
            expect(p.get_by_role("heading", name=name, exact=True)).to_be_visible()

        def screenshot(name):
            if captures:
                p.screenshot(path=captures / name, animations="disabled")

        def wait_for_reading(read):
            deadline = monotonic() + 8
            while not read():
                if monotonic() >= deadline:
                    raise AssertionError("The expected visible motion did not occur")
                sleep(0.08)

        p.goto(base + "#match")
        heading("全部资产")
        expect(p.locator(".asset-card")).to_have_count(6)
        for label in ("配资产", "组内交接", "下载离线版"):
            expect(p.get_by_text(label, exact=True)).to_have_count(0)
        actual = p.locator(".card-art img").evaluate_all(
            "images=>Promise.all(images.map(i=>i.decode().then(()=>i.naturalWidth>0))).then(x=>x.every(Boolean))")
        assert actual
        screenshot("资产库首页.png")
        click("列表视图")
        expect(p.locator(".list-row")).to_have_count(6)
        screenshot("资产文件列表.png")
        p.get_by_role("searchbox").fill("cylinder.glb")
        expect(p.locator(".list-row")).to_have_count(1)
        show("气动执行器")
        heading("气动执行器")
        expect(p.locator("#stage")).to_have_attribute("data-state","model",timeout=45000)
        print("Example GLB loaded", flush=True)
        v = p.locator("model-viewer")
        before = v.evaluate("v=>v.getCameraOrbit().theta")
        box = v.bounding_box()
        cx,cy = box["x"]+box["width"]/2,box["y"]+box["height"]/2
        p.mouse.move(cx,cy); p.mouse.down(); p.mouse.move(cx+85,cy+14,steps=10); p.mouse.up()
        wait_for_reading(lambda: abs(v.evaluate("v=>v.getCameraOrbit().theta")-before) > .01)
        screenshot("查看三维资产.png")
        p.get_by_role("button",name="cylinder.png",exact=False).click()
        expect(p.locator("#stage img")).to_be_visible()
        p.get_by_role("link",name="返回资产库",exact=False).click()
        click("缩略图视图")
        p.get_by_role("searchbox").fill("")
        show("瓶流挡停与放行")
        p.locator("video").evaluate("v=>{v.muted=true;return v.play()}")
        wait_for_reading(lambda: p.locator("video").evaluate("v=>v.currentTime") > .2)
        p.goto(base+"#catalog")
        click("新建资产组")
        p.get_by_label("资产组名称").fill("测试模型组")
        click("创建资产组")
        heading("测试模型组")
        click("新建资产")
        p.get_by_label("资产名称").fill("我的气缸")
        p.get_by_label("本机文件").set_input_files(str(sample/"cylinder.glb"))
        screenshot("新建资产.png")
        click("创建资产")
        heading("我的气缸")
        expect(p.locator("#stage")).to_have_attribute("data-state","model",timeout=45000)
        saved = p.url
        p.get_by_role("link",name="返回资产库",exact=False).click()
        cover=p.get_by_role("link",name="查看 我的气缸").locator("img")
        expect(cover).to_have_attribute("src", re.compile(r"^blob:"))
        assert cover.evaluate("i=>i.decode().then(()=>i.naturalWidth>0)")
        print("User GLB imported and opened", flush=True)
        # Restart Chromium with the same profile to check that file bytes survived.
        ctx.close()
        ctx = playwright.chromium.launch_persistent_context(profile, **launch)
        p = ctx.pages[0]
        p.on("pageerror", lambda err: errors.append(str(err)))
        p.goto(saved)
        heading("我的气缸")
        expect(p.locator("#stage")).to_have_attribute("data-state","model",timeout=45000)
        with p.expect_download() as dl:
            p.get_by_role("link",name="下载原文件",exact=False).click()
        actual = Path(dl.value.path()).read_bytes()
        assert hashlib.sha256(actual).digest()==hashlib.sha256((sample/"cylinder.glb").read_bytes()).digest()
        click("添加文件")
        p.get_by_label("本机文件").set_input_files({"name":"夹具说明.txt","mimeType":"text/plain","buffer":"资产读写验证".encode()})
        click("保存文件")
        expect(p.locator("#stage pre")).to_have_text("资产读写验证")
        click("编辑资产")
        p.get_by_label("资产名称").fill("改名后的气缸")
        click("保存修改")
        heading("改名后的气缸")
        p.get_by_role("link",name="返回资产库",exact=False).click()
        click("新建资产")
        p.get_by_label("资产名称").fill("空资产")
        click("创建资产")
        heading("这件资产还没有文件")
        click("添加第一个文件")
        p.get_by_label("本机文件").set_input_files(str(sample/"sensor.png"))
        click("保存文件")
        expect(p.locator("#stage img")).to_be_visible()
        p.set_viewport_size({"width":390,"height":844})
        p.goto(base+"#catalog")
        heading("全部资产")
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        click("新建资产组")
        p.get_by_label("资产组名称").fill("测试模型组")
        click("创建资产组")
        expect(p.get_by_role("alert")).to_contain_text("同名")
        click("取消")
        p.get_by_role("searchbox").fill("durian000")
        heading("没有找到匹配的资产")
        click("清除筛选")
        # A fresh profile viewport verifies the collection in the narrow right-hand panel.
        p.get_by_label("选择资产组").select_option(label="机械部件")
        expect(p.locator(".asset-card")).to_have_count(3)
        old_file=b"something from the former demo"
        old_digest=hashlib.sha256(old_file).hexdigest()
        legacy={"schema":1,"active":"old-group","groups":[{"id":"old-group","name":"旧组","packs":[{
            "id":"old-asset","name":"历史资料","entries":[{"id":"old-file","file":"previous.txt","sha256":old_digest,"bytes":len(old_file)}]}]}]}
        p.evaluate("(legacy)=>localStorage.setItem('asset-team.direction-demo.1',JSON.stringify(legacy))",legacy)
        p.goto(base+"#asset/old-group/old-asset")
        p.reload()
        heading("请关联原文件")
        click("选择原文件")
        p.get_by_label("选择本机原件").set_input_files({"name":"previous.txt","mimeType":"text/plain","buffer":b"wrong"})
        click("保存原件")
        expect(p.get_by_role("alert")).to_contain_text("不一致")
        p.get_by_label("选择本机原件").set_input_files({"name":"previous.txt","mimeType":"text/plain","buffer":old_file})
        click("保存原件")
        expect(p.locator("#stage pre")).to_have_text(old_file.decode())
        assert not errors, errors
        print("PASS both old entrances, grid/list, search, real GLB orbit, media playback, create group, import, reopen after browser restart, exact-byte download, rename, empty asset, attachment, mobile, duplicate group and no-results recovery.",flush=True)
        ctx.close()


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--url",default="http://127.0.0.1:8765/projects/asset-team/demo/browser-v1.html")
    parser.add_argument("--captures",type=Path)
    args=parser.parse_args()
    check(args.url,args.captures)

