"""Headless multi-directory regression. Set CHROME_BIN and optionally QA_OUTPUT and QA_PREFIX."""

import io
import json
import os
import shutil
import sys
import uuid
import zipfile
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright

from assetlibrary import catalog, known_libraries, production
from assetlibrary import local_catalogs as lc
from assetlibrary.desktop_service import DesktopService, read_identity
from assetlibrary.library import Library
from assetlibrary.web import create_app
from tests.browser_scene_transfer import seed


@contextmanager
def sample(base):
    base = Path(base)
    os.environ["LOCALAPPDATA"] = str(base / "profile")
    prefs = base / "profile" / "desktop.json"
    root = base / "主目录"
    app = create_app(root)
    model, doc, one, two, _ = seed(app)
    primary = Library(root)
    with primary.connect(write=True) as db:
        db.execute("UPDATE folders SET name='工厂场景' WHERE name='装配'")
        parent = db.execute("select id from folders where name='工厂场景'").fetchone()[
            0
        ]
        sub = uuid.uuid4().hex
        db.execute("insert into folders values(?,?,'实战记录')", (sub, parent))
        db.execute("UPDATE media SET folder=? where asset=?", (sub, model["id"]))
        catalog.set_labels(
            db,
            one["id"],
            ["实拍重建", "沙特36000", "现场重建", "超长名称标签设备制造装配演示"],
        )
        catalog.set_labels(db, two["id"], ["实拍重建"])
        db.execute("insert into projects values('p','示例','')")
        for i in range(4):
            production.create_work(
                db,
                dict(
                    name=["生产线导览", "水厂改造", "自动化教学", "设备展示"][i],
                    project_id="p",
                ),
            )
    other = base / "副目录"
    shutil.copytree(root, other)
    secondary = Library(other)
    with secondary.connect(write=True) as db:
        db.execute("update library_identity set instance_id=?", (uuid.uuid4().hex,))
        db.execute("delete from works")
    third = Library(base / "Example-0.1.0")
    with third.connect(write=True) as db:
        for i in range(3):
            digest, size = third.store(io.BytesIO(("sample " + str(i)).encode()))
            catalog.create(
                third,
                db,
                dict(name="独立样本 " + str(i + 1), kind="text"),
                [dict(name="example.txt", digest=digest, size=size)],
            )
    for lib in (secondary, third):
        known_libraries.remember(prefs.parent, lib.root, read_identity(lib.root))
    svc = DesktopService(prefs)
    try:
        svc.activate(primary.root, True, "127.0.0.1", preferred_port=0)
        yield svc, primary, secondary, third, one, parent
    finally:
        svc.close()


def evidence(n):
    p.wait_for_timeout(200)
    p.screenshot(path=R / (prefix + n + ".png"))
    print(
        n,
        p.locator("#result-count,#notice,#error,#message").all_inner_texts(),
        flush=True,
    )
    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (
        "page overflow"
    )


def click(sel):
    p.locator(sel).first.click()
    p.wait_for_timeout(220)


def goto(route):
    p.goto(route if route.startswith("http") else url + route)
    p.wait_for_timeout(430)


def measure():
    counts = p.evaluate("""()=>{
      let curves=document.querySelector('.graph-links').curves||[],hits=0;
      let nodes=[...document.querySelectorAll('.graph-node')].map(n=>[n.offsetLeft,n.offsetTop,n.offsetWidth,n.offsetHeight]);
      for(let [x,y,a,b,c,d,X,Y] of curves) for(let j=1;j<100;j++){
        const t=j/100,u=1-t,dx=x*u**3+3*a*t*u**2+3*c*u*t*t+X*t**3,dy=y*u**3+3*b*t*u**2+3*d*u*t*t+Y*t**3;
        if(nodes.some(([l,top,w,h])=>dx>l+1&&dx<l+w-1&&dy>top+1&&dy<top+h-1))hits++;
      }
      return [curves.length,nodes.length,hits]
    }""")
    print("graph", counts)
    assert counts[0] > 0 and counts[-1] == 0


