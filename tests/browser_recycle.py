"""Reproduce empty groups and cross-directory restores on a disposable desktop profile."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests.browser_directory_revision import sample
from assetlibrary.local_catalogs import catalog_key
from assetlibrary import recycle


def main():
    out = Path(os.environ["QA_OUTPUT"])
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as folder, sample(folder) as (server, first, second, *_), sync_playwright() as pw:
        url = server.server.admin_url
        group_ids = [uuid4().hex for _ in range(3)]
        for library in (first, second):
            with library.connect(write=True) as db:
                parent = None
                for gid, name in zip(group_ids, ("工业设备", "输送线", "机械部件")):
                    db.execute("INSERT INTO folders VALUES(?,?,?)", (gid, parent, name))
                    parent = gid
                db.execute("UPDATE media SET folder=? WHERE kind!='scene'", (parent,))
        browser = pw.chromium.launch(executable_path=os.environ["CHROME_BIN"])
        page = browser.new_page(locale="zh-CN", color_scheme="dark", viewport={"width":1263,"height":974})
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        def capture(name):
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
            page.screenshot(path=out/(name+".png"))
        def click(selector):
            page.locator(selector).click()
        def ready():
            expect(page.locator("#recycle-bin")).to_be_visible()
        def trash():
            click("[data-act=pick]")
            click("#pick-all")
            click("#trash-picked")
            click("#confirm")
            expect(page.locator("#editor")).not_to_be_visible()
        try:
            # A bare home URL and its search / sort links must not fall back to one library.
            page.goto(url)
            ready()
            expect(page.locator("#scope-local-assets")).to_be_visible()
            for title in ("主目录", "副目录", "Example-0.1.0"):
                expect(page.locator(".local-source:not(.scene-tree) .source-title").filter(has_text=title)).to_have_count(1)
            capture("all-stores")
            click("[data-act=tree]")
            for title in ("主目录", "副目录", "Example-0.1.0"):
                expect(page.locator(".graph-node-group").filter(has_text=title)).to_have_count(1)
            capture("all-stores-tree")
            click("[data-act=grid]")
            page.goto(url+"#/?sort=name&q=独立样本")
            expect(page.locator("#result-count")).to_have_text("3 项资产")
            key = catalog_key(second.root)
            route = url+"#/local-assets?source="+key+"&folder="+group_ids[0]
            page.goto(route)
            ready()
            expect(page.locator("main h1")).to_have_text("工业设备")
            expect(page.locator("#result-count")).to_have_text("2 项资产")
            trash()
            expect(page.locator("main h1")).to_have_text("副目录")
            group = page.locator("#nav .tree-link").filter(has_text="工业设备")
            expect(group).to_have_count(1)
            expect(page.locator("#recycle-bin small")).to_have_text("2")
            page.goto(route)
            page.wait_for_function("!location.hash.includes('folder=')")
            expect(group).to_have_count(1)
            click(".empty-switch")
            expect(group).to_have_count(2)
            click(".empty-switch")
            expect(group).to_have_count(1)
            capture("catalog")
            click("#recycle-bin")
            expect(page.locator(".bin-row")).to_have_count(2)
            capture("trash")
            model = page.locator(".bin-row").filter(has_text="同名泵")
            model.locator("[data-purge]").click()
            click("#confirm")
            expect(page.locator("#error")).to_contain_text("仍在引用模型")
            click("#editor .dialog-actions .secondary")
            model.locator("[data-restore]").click()
            expect(page.locator(".bin-row")).to_have_count(1)
            expect(group).to_have_count(2)
            click("[data-purge='0']")
            expect(page.locator("#dialog-title")).to_have_text("彻底删除")
            click("#editor .dialog-actions .secondary")
            expect(page.locator(".bin-row")).to_have_count(1)
            click(".bin-tools [data-all]")
            click("[data-batch]")
            click("#confirm")
            expect(page.locator(".bin-row")).to_have_count(0)
            expect(page.locator("#recycle-bin small")).to_have_text("0")
            with first.connect() as db:
                assert db.execute("SELECT count(*) FROM media WHERE folder=? AND deleted IS NULL",(group_ids[-1],)).fetchone()[0]==2
            with second.connect() as db:
                assert db.execute("SELECT count(*) FROM media WHERE folder=?",(group_ids[-1],)).fetchone()[0]==1
            with second.connect(write=True) as db:
                key = uuid4().hex
                db.execute("INSERT INTO folders VALUES(?,NULL,?)", (key, "归档空组"))
                plan, *_ = recycle.preview(second, db, {"folder":key})
                recycle.apply(second, db, {"folder":key, "token":plan["token"]})
            page.reload()
            expect(page.locator(".bin-archive")).to_contain_text("归档空组")
            click("[data-forget]")
            expect(page.locator("#editor")).to_contain_text("归档空组")
            click("#confirm")
            expect(page.locator(".bin-archive")).to_have_count(0)
            with second.connect() as db:
                assert not recycle.groups(db)
            page.goto(url+"library-ui/access.html#keys")
            expect(page.locator("#key-total")).to_have_text("0")
            capture("keys")
            click("#scope-open")
            capture("key-form")
            page.keyboard.press("Escape")
            click("#account-link")
            expect(page.locator("#owner-state")).not_to_be_empty()
            capture("account")
            expect(page.locator("#credentials")).to_be_visible()
            capture("password")
            click("#cancel-owner")
            click("#settings-nav [href='#storage']")
            expect(page.locator("#shared-note")).to_be_visible()
            capture("storage")
            for theme in ["dark","light"]:
                page.emulate_media(color_scheme=theme)
                for w in [390, 1263]:
                    page.set_viewport_size({"width":w,"height":844})
                    for view in ["account","storage","keys","share","display","updates","api"]:
                        page.goto(url+"library-ui/access.html#"+view)
                        page.locator("[data-view="+view+"]").wait_for()
                        if view=="account":
                            expect(page.locator("#credentials")).to_be_visible()
                        if view=="storage":
                            page.locator("#identity").wait_for()
                        capture(f"{view}-{theme}-{w}")
            assert not errors,errors
            print("PASS isolated shared profile, three directories, duplicate IDs, restore, purge, cross-directory isolation and settings")
        finally:
            print("page errors",errors)
            page.screenshot(path=out/"last-recycle.png")
            browser.close()


if __name__=="__main__":
    main()
