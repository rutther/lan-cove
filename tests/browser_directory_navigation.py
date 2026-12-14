"""The asset destination must not narrow the navigation or hide scenes."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assetlibrary import known_libraries
from assetlibrary.desktop_service import DesktopService, read_identity
from assetlibrary.library import Library


def check(page, owner, folder):
    start = owner + "#/local-assets?sort=name"
    page.goto(start)
    count = page.locator("#result-count")
    expect(count).to_have_text("3 项资产")
    for directory in ("primary", "project"):
        page.locator("[data-act=new]").first.click()
        page.locator(".drive").filter(has_text=directory).click()
        page.locator("#proceed").click()
        expect(page.locator("#editor .form-target")).to_contain_text(directory)
        if directory == "primary":
            page.keyboard.press("Escape")
        else:
            page.locator("#editor .secondary[data-act=close]").click()
        expect(page).to_have_url(start)
        expect(page.locator("#editor")).to_be_hidden()
        expect(count).to_have_text("3 项资产")
        expect(page.locator(".scene-tree")).to_contain_text("Assembly")
    # A direct link to a group must also show scenes from the other directory.
    page.goto(owner + "#/?scope=directory&folder=" + folder)
    page.reload()
    expect(count).to_have_text("1 项资产")
    rail = page.locator(".scene-tree")
    expect(rail).to_contain_text("Assembly")
    rail.get_by_text("未分组场景", exact=True).click()
    expect(count).to_have_text("1 个场景")
    page.locator("#scope-local-assets").click()
    expect(count).to_have_text("3 项资产")


def run(base):
    os.environ["LOCALAPPDATA"] = str(base / "profile")
    prefs = base / "profile" / "desktop.json"
    primary, project = Library(base / "primary"), Library(base / "project")
    folder = uuid4().hex
    with primary.connect(write=True) as db:
        db.execute("INSERT INTO folders VALUES(?,NULL,'Parts')", (folder,))
        part = primary.add_asset(db, {"name": "Motor", "category": "模型"})
        db.execute("UPDATE media SET folder=? WHERE asset=?", (folder, part))
    with project.connect(write=True) as db:
        db.execute("INSERT INTO folders VALUES(?,NULL,'Assembly')", (folder,))
        for group in (folder, None):
            scene = project.add_asset(db, {"name": uuid4().hex, "category": "模型"})
            db.execute("UPDATE media SET kind='scene',folder=? WHERE asset=?", (group, scene))
    known_libraries.remember(prefs.parent, project.root, read_identity(project.root))
    service = DesktopService(prefs)
    try:
        service.activate(primary.root, True, "127.0.0.1", preferred_port=0)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
            try:
                page = browser.new_page(locale="zh-CN", viewport={"width": 765, "height": 861})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.set_default_timeout(6000)
                check(page, service.server.admin_url, folder)
                assert not errors, errors
            finally:
                browser.close()
    finally:
        service.close()


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        run(Path(temp))