def run():
    dirs = p.request.get(url + "api/v1/desktop/directories?items=assets").json()[
        "directories"
    ]
    key = next(d["key"] for d in dirs if d["current"])
    key2 = next(d["key"] for d in dirs if not d["current"] and d["asset_count"] == 4)
    with a.connect(write=True) as db:
        doc = db.execute("select id from versions where filename='one.txt'").fetchone()[
            0
        ]
        wid = db.execute("select id from works order by id desc limit 1").fetchone()[0]
        db.execute(
            "insert into work_versions values ('s',?,1,NULL,'','{}','abc','lead','2025-01-01')",
            (wid,),
        )
        db.execute(
            "insert into snapshot_members values('s','one.txt',?,0,'text')", (doc,)
        )
        db.execute(
            "insert into work_reviews values(1,'s','approve','','lead','2025-01-01')"
        )
        db.execute(
            "insert into deliveries values(1,'d','s','zh-CN','内部审片','demo','playable','internal','2025-01-01','2025-01-01','lead')"
        )
    goto("#/local-assets")
    assert p.locator("#result-count").inner_text().startswith("11 ")
    for v in ["list", "grid", "tree"]:
        click("[data-act=" + v + "]")
        t = p.locator(".tree-glyph")
        assert (
            t.bounding_box()["width"] >= 13
            and t.evaluate("e=>e.parentNode.getAttribute('aria-pressed')")
            == str(v == "tree").lower()
        )
        evidence("03-04-" + v)
    measure()
    node = p.locator(".graph-node-asset").filter(has_text="场景甲").first
    assert node.locator(".graph-tags>.asset-tags>.tagchip").count() == 2
    node.locator("button").first.focus()
    expect(p.locator(".graph-tag-popup .tagchip")).to_have_count(4)
    evidence("01-focus")
    p.keyboard.press("Escape")
    node.hover()
    expect(p.locator(".graph-tag-popup .tagchip")).to_have_count(4)
    click("[data-graph-zoom=in]")
    measure()
    click("[data-graph-zoom=out]")
    measure()
    group = '.graph-node-group:has-text("工厂场景") button'
    click(group)
    measure()
    click(group)
    measure()
    click(".graph-node-asset button")
    measure()
    evidence("02-branch")
    click("[data-tree-mode=works]")
    expect(p.locator(".graph-node").filter(has_text="V001").first).to_be_visible()
    measure()
    evidence("02-works")
    click("[data-tree-mode=groups]")
    click("#nav-switch")
    assert p.locator("#nav-reopen").bounding_box()["x"] < 3
    evidence("11-edge")
    click("#nav-reopen")
    click(".source-title button")
    expect(p.locator(".source-title button").first).to_have_attribute(
        "aria-expanded", "false"
    )
    click("#nav-switch")
    click("#nav-reopen")
    expect(p.locator(".source-title button").first).to_have_attribute(
        "aria-expanded", "false"
    )
    click(".source-title button")
    evidence("12-restored")
    link = p.locator(".local-source").filter(has_text="Example-0.1.0").first
    assert link.locator("button").count() == 0 and "3 项资产" in link.inner_text()
    link.locator("a").first.click()
    expect(p.locator("#result-count")).to_have_text("3 项资产")
    evidence("16-leaf")
    goto("#/local-scenes?source=" + key + "&folder=" + parent)
    expect(p.locator("#result-count")).to_have_text("1 个场景")
    assert not p.locator("[data-act=local-manage]").count()
    evidence("05-source")
    goto("#/local-scenes")
    click("[data-act=grid]")
    click(".filter-disclosure summary")
    p.locator("#tag-query").fill("无此标签")
    expect(p.locator(".tag-options .help")).to_be_visible()
    p.locator("#tag-query").fill("")
    for tag in ["实拍重建", "沙特36000"]:
        box = p.locator('.tag-options input[value="' + tag + '"]')
        box.focus()
        p.keyboard.press("Space")
        p.wait_for_timeout(320)
    expect(p.locator("#result-count")).to_have_text("2 个场景")
    evidence("08-filter")
    p.keyboard.press("Escape")
    p.locator("#sort").select_option("name")
    p.wait_for_timeout(350)
    start = p.url
    click(".asset-card")
    click(".detail-top a.back")
    expect(p).to_have_url(start)
    expect(p.locator("#result-count")).to_have_text("2 个场景")
    evidence("07-return")
    click("[data-act=pick]")
    click("#pick-all")
    with p.expect_download(timeout=7000) as dl:
        click("#download-picked")
    with zipfile.ZipFile(dl.value.path()) as z:
        inv = json.loads(z.read("selection-package.json"))
        assert len(set(i["source"] for i in inv["scenes"])) == 2
        for sc in inv["scenes"]:
            with zipfile.ZipFile(io.BytesIO(z.read(sc["path"]))) as nested:
                assert nested.testzip() is None
                print("scene", sc["version"], nested.namelist()[:6])
                assert any(x.lower().endswith(".glb") for x in nested.namelist())
    evidence("06-zip")
    click("#move-picked")
    for sel in p.locator("#fields select").all():
        sel.select_option(index=1)
    assert set(p.locator(".batch-target strong").all_inner_texts()) == {"主目录", "副目录"}
    evidence("06-preview")
    requests = []

    def partial(route):
        requests.append(route.request.url)
        if len(requests) == 2:
            route.fulfill(status=409, json={"error": "模拟此目录写入失败"})
        else:
            route.continue_()

    p.route("**/assets/move?*", partial)
    click("#confirm")
    expect(p.locator("#error")).to_be_visible()
    evidence("06-retry")
    click("#confirm")
    assert len(requests) == 3 and requests[1] == requests[2]
    p.unroute("**/assets/move?*")
    click("[data-act=pick]")
    click("#pick-all")
    click("#trash-picked")
    click("#confirm")
    expect(p.locator("#result-count")).to_have_text("0 个场景")
    click("[data-act=undo-batch]")
    expect(p.locator("#result-count")).to_have_text("2 个场景")
    evidence("06-restored")
    goto("#/local-assets?source=" + key)
    click("#library-sidebar [data-act=tags]")
    p.locator("#tag-search").fill("实拍重建")
    click(".tag-row:visible [data-rename]")
    p.keyboard.press("Escape")
    click(".tag-row:visible [data-rename]")
    p.locator("[name=tag]").fill("重建复核")
    evidence("13-edit")
    click("[data-save]")
    with b.connect() as db:
        assert db.execute("select count(*) from tags where name='实拍重建'").fetchone()[
            0
        ]
    with a.connect() as db:
        assert db.execute("select count(*) from tags where name='重建复核'").fetchone()[
            0
        ]
    click(".tag-row:visible [data-remove]")
    evidence("13-confirm")
    p.keyboard.press("Escape")
    goto("#/local-assets")
    click("[data-act=list]")
    click("[data-act=pick]")
    click("#pick-all")
    p.locator("#search").fill("场景甲")
    p.wait_for_timeout(500)
    expect(p.locator("#pick-count")).to_contain_text("隐藏 9")
    evidence("15-hidden")
    click("[data-act=pick]")
    p.locator("#search").fill("")
    p.wait_for_timeout(450)
    goto("#/?scope=directory&kind=scene")
    evidence("07-legacy")
    goto("works/")
    expect(p.locator(".work-record")).to_have_count(4)
    expect(p.locator(".work-record").last).to_contain_text("已通过")
    expect(p.locator("#work-source")).to_contain_text("副目录")
    evidence("10-works")
    click(".work-record a")
    click("#content>a")
    expect(p.locator(".work-record")).to_have_count(4)
    p.locator("#channel").fill("另一渠道")
    click("[data-action=filter]")
    assert (
        p.locator(".work-record").count() == 4
        and "尚无交付" in p.locator(".work-record").last.inner_text()
    )
    p.locator("#work-source").select_option(key2)
    p.wait_for_timeout(300)
    evidence("09-empty")
    click("[data-action=reset]")
    p.locator("#q").fill("不存在")
    click("[data-action=filter]")
    evidence("09-filter")
    click("[data-action=reset]")
    backup = b.root.with_name("offline")
    b.root.rename(backup)
    try:
        p.reload()
        evidence("09-offline")
        expect(p.locator(".work-error")).to_be_visible()
    finally:
        backup.rename(b.root)
    click("[data-action=retry]")
    expect(p.locator(".work-error")).to_have_count(0)
    goto(url2 + "#/local-assets")
    click(".local-indicator")
    expect(p.locator(".directory-info")).to_be_visible()
    locations = p.locator(".store-location")
    expect(locations).to_have_count(3)
    expect(locations.first.locator("strong")).to_have_text("副目录")
    expect(locations.first.locator("code")).to_have_text(str(b.root))
    expect(locations.first.locator('a[href="/api/backup"]')).to_have_count(1)
    expect(locations.locator('a[href="/api/backup"]')).to_have_count(1)
    evidence("14-location")
    assert not errors, errors


