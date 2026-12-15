"""Real A1 editor in a disposable library. Run python tests/browser_assembly.py [--chrome PATH]."""
import argparse
from contextlib import ExitStack
import json
import logging
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright
from browser_scene_transfer import service, seed


def run(chrome):
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with TemporaryDirectory() as tmp, ExitStack() as stack, sync_playwright() as pw:
        app, url = service(Path(tmp)/"test", stack)
        _, _, scene, _, old = seed(app)
        browser = pw.chromium.launch(executable_path=chrome, args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport={"width":1280, "height":840})
        page.add_init_script("localStorage.setItem('lancove.scene.raster','gl')")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.set_default_timeout(20000)
        panel = page.locator("#parts")
        base = url+"/library-ui/scene.html"
        page.goto(base+"?asset="+scene["id"]+"&version="+scene["version"])
        expect(page.locator("#add")).to_be_enabled()
        expect(panel.locator(".assembly")).to_have_count(0)
        # Legacy label paths are not automatically rigid.
        page.click("#organize")
        page.fill("#group-path","整机")
        page.check("#group-all")
        page.click("#apply-group")
        expect(page.locator("#name")).to_have_value("整机")
        page.click("#enter-group")
        panel.locator('[data-id="pump"]').click()
        page.check("#fixed")
        page.keyboard.press("Escape")
        expect(page.locator("#position0")).to_have_attribute("readonly","")
        page.click("#undo")
        page.keyboard.press("Escape")
        group_row=panel.locator(".assembly > .node-row")
        group_row.locator(".node-name").first.click()
        page.click("#enter-group")
        leaf=panel.locator(".part-row").first
        def x_start(row):
            return row.locator(".node-caption").bounding_box()["x"]
        assert x_start(leaf)>x_start(group_row)+10
        assert leaf.evaluate("e=>getComputedStyle(e).outlineStyle")=="none"
        first_eye=page.get_by_role("button",name="显示 进水口",exact=True)
        first_eye.click()
        expect(first_eye).to_be_focused()
        expect(first_eye).to_have_attribute("aria-pressed","false")
        page.click("#exit-scope")
        show=page.get_by_role("button",name="显示 整机",exact=True)
        expect(show).to_have_attribute("aria-pressed","mixed")
        expect(group_row.locator(".node-count")).to_have_text("1 / 2")
        show.click()
        expect(show).to_have_attribute("aria-pressed","false")
        show.click()
        expect(first_eye).to_have_attribute("aria-pressed","false")
        expect(panel.locator(".part-row .visibility").last).to_have_attribute("aria-pressed","true")
        page.click("#hide-all")
        first_eye.click()
        expect(panel.locator(".part-row .visibility").last).to_have_attribute("aria-pressed","false")
        expect(first_eye).to_have_attribute("aria-pressed","true")
        page.click("#show-all")
        expect(show).to_have_attribute("aria-pressed","true")
        page.click("#fold-tree")
        expect(first_eye).not_to_be_visible()
        page.fill("#find-part","进水口")
        expect(first_eye).to_be_visible()
        expect(group_row).to_be_visible()
        expect(panel.locator(".part-row")).to_have_count(1)
        page.press("#find-part","Escape")
        expect(first_eye).not_to_be_visible()
        page.click("#fold-tree")
        expect(first_eye).to_be_visible()
        group_name=group_row.locator(".node-name")
        group_name.press("ArrowRight")
        expect(leaf.locator(".node-name")).to_be_focused()
        page.keyboard.press("ArrowLeft")
        expect(group_name).to_be_focused()
        group_name.press("ArrowLeft")
        expect(first_eye).to_be_hidden()
        group_name.press("ArrowRight")
        expect(first_eye).to_be_visible()
        page.fill("#find-part","no-such-part")
        expect(page.locator("#no-match")).to_be_visible()
        page.press("#find-part","Escape")
        expect(group_name).to_be_visible()
        page.set_viewport_size({"width":405,"height":739})
        page.click("#panel")
        expect(panel).not_to_be_visible()
        expect(page.locator("#scene-name")).to_be_visible()
        assert page.locator("#save").bounding_box()["height"]<=36
        page.click("#panel")
        expect(panel).to_be_visible()
        page.set_viewport_size({"width":1280,"height":840})
        def change(key,value):
            page.fill("#"+key,str(value))
            page.press("#"+key,"Enter")
        x=float(page.input_value("#position0"))
        change("position0",x+2)
        change("rotation1",90)
        page.click("#undo")
        assert float(page.input_value("#rotation1"))==0
        assert abs(float(page.input_value("#position0"))-x-2)<1e-6
        change("rotation1",90)
        page.click("#ungroup")
        expect(panel.locator(".assembly")).to_have_count(0)
        page.click("#undo")
        expect(panel.locator(".assembly")).to_have_count(1)
        with page.expect_navigation():
            page.click("#save")
        expect(page.locator("#add")).to_be_enabled()
        version=parse_qs(urlsplit(page.url).query)["version"][0]
        assert version!=scene["version"]
        def manifest(vid):
            return page.request.get(url+"/api/v1/versions/"+vid+"/files/0").json()
        current=manifest(version)
        assert manifest(scene["version"])==old
        group,=current["assemblies"]
        assert group["rotation"]==[0,90,0] and group["members"]==["pump","two"]
        assert abs(group["position"][0]-x-2)<1e-6
        for before,after in zip(old["instances"],current["instances"]):
            assert before["scale"]==after["scale"] and before["version"]==after["version"]
            a,b,c=before["position"]
            u,v,w=after["position"]
            ox,oy,oz=group["position"]
            assert max(abs(u-(ox+c-oz)),abs(v-b),abs(w-(oz-(a-ox+2))))<1e-6
        # Insert the same saved assembly twice. Moving one must not affect the other.
        page.goto(base)
        page.fill("#title","双机")
        def insert():
            page.click("#add")
            page.click('[data-library="scene"]')
            page.fill("#query","场景甲")
            row=page.locator("#models .choice").filter(has_text="场景甲")
            row.locator("button").first.click()
            row.get_by_text("作为组合加入").click()
            expect(page.locator("#picker")).not_to_be_visible()
        insert()
        x=float(page.input_value("#position0"))
        change("position0",x+4)
        insert()
        assert abs(float(page.input_value("#position0"))-x)<1e-6
        with page.expect_navigation():
            page.click("#save")
        expect(page.locator("#add")).to_be_enabled()
        result=manifest(parse_qs(urlsplit(page.url).query)["version"][0])
        assert len(result["instances"])==4 and len(result["assemblies"])==4
        assert len({i["id"] for i in result["instances"]+result["assemblies"]})==8
        for left,right in zip(result["instances"][:2],result["instances"][2:]):
            assert abs(left["position"][0]-right["position"][0]-4)<1e-6
        assert not errors,errors
        print("PASS legacy, group, lock, visibility, pose, undo, ungroup, save, reopen, nested copies")
        browser.close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--chrome")
    run(parser.parse_args().chrome)
