"""Save only lights, reload and export the same version. Never use a live library."""
from contextlib import ExitStack
import io
import json
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from playwright.sync_api import expect, sync_playwright
from browser_scene_transfer import service, seed


def run():
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    with TemporaryDirectory() as tmp, ExitStack() as stack, sync_playwright() as pw:
        root=Path(tmp)
        app,url=service(root/"test",stack)
        _,_,scene,_,_=seed(app)
        browser=pw.chromium.launch(executable_path=os.environ["CHROME_BIN"],args=["--enable-gpu"])
        page=browser.new_page(viewport={"width":1263,"height":974},locale="zh-CN")
        page.add_init_script("localStorage.setItem('lancove.scene.raster','gl')")
        page.set_default_timeout(15000)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        def shot(name):
            if os.environ.get("QA_OUTPUT"):
                out=Path(os.environ["QA_OUTPUT"])
                out.mkdir(exist_ok=True,parents=True)
                page.screenshot(path=out/(name+".png"))
        def save(n):
            with page.expect_navigation(timeout=30000):
                page.locator("#save").click()
            expect(page.locator("#lighting")).to_be_enabled(timeout=30000)
            expect(page.locator("#version")).to_contain_text("V"+str(n))
            expect(page.locator("#save")).to_be_disabled()
        try:
            path=url+"/library-ui/scene.html?asset="+scene["id"]+"&version="+scene["version"]
            page.goto(path)
            eye=page.locator("#parts .part-row .visibility").first
            eye.click()
            expect(page.locator("#save")).to_be_enabled()
            page.click("#undo")
            expect(page.locator("#save")).to_be_disabled()
            page.click("#lighting")
            expect(page.locator("#rigCount")).to_have_text("0")
            for kind in ["spot","area","spot","spot","spot","point","spot"]:
                page.click("#addMenu")
                page.click("[data-lamp="+kind+"]")
                if page.locator("#rigCount").inner_text()=="1":
                    expect(page.locator("#save")).to_be_enabled()
                    page.click("#undoLamp")
                    expect(page.locator("#save")).to_be_disabled()
                    page.click("#redoLamp")
            page.fill("#lampName","厂房入口")
            page.fill("#value-power","176")
            page.locator("#value-power").blur()
            page.check("#spotShadow")
            page.locator("#envStrength").evaluate("""e=>{e.value=45;e.dispatchEvent(new Event('input'));}""")
            page.locator("#environment").select_option("studio",force=True)
            page.locator("#shadows").evaluate("e=>e.click()")
            eye.click()
            page.click("#baseLook")
            save(2)
            page.reload()
            expect(page.locator("#lampCount")).to_have_text("7")
            expect(eye).to_have_attribute("aria-pressed","false")
            expect(page.locator("#count")).to_have_text("1 / 2")
            expect(page.locator("#envStrength")).to_have_value("45")
            expect(page.locator("#environment")).to_have_value("studio")
            expect(page.locator("#shadows")).not_to_be_checked()
            page.click("#lighting")
            expect(page.locator(".fixture-row")).to_have_count(7)
            page.locator(".fixture-row").last.locator("button").first.click()
            expect(page.locator("#lampName")).to_have_value("厂房入口")
            expect(page.locator("#value-power")).to_have_value("176")
            expect(page.locator("#spotShadow")).to_be_checked()
            page.click("#soloLamp")
            expect(page.locator("#save")).to_be_disabled()
            page.click("#allLamps")
            shot("saved-lights")
            with page.expect_download() as exported:
                page.click("#transfer-light")
            lighting=root/"test.lighting.json"
            exported.value.save_as(lighting)
            version=page.url.split("version=")[1]
            client=app.test_client()
            manifest=client.get("/api/v1/versions/"+version+"/files/0").data
            assert len(json.loads(manifest)["lancoveHidden"])==1
            lights=json.loads(manifest)["lancoveLights"]
            assert len(lights)==7 and lights[-1]["shadow"] and lights[-1]["power"]==176
            with client.get("/api/v1/versions/"+version+"/scene-package") as response:
                with ZipFile(io.BytesIO(response.data)) as archive:
                    assert json.loads(archive.read("scene-package.json"))["lancoveLights"]==lights
                    archive.extractall(root/"offline")
            for _ in range(7):
                page.click("#removeLamp")
            save(3)
            expect(page.locator("#lampCount")).to_be_hidden()
            page.click("#toggle-visibility")
            page.click("#toggle-visibility")
            save(4)
            expect(page.locator("#reveal-scene")).to_be_visible()
            page.click("#reveal-scene")
            expect(page.locator("#count")).to_have_text("2")
            save(5)
            assert "lancoveHidden" not in json.loads(client.get("/api/v1/versions/"+page.url.split("version=")[1]+"/files/0").data)
            page.goto(path)
            expect(page.locator("#count")).to_have_text("2")
            page.click("#lighting")
            expect(page.locator("#rigCount")).to_have_text("0")
            page.set_input_files("#light-file",{"name":"bad.json","mimeType":"application/json","buffer":b"{}"})
            expect(page.locator("#light-error")).to_be_visible()
            expect(page.locator("#save")).to_be_disabled()
            page.set_input_files("#light-file",lighting)
            expect(page.locator("#rigCount")).to_have_text("7")
            expect(page.locator("#envStrength")).to_have_value("45")
            page.click("#undoLamp")
            expect(page.locator("#envStrength")).to_have_value("100")
            expect(page.locator("#save")).to_be_disabled()
            page.click("#redoLamp")
            expect(page.locator("#rigCount")).to_have_text("7")
            page.click("#undoLamp")
            page.goto((root/"offline/打开场景.html").as_uri())
            page.locator("#choose input").set_input_files(root/"offline/models")
            expect(page.get_by_role("status")).to_contain_text("2 / 2")
            expect(page.get_by_role("status")).to_contain_text("初始隐藏 1 个")
            assert not errors,errors
            print("PASS: V1 empty, V2 7 lights after reload + ZIP, V3 removed, V4 all hidden, V5 show all, offline loaded")
        except Exception:
            print(page.locator("body").inner_text()[:550],errors)
            shot("failed")
            raise
        finally:
            browser.close()


if __name__=="__main__":
    run()