if __name__ == "__main__":
    prefix = os.environ.get("QA_PREFIX", "one-")
    from tempfile import mkdtemp

    R = Path(os.getenv("QA_OUTPUT") or mkdtemp(prefix="directory-qa-"))
    R.mkdir(exist_ok=True, parents=True)
    print(R)
    with (
        TemporaryDirectory() as base,
        sample(base) as (s, a, b, c, one, parent),
        sync_playwright() as pw,
    ):
        browser = pw.chromium.launch(executable_path=os.environ["CHROME_BIN"])
        p = browser.new_page(
            locale="zh-CN",
            color_scheme="dark" if prefix.startswith("two") else "light",
            viewport=dict(width=1263 if prefix.startswith("one") else 1110, height=974),
        )
        p.set_default_timeout(4200)
        url = s.server.admin_url
        key2 = lc.catalog_key(b.root)
        url2 = s.open_local_view(key2)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on(
            "response",
            lambda r: (
                print("HTTP", r.status, r.url)
                if r.status >= 400 and "updates" not in r.url
                else None
            ),
        )
        p.add_init_script("""const d=CanvasRenderingContext2D.prototype,b=d.bezierCurveTo,m=d.moveTo;
          d.moveTo=function(...args){this.start=args;return m.apply(this,args)};
          d.bezierCurveTo=function(...args){(this.canvas.curves||=[]).push([...this.start,...args]);return b.apply(this,args)}""")
        try:
            run()
            print("ALL PASS")
        finally:
            print(errors)
            evidence("last")
            browser.close()
