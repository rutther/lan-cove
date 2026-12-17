"""Exercise the real catalog and works UI, using a new library for each run."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright

from browser_catalog import free_port

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    command = [str(args.exe)] if args.exe else [str(args.server_python), "-m", "assetlibrary.cli"]
    with tempfile.TemporaryDirectory(prefix="lancove-language-") as tmp:
        root = Path(tmp)
        library = root / "项目"
        env = {**os.environ, "LOCALAPPDATA": str(root / "profile")}
        subprocess.run(command + ["media-examples", "--data-dir", str(library)], cwd=ROOT, env=env, check=True)
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        proc = subprocess.Popen(command + ["serve", "--no-browser", "--port", str(port), "--data-dir", str(library)],
                                cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(250):
                try:
                    with urlopen(base + "/api/v1/info", timeout=.4) as r:
                        info = json.load(r)
                    break
                except OSError:
                    if proc.poll() is not None:
                        raise RuntimeError("The isolated library stopped")
                    time.sleep(.15)
            else:
                raise RuntimeError("The isolated library did not start")
            assert Path(info["root"]).resolve() == library.resolve()
            for lang, message in [("en", "Asset not found."), ("zh-CN", "找不到这件素材。")]:
                try:
                    urlopen(Request(base + "/api/v1/assets/missing", headers={"Accept-Language": lang}))
                except HTTPError as exc:
                    result = json.load(exc)
                    assert exc.code == 404 and result["error"] == message, result
                else:
                    raise AssertionError("Expected a missing asset error")
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=args.chrome, args=["--enable-unsafe-swiftshader"])
                ctx = browser.new_context(viewport={"width": 1010, "height": 820})
                page = ctx.new_page()
                errors = []
                page.on("pageerror", lambda exc: errors.append(str(exc)))
                def switch(lang, dialog=False):
                    if dialog:
                        expect(page.locator("dialog [data-lc-language]")).to_have_count(0)
                        page.evaluate("lang => window.LanCoveI18n.setLanguage(lang)", lang)
                        expect(page.locator("html")).to_have_attribute("lang", lang)
                        return
                    menu = page.locator(".studio-header > [data-lc-language]")
                    menu.locator("summary").focus()
                    menu.locator("summary").press("Enter")
                    menu.locator(f'button[lang="{lang}"]').press("Enter")
                    expect(page.locator("html")).to_have_attribute("lang", lang)
                    expect(menu.locator("summary")).to_be_focused()
                def capture(name):
                    if args.screens:
                        args.screens.mkdir(parents=True, exist_ok=True)
                        page.screenshot(path=args.screens / (name + ".png"))
                page.goto(base + "/")
                expect(page.locator("#result-count")).to_have_text("10 项资产")
                switch("en")
                expect(page.locator("#result-count")).to_have_text("10 assets")
                nav = page.locator(".studio-nav")
                expect(nav.locator("a:visible")).to_have_count(3)
                page.set_viewport_size({"width":390,"height":800})
                expect(nav.locator("a:visible")).to_have_count(5)
                expect(nav.locator("[aria-current]")).to_have_text("Assets")
                expect(nav).to_have_css("position", "fixed")
                assert nav.evaluate("el => Math.abs(el.getBoundingClientRect().bottom - innerHeight) < 1")
                nav.get_by_text("Scenes", exact=True).click()
                expect(nav.locator("[aria-current]")).to_have_text("Scenes")
                capture("english-scenes-mobile")
                nav.get_by_text("Assets", exact=True).click()
                expect(page.locator("#result-count")).to_have_text("10 assets")
                page.set_viewport_size({"width":1010,"height":820})
                expect(nav.locator("a:visible")).to_have_count(3)
                page.locator("#search").fill("conveyor-2.glb")
                expect(page.locator("#result-count")).to_have_text("1 asset")
                expect(page.locator("#search")).to_have_value("conveyor-2.glb")
                page.get_by_role("button", name="Grid view", exact=True).click()
                page.get_by_role("heading", name="滚筒输送机", exact=True).click()
                expect(page.locator(".detail-title h1")).to_have_text("滚筒输送机")
                deep_link = page.url
                expect(page.locator("model-viewer")).to_have_js_property("loaded", True, timeout=90000)
                assert page.locator("[data-act=export]").evaluate("el => el.getBoundingClientRect().right <= el.closest('.detail-note').getBoundingClientRect().right")
                capture("english-model-1010")
                page.reload()
                expect(page.locator("html")).to_have_attribute("lang","en")
                expect(page.locator(".detail-title h1")).to_have_text("滚筒输送机")
                assert page.url == deep_link
                page.goto(base + "/works/")
                page.get_by_role("button",name="New work").click()
                dialog=page.locator("dialog[open]")
                dialog.locator("[name=name]").fill("项目")
                switch("zh-CN", True)
                expect(dialog.locator("[name=name]")).to_have_value("项目")
                switch("en", True)
                dialog.locator("[type=submit]").click()
                expect(page.locator("#content h1")).to_have_text("项目")
                page.get_by_role("button",name="Add shot").click()
                dialog.locator("[name=name]").fill("保存")
                dialog.locator("[type=submit]").click()
                expect(page.get_by_text("保存",exact=True)).to_be_visible()
                page.set_viewport_size({"width":1208,"height":820})
                capture("english-work-1208")
                page.get_by_role("button",name="Freeze new version").click()
                expect(dialog.locator('[name=shot] option').last).to_have_text("保存")
                dialog.locator("#cancel").click()
                page.goto(base + "/works/")
                page.get_by_role("button",name="New work").click()
                expect(dialog.locator('[name=project_id] option:not([value=""])').first).to_have_text("项目")
                page.set_viewport_size({"width":390,"height":800})
                dialog.locator("[name=name]").fill("第二个项目")
                switch("zh-CN", True)
                switch("en", True)
                expect(dialog.locator("[name=name]")).to_have_value("第二个项目")
                capture("english-dialog-mobile")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors, errors
                print(json.dumps({"mode":"packaged executable" if args.exe else "source", "version":info["version"],
                    "assets":10, "query":"conveyor-2.glb", "model":"滚筒输送机", "work_and_project":"项目",
                    "shot":"保存", "preserved_draft":"第二个项目", "viewports":[1010,1208,390],
                    "localized_http_404":["en","zh-CN"], "page_errors": errors}, ensure_ascii=False))
                browser.close()
        finally:
            if proc.poll() is None:
                if os.name == "nt" and args.exe:
                    # The packaged one-file bootstrap owns a separate server process.
                    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
                else:
                    proc.terminate()
            proc.wait(timeout=30)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--server-python",default=sys.executable)
    parser.add_argument("--exe",type=Path)
    parser.add_argument("--chrome")
    parser.add_argument("--screens",type=Path)
    run(parser.parse_args())
