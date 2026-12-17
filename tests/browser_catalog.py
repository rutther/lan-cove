"""Exercise the shipped media UI in an isolated real browser and temporary file library."""
import argparse
import hashlib
import json
import zipfile
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]


class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def translate_path(self,path):
        return super().translate_path(path.removeprefix("/projects/asset-team"))


def open_filters(page):
    disclosure = page.locator(".filter-disclosure")
    if disclosure.get_attribute("open") is None:
        disclosure.locator("summary").click()


def check_group_filters(page):
    nav=page.get_by_role("navigation",name="资产导航")
    branch=lambda name:nav.get_by_role("button",name=name,exact=True)
    group=lambda name:nav.get_by_role("link",name=name,exact=True)
    field=page.locator("#folder")
    count=page.locator("#result-count")
    active=nav.locator(".tree-link[aria-current=page]")
    equipment="工业设备"
    line=equipment+" / 输送线"
    parts=line+" / 机械部件"
    drawings=line+" / 图纸与图像"
    page.set_viewport_size({"width":1162,"height":1074})

    branch("收起工业设备").press("Enter")
    expect(group("机械部件")).to_be_hidden()
    expect(count).to_have_text("10 项资产")
    page.reload()
    expect(branch("展开工业设备")).to_have_attribute("aria-expanded","false")
    open_filters(page)
    field.select_option(label=parts)
    expect(active).to_have_text("机械部件")
    expect(group("机械部件")).to_be_visible()
    expect(count).to_have_text("3 项资产")
    trail=page.get_by_role("navigation",name="上级目录")
    expect(trail.get_by_role("link")).to_have_text(["全部资产",equipment,"返回 输送线"])
    trail.get_by_role("link",name="输送线").click()
    expect(page.get_by_role("heading",name="输送线",exact=True)).to_be_visible()
    group("机械部件").click()
    expect(page.get_by_role("heading",name="机械部件")).to_be_visible()
    group(equipment).click()
    expect(count).to_have_text("5 项资产")
    children=page.get_by_role("checkbox",name="包含子组")
    expect(children).to_be_checked()
    children.uncheck()
    expect(count).to_have_text("0 项资产")
    expect(page.get_by_role("heading",name="本组没有直接归入的资产")).to_be_visible()
    page.reload()
    expect(children).not_to_be_checked()
    page.get_by_role("button",name="查看子组资产").click()
    expect(count).to_have_text("5 项资产")
    expect(page.get_by_role("button",name="删除资产组")).to_have_count(0)
    expect(field.locator("option:checked")).to_have_text(equipment)
    open_filters(page)
    page.locator("#kind").select_option("model")
    expect(count).to_have_text("3 项资产")
    open_filters(page)
    page.locator('.tag-options input[value="设备"]').check()
    open_filters(page)
    expect(page.get_by_role("button",name="设备 ×")).to_be_visible()
    page.locator("#sort").select_option("name")
    expect(page).to_have_url(re.compile("sort=name"))
    page.locator("#search").fill("滚筒")
    expect(count).to_have_text("1 项资产")
    open_filters(page)
    field.select_option(label=drawings)
    expect(active).to_have_text("图纸与图像")
    expect(count).to_have_text("0 项资产")
    expect(page.get_by_role("heading",name="没有匹配的资产")).to_be_visible()
    expect(page.get_by_role("button",name="删除资产组")).to_have_count(0)
    group("机械部件").click()
    expect(count).to_have_text("1 项资产")
    expect(field.locator("option:checked")).to_have_text(parts)
    expect(page.locator("#search")).to_have_value("滚筒")
    expect(page.locator("#kind")).to_have_value("model")
    expect(page.locator("#sort")).to_have_value("name")
    open_filters(page)
    expect(page.get_by_role("button",name="设备 ×")).to_be_visible()
    page.go_back()
    expect(count).to_have_text("0 项资产")
    expect(field.locator("option:checked")).to_have_text(drawings)
    page.go_forward()
    expect(count).to_have_text("1 项资产")
    asset=page.locator(".asset-card").filter(has_text="滚筒输送机")
    if page.locator(".filter-disclosure[open]").count():
        page.keyboard.press("Escape")
    asset.click()
    expect(page.get_by_role("heading",name="滚筒输送机",exact=True)).to_be_visible()
    page.reload()
    page.get_by_role("link",name="返回资产列表",exact=False).click()
    expect(field.locator("option:checked")).to_have_text(parts)
    expect(count).to_have_text("1 项资产")

    page.set_viewport_size({"width":390,"height":800})
    open_filters(page)
    expect(field).to_be_visible()
    open_filters(page)
    field.select_option(label="全部资产组")
    expect(count).to_have_text("1 项资产")
    expect(page.locator("#kind")).to_have_value("model")
    open_filters(page)
    expect(page.get_by_role("button",name="设备 ×")).to_be_visible()
    open_filters(page)
    field.select_option(label=line)
    expect(page.get_by_role("heading",name="输送线",exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    open_filters(page)
    page.get_by_role("button",name="清除筛选",exact=True).click()
    expect(count).to_have_text("10 项资产")
    expect(field.locator("option:checked")).to_have_text("全部资产组")
    expect(page.locator("#search")).to_have_value("")
    page.set_viewport_size({"width":1360,"height":870})


def check_batch_filing(page, capture):
    nav=page.get_by_role("navigation",name="资产导航")
    button=lambda name:page.get_by_role("button",name=name,exact=True)
    field=page.locator("#folder")
    dialog=page.get_by_role("dialog")
    count=page.locator("#result-count")
    parts="工业设备 / 输送线 / 机械部件"
    open_filters(page)
    field.select_option(label=parts)
    expect(count).to_have_text("3 项资产")
    button("选择资产").click()
    expect(button("移动到资产组")).to_be_disabled()
    page.get_by_role("checkbox",name="选择 滚筒输送机",exact=True).check()
    page.get_by_role("checkbox",name="选择 光电传感器",exact=True).check()
    expect(page.locator("#pick-count")).to_have_text("已选 2 件")
    button("列表视图").click()
    expect(page.get_by_role("checkbox",name="选择 滚筒输送机",exact=True)).to_be_checked()
    button("删除").click()
    expect(dialog.locator(".trash-list span")).to_have_count(2)
    expect(dialog.locator("[data-lc-language]")).to_have_count(0)
    dialog.get_by_role("button",name="取消").click()
    expect(page.locator("#pick-count")).to_have_text("已选 2 件")
    capture("06-列表选择.png")
    button("移动到资产组").click()
    dialog.get_by_role("button",name="未分组",exact=True).click()
    dialog.get_by_role("button",name="确认移动").click()
    expect(count).to_have_text("1 项资产")
    nav.locator(".asset-section").get_by_role("link",name="未分组 2").click()
    expect(count).to_have_text("2 项资产")
    expect(field.locator("option:checked")).to_have_text("未分组")
    page.locator(".list-row").filter(has_text="滚筒输送机").click()
    expect(page.locator(".version")).to_have_count(2)
    page.get_by_role("link",name="返回资产列表",exact=False).click()
    expect(count).to_have_text("2 项资产")
    button("网格视图").click()
    page.set_viewport_size({"width":390,"height":800})
    button("选择资产").click()
    page.get_by_role("checkbox",name="选中本页").check()
    expect(page.locator("#pick-count")).to_have_text("已选 2 件")
    capture("07-手机归组.png")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    button("移动到资产组").click()
    for part in parts.split(" / "):
        dialog.get_by_role("button",name=part,exact=True).click()
    dialog.get_by_role("button",name="确认移动").click()
    expect(page.get_by_role("heading",name="暂无未分组资产")).to_be_visible()
    open_filters(page)
    field.select_option(label="全部资产组")
    expect(count).to_have_text("10 项资产")
    page.set_viewport_size({"width":1360,"height":870})


def run(args):
    python=args.server_python or sys.executable
    with tempfile.TemporaryDirectory(prefix="media-library-ui-") as tmp:
        work=Path(tmp)
        os.environ["LOCALAPPDATA"]=str(work/"profile")
        library=work/"library";port=free_port();target=f"http://127.0.0.1:{port}"
        subprocess.run([python,"-m","assetlibrary.cli","media-examples","--data-dir",str(library)],cwd=ROOT,check=True)
        proc=subprocess.Popen([python,"-m","assetlibrary.cli","serve","--no-browser","--port",str(port),"--data-dir",str(library)],cwd=ROOT,stdout=subprocess.DEVNULL)
        old=None
        try:
            for _ in range(80):
                try:
                    with urlopen(target+"/api/v1/info",timeout=.3):break
                except OSError:time.sleep(.1)
            else:raise RuntimeError("Server did not start")
            chrome_args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]
            if (ROOT/"demo"/"launch.js").exists():
                old=ThreadingHTTPServer(("127.0.0.1",0),partial(Silent,directory=str(ROOT)))
                threading.Thread(target=old.serve_forever,daemon=True).start()
                chrome_args.append(f"--host-resolver-rules=MAP catalog-test.localhost:{port} 127.0.0.1:{port}, MAP localhost:8786 127.0.0.1:{port}, MAP localhost:8765 127.0.0.1:{old.server_port}")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=args.chrome,headless=True,args=chrome_args)
                context=browser.new_context(viewport={"width":1360,"height":870},accept_downloads=True)
                page=context.new_page()
                errors=[]
                page.on("pageerror",lambda err:errors.append(str(err)))
                page.set_default_timeout(8000)
                page.goto(target)
                heading=lambda name:page.get_by_role("heading",name=name,exact=True)
                b=lambda text:page.get_by_role("button",name=text,exact=True)
                modal=page.get_by_role("dialog")
                def click_asset(name):
                    page.get_by_role("link").filter(has=heading(name)).click()
                    expect(heading(name)).to_be_visible()
                def capture(name):
                    if args.screens:
                        if page.locator(".gallery").count():
                            observed("()=>[...document.querySelectorAll('.gallery img')].filter(im=>im.getBoundingClientRect().top<innerHeight).every(im=>im.complete && im.naturalWidth>0)")
                        args.screens.mkdir(exist_ok=True,parents=True)
                        page.screenshot(path=args.screens/name)
                def observed(fn,arg=None,seconds=15):
                    until=time.monotonic()+seconds
                    while time.monotonic()<until:
                        if page.evaluate(fn,arg):return
                        time.sleep(.08)
                    raise AssertionError(fn)
                expect(heading("全部资产")).to_be_visible()
                scene_scope=page.locator("#scope-scenes")
                scene_scope.click()
                expect(heading("三维场景")).to_be_visible()
                expect(scene_scope).to_have_attribute("aria-current","page")
                expect(b("网格视图")).to_have_attribute("aria-pressed","true")
                expect(page.get_by_role("link",name="新建场景",exact=True)).to_be_visible()
                b("列表视图").click()
                page.reload()
                expect(b("列表视图")).to_have_attribute("aria-pressed","true")
                page.locator("#scope-all").click()
                expect(heading("全部资产")).to_be_visible()
                expect(b("网格视图")).to_have_attribute("aria-pressed","true")
                b("树状全览").click()
                expect(b("树状全览")).to_have_attribute("aria-pressed","true")
                b("树状全览").click()
                b("分组导航").click()
                expect(page.locator(".graph-node-asset")).to_have_count(10)
                expect(page.locator(".sidebar")).to_be_hidden()
                assert page.locator(".graph-links").evaluate(
                    "c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((value,i)=>i%4===3&&value>0)"
                )
                capture("00-资产关系图.png")
                b("收起分支 图纸与图像").click()
                expect(page.locator(".graph-node-asset")).to_have_count(8)
                b("展开分支 图纸与图像").click()
                b("展开版本 滚筒输送机").click()
                expect(page.locator(".graph-node-version")).to_have_count(2)
                expect(page.get_by_role("link",name=re.compile(r"^conveyor-2\.glb"))).to_be_visible()
                capture("08-展开版本与文件.png")
                b("展开文件 V1").click()
                page.get_by_role("link",name=re.compile(r"^conveyor-1\.png")).click()
                expect(page.locator(".stage > img")).to_be_visible()
                expect(page.locator(".preview-bottom")).to_contain_text("conveyor-1.png")
                page.get_by_role("link",name="返回资产列表",exact=False).click()
                expect(page.locator(".graph-node-asset")).to_have_count(10)
                b("分组导航").click()
                expect(page.locator(".sidebar")).to_be_visible()
                b("分组导航").click()
                expect(page.locator(".sidebar")).to_be_hidden()
                b("分组导航").click()
                viewport=page.locator(".graph-viewport")
                rect=viewport.bounding_box()
                x,y=rect["x"]+20,rect["y"]+18
                position=lambda:page.locator(".graph-plane").evaluate("el=>{const m=new DOMMatrix(getComputedStyle(el).transform);return [m.a,m.e,m.f]}")
                page.mouse.move(x,y)
                before=position()
                page.mouse.wheel(0,-150)
                observed("v=>new DOMMatrix(getComputedStyle(document.querySelector('.graph-plane')).transform).a>v",before[0])
                zoom=position()
                assert abs((20-before[1])/before[0]-(20-zoom[1])/zoom[0])<1
                page.mouse.down();page.mouse.move(x+64,y+38,steps=4);page.mouse.up()
                moved=position()
                assert abs(moved[1]-zoom[1]-64)<1 and abs(moved[2]-zoom[2]-38)<1
                b("适合窗口").click()
                b("收起分支 工业设备").click()
                b("选择资产").click()
                expect(b("树状全览")).to_have_attribute("aria-pressed","true")
                check=lambda name:page.get_by_role("checkbox",name="选择 "+name,exact=True)
                expect(b("取消选择")).to_have_attribute("aria-pressed","true")
                expect(b("下载 ZIP")).to_be_disabled()
                check("工业设备").check()
                expect(page.locator("#pick-count")).to_have_text("已选 5 件")
                with page.expect_download() as batch:
                    b("下载 ZIP").click()
                with zipfile.ZipFile(batch.value.path()) as archive:
                    names=archive.namelist()
                    manifest=json.loads(archive.read("selection-package.json"))
                    assert manifest["format"]=="lancove.selection/1" and len(manifest["assets"])==5
                    names=[path for path in names if path!="selection-package.json"]
                    groups={path.split("/")[0] for path in names}
                    assert len(groups)==5
                    assets=json.load(urlopen(target+"/api/v1/assets?limit=100"))["items"]
                    expected={}
                    for item in assets:
                        prefix=item["name"]+" V"+str(item["number"])
                        if prefix in groups:
                            record=json.load(urlopen(target+"/api/v1/assets/"+item["id"]))
                            for f in record["versions"][0]["files"]:
                                expected[prefix+"/"+f["name"]]=f["digest"]
                    assert set(names)==set(expected)
                    for path in names:
                        assert hashlib.sha256(archive.read(path)).hexdigest()==expected[path]
                b("展开 工业设备").click()
                check("滚筒输送机").uncheck()
                assert check("工业设备").evaluate("el=>el.indeterminate")
                expect(page.locator("#pick-count")).to_have_text("已选 4 件")
                b("移动到资产组").click()
                expect(modal).to_contain_text("4 项资产")
                page.keyboard.press("Escape")
                page.locator("#pick-all").check()
                expect(page.locator("#pick-count")).to_have_text("已选 10 件")
                b("取消选择").click()
                expect(page.locator(".graph-node-asset")).to_have_count(10)
                initial=page.locator(".graph-zoom output").inner_text()
                b("放大").click()
                assert page.locator(".graph-zoom output").inner_text()!=initial
                b("适合窗口").click()
                b("网格视图").click()
                expect(page.locator(".asset-card")).to_have_count(10)
                capture("01-首页.png")
                check_group_filters(page)
                check_batch_filing(page,capture)
                group = page.locator(".asset-section .tree-link").filter(has_text="工业设备")
                group.click(button="right")
                page.locator("[data-option=trash]").click()
                expect(modal.locator(".trash-scope")).to_contain_text("3 个子组和 5 项资产")
                modal.get_by_role("button", name="移入回收站").click()
                expect(group).to_have_count(0)
                page.locator('a[href="#/?trash=1"]').click()
                b("恢复资产组").click()
                modal.get_by_role("button", name="恢复资产组").click()
                expect(heading("工业设备")).to_be_visible()
                expect(page.locator("#result-count")).to_have_text("5 项资产")
                page.locator("#scope-all").click()
                expect(page.locator("#result-count")).to_have_text("10 项资产")
                click_asset("滚筒输送机")
                observed("()=>document.querySelector('model-viewer')?.loaded")
                page.locator(".version").filter(has_text="首个版本").click()
                expect(page.locator(".preview-bottom")).to_contain_text("conveyor-1.glb")
                observed("()=>document.querySelector('model-viewer')?.loaded")
                model=page.locator("model-viewer")
                original=model.evaluate("v=>v.getCameraOrbit().theta")
                box=model.bounding_box();x=box["x"]+box["width"]*.52;y=box["y"]+box["height"]*.48
                page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+85,y+24,steps=8);page.mouse.up()
                observed("(x)=>Math.abs(document.querySelector('model-viewer').getCameraOrbit().theta-x)>.02",original)
                capture("02-版本与文件位置.png")
                page.get_by_role("link",name="返回资产列表",exact=False).click()
                for name,selector in [("输送线俯视图",".stage img"),("执行器外形图",".stage img"),("输送动作演示","video"),("双音提示音","audio"),("输送段素材说明","#text-preview")]:
                    click_asset(name)
                    if selector.endswith("img"):observed("()=>document.querySelector('.stage img')?.naturalWidth>0")
                    elif selector in ("video","audio"):
                        media=page.locator(selector)
                        media.evaluate("m=>{m.muted=true;return m.play()}")
                        observed("s=>document.querySelector(s).currentTime>.12",selector)
                    else:expect(page.locator(selector)).to_contain_text("滚筒平行排列")
                    page.keyboard.press("Escape")
                click_asset("线速度换算")
                frame=page.frame_locator(".stage iframe")
                frame.locator("input").fill("2")
                expect(frame.locator("output")).to_contain_text("120")
                page.keyboard.press("Escape")
                if not heading("全部资产").is_visible():page.get_by_role("link",name="返回资产列表",exact=False).click()
                click_asset("输送段结构网页")
                frame=page.frame_locator("iframe")
                frame.get_by_role("button",name="查看结构说明").click()
                expect(frame.locator("#answer")).to_be_visible()
                assert frame.locator("img").evaluate("im=>im.naturalWidth")>0
                assert frame.locator("body").evaluate("el=>getComputedStyle(el).backgroundColor")=="rgb(234, 240, 239)"
                capture("03-网站包预览.png")
                page.get_by_role("link",name="返回资产列表",exact=False).click()
                for group in ["插画","分镜","草图"]:
                    b("新建资产组" if group=="插画" else "新建子组").click();modal.locator("input[name=name]").fill(group)
                    if group=="插画":
                        modal.get_by_label("使用自定义色").check()
                        modal.locator('input[type="color"]').fill("#b04a78")
                    modal.get_by_role("button",name="创建资产组").click()
                    expect(heading(group)).to_be_visible()
                    expect(b("删除资产组")).to_be_visible()
                    assert page.locator(".tree-row.selected").evaluate("el=>getComputedStyle(el).getPropertyValue('--group-color').trim()")=="#b04a78"
                b("编辑资产组").click()
                expect(modal.locator('input[type="color"]')).to_be_disabled()
                modal.get_by_label("使用自定义色").check()
                modal.locator('input[type="color"]').fill("#356ca4")
                modal.get_by_role("button",name="保存修改").click()
                expect(modal).to_be_hidden()
                page.reload()
                expect(heading("草图")).to_be_visible()
                assert page.locator(".tree-row.selected").evaluate("el=>getComputedStyle(el).getPropertyValue('--group-color').trim()")=="#356ca4"
                # Verify the rendered swatch, not just the value on its parent.
                swatch = page.locator(".tree-row.selected > .tree-link")
                page.emulate_media(color_scheme="dark")
                page.locator(".appearance summary").click()
                for accent in ("purple", "white", "blue"):
                    page.locator(f'.appearance input[name=accent][value={accent}]').check()
                    expect(page.locator("#library-sidebar")).to_have_css("background-color", "rgb(0, 0, 0)")
                    assert swatch.evaluate("a=>getComputedStyle(a,'::before').backgroundColor") == "rgb(53, 108, 164)"
                page.locator(".appearance summary").click()
                expect(page.locator(".asset-section .rail-create")).to_have_css("color", "rgb(0, 128, 255)")
                primary = page.locator(".page-head .primary").first
                expect(primary).to_have_css("background-color", "rgb(0, 128, 255)")
                expect(primary).to_have_css("color", "rgb(255, 255, 255)")
                page.emulate_media(color_scheme="light")
                page.keyboard.press("n")
                modal.locator("input[name=files]").set_input_files({"name":"分镜.txt","mimeType":"text/plain","buffer":"初稿内容".encode()})
                modal.locator("[name=name]").fill("版式测试")
                modal.locator(".optional-fields summary").click();modal.locator("[name=tags]").fill("参考，草图")
                capture("04-新建资产.png")
                modal.get_by_role("button",name="创建资产").click()
                expect(heading("版式测试")).to_be_visible()
                expect(page.locator("#text-preview")).to_have_text("初稿内容")
                chips=page.locator("#workspace>.asset-tags .tagchip")
                expect(chips).to_have_count(2)
                colors=chips.evaluate_all("els=>els.map(el=>el.style.getPropertyValue('--tag-color'))")
                assert all(colors) and len(set(colors))==2
                assert len(set(chips.evaluate_all("els=>els.map(el=>getComputedStyle(el,'::before').backgroundColor)"))) == 2
                page.locator("#library-sidebar [data-act=tags]").click()
                modal.locator("#tag-search").fill("参考")
                tag_row=modal.locator(".tag-row:visible").filter(has_text="参考")
                expect(tag_row.locator(".tag-usage")).to_be_visible()
                tag_row.locator("[data-rename]").click()
                expect(modal.locator("[name=tag]")).to_have_value("参考")
                page.keyboard.press("Escape")
                expect(tag_row.locator("[data-rename]")).to_be_visible()
                page.keyboard.press("Escape")
                saved=page.locator(".pathline code").first.inner_text()
                assert Path(saved).read_text(encoding="utf-8")=="初稿内容"
                b("编辑").click();modal.locator(".optional-fields summary").click();modal.locator("[name=description]").fill("审阅排版")
                chip=modal.locator('[data-apply-tag="参考"]')
                expect(chip).to_have_attribute("aria-pressed","true")
                chip.click()
                expect(chip).to_have_attribute("aria-pressed","false")
                chip.click()
                modal.get_by_role("button",name="保存修改").click()
                expect(page.locator(".detail-blurb")).to_contain_text("审阅排版")
                filename=work/"修订.txt";filename.write_text("二版内容",encoding="utf-8")
                b("上传新版本").click();modal.get_by_text("从本机路径导入",exact=True).click()
                modal.locator("textarea[name=paths]").fill(str(filename));modal.locator("[name=note]").fill("换版")
                modal.get_by_role("button",name="保存新版本").click()
                expect(page.locator("#text-preview")).to_have_text("二版内容")
                expect(page.locator(".pathline code").filter(has_text=str(filename))).to_be_visible()
                page.locator(".version").filter(has_text="V1").click()
                expect(page.locator("#text-preview")).to_have_text("初稿内容")
                b("将此版恢复为新版本").click();modal.get_by_role("button",name="恢复为新版本").click()
                expect(page.locator(".version").first).to_contain_text("V3")
                with page.expect_download() as download:
                    page.get_by_role("link",name="下载原文件",exact=False).click()
                assert Path(download.value.path()).read_bytes()=="初稿内容".encode()
                b("删除").click();modal.get_by_role("button",name="移入回收站").click()
                page.get_by_role("link",name="回收站",exact=False).click()
                click_asset("版式测试");b("从回收站恢复").click()
                expect(b("上传新版本")).to_be_visible()
                page.get_by_role("link",name="插画",exact=True).click()
                page.keyboard.press("Control+k");page.locator("#search").fill("版式")
                expect(page.locator("#result-count")).to_have_text("1 项资产")
                open_filters(page)
                assert page.locator("#kind").evaluate("el=>el.scrollHeight<=el.clientHeight && el.clientWidth>=130")
                page.locator("#kind").select_option("text")
                open_filters(page)
                page.locator('.tag-options input[value="参考"]').check()
                open_filters(page)
                expect(page.get_by_role("button",name="参考 ×")).to_be_visible()
                open_filters(page)
                page.locator('.tag-options input[value="草图"]').check()
                open_filters(page)
                expect(page.get_by_role("button",name="草图 ×")).to_be_visible()
                open_filters(page)
                b("保存筛选").click();modal.locator("[name=name]").fill("常用草图");modal.get_by_role("button",name="保存筛选").click()
                expect(page.get_by_role("link",name="常用草图")).to_be_visible()
                page.reload();expect(page.locator("#result-count")).to_have_text("1 项资产")
                page.goto(target);page.get_by_role("link",name="常用草图").click()
                expect(page.locator(".asset-card")).to_have_count(1)
                page.set_viewport_size({"width":390,"height":800});page.goto(target)
                expect(page.get_by_role("heading",name="全部资产")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
                capture("05-手机首页.png")
                click_asset("版式测试");expect(page.locator("#text-preview")).to_have_text("初稿内容")
                assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
                if old:
                    # Isolated browser profiles map the two public preview URLs to our temporary HTTP servers.
                    # Verify the mapped target holds this run's asset before any write.
                    check=page.goto("http://localhost:8786/api/v1/info").json()
                    assert Path(check["root"])==library,check["root"]
                    previous="http://localhost:8765/projects/asset-team/demo/"
                    page.goto(previous+"browser-v1.html")
                    page.evaluate("""async()=>{const s=await import('./library-store.js');await s.openLibrary();const f=await s.createGroup('旧库验证');await s.createAsset(f,'旧库文件','', [new File(['legacy content'],'former.txt')]);}""")
                    page.add_script_tag(url=previous+"data.js")
                    page.evaluate("""()=>{const old=window.initialState();old.groups.push({id:"guide",name:"旧清单",packs:[{id:"p",name:"早期文件登记",entries:[{id:"x",file:"draft.md",kind:"MD",sha256:"a".repeat(64),bytes:120},{id:"part",file:"Pivot",kind:"节点",model:"x"}]}]});localStorage.setItem("asset-team.direction-demo.1",JSON.stringify(old));}""")
                    page.goto(previous)
                    page.wait_for_url("http://localhost:8786/",timeout=20000)
                    b("网格视图").click()
                    click_asset("旧库文件");expect(page.locator("#text-preview")).to_have_text("legacy content")
                    page.goto(previous);page.wait_for_url("http://localhost:8786/",timeout=20000)
                    expect(page.locator(".asset-card").filter(has_text="旧库文件")).to_have_count(1)
                    expect(page.locator(".asset-card").filter(has_text="积放输送机")).to_have_count(0)
                    click_asset("早期文件登记");expect(page.locator("#text-preview")).to_contain_text("a"*64)
                    expect(page.locator("#text-preview")).to_contain_text("模型内节点")
                assert not errors,errors
                context.close();browser.close()
                print("Verified 8 media types, model orbit, site dependencies and interaction, nested groups, combined search, saved filter, create/edit, both file inputs, immutable version restore/download, trash recovery, reload and mobile layout.",flush=True)
                if old:print("Verified two-origin browser data migration and idempotent second import.",flush=True)
        finally:
            proc.terminate();proc.wait(timeout=10)
            if old:old.shutdown();old.server_close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--server-python",type=str)
    parser.add_argument("--chrome",default=os.environ.get("CHROME_BIN"))
    parser.add_argument("--screens",type=Path)
    run(parser.parse_args())
