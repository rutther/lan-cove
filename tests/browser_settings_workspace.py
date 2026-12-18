"""Drive real local, owner, keyless and key sessions against disposable libraries."""
import argparse
import contextlib
import hashlib
import json
import os
import sqlite3
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


@contextlib.contextmanager
def serve(command, root, *options):
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", LOCALAPPDATA=str(root.parent/"launcher"))
    process = subprocess.Popen([*command, "serve", "--port", "0",
                                "--no-browser", "--data-dir", str(root), *options],
                               stdout=subprocess.PIPE, env=env, encoding="utf8")
    try:
        base = process.stdout.readline().strip()
        console = process.stdout.readline().split()[-1] if options else base
        if not base.startswith("http"):
            raise RuntimeError("Server did not announce a listener")
        yield base, console
    finally:
        process.terminate()
        process.wait(timeout=15)


def click_nav(page, key):
    if key in ("keys","account","share"):
        if not page.locator("#access-tabs").is_visible():
            click_nav(page,"keys-root")
        link = page.locator(f'#access-tabs a[href="#{key}"]')
        link.click()
        expect(link).to_have_attribute("aria-current","page")
        expect(page.locator(f'[data-view="{key}"]')).to_be_visible()
        return
    if key=="keys-root":key="keys"
    toggle = page.locator("#settings-toggle")
    nav = page.locator("#settings-nav")
    if toggle.is_visible() and not nav.is_visible():
        toggle.click()
    link = nav.locator(f'a[href="#{key}"]')
    link.click()
    expect(link).to_have_attribute("aria-current", "page")
    expect(page.locator(f'[data-view="{key}"]')).to_be_visible()


def mobile_menu_survives_owner_loading(page):
    pending = []
    page.route("**/api/access/owner", lambda route: pending.append(route), times=1)
    with page.expect_request("**/api/access/owner"):
        page.reload(wait_until="commit")
        expect(page.locator('[data-view="share"]')).to_be_visible()
    toggle = page.locator("#settings-toggle")
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    pending.pop().continue_()
    expect(page.locator("#account-link")).to_be_visible()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    page.locator('#settings-nav a[href="#keys"]').press("Enter")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(toggle).to_be_focused()
    toggle.press("Enter")
    expect(toggle).to_have_attribute("aria-expanded", "true")
    page.locator('#settings-nav a[href="#keys"]').press("Escape")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(toggle).to_be_focused()


def locale(page, lang):
    menu = page.locator(".studio-header [data-lc-language]")
    menu.locator("summary").focus()
    page.keyboard.press("Enter")
    menu.locator(f'[lang="{lang}"]').click()


def local_tasks(browser, base, tmp, evidence, report):
    page = browser.new_page(viewport={"width":1010, "height":820}, accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    lang=report["task_language"]
    page.goto(base + "library-ui/storage.html#backup")
    expect(page.locator("#op-title")).to_have_text("备份当前库")
    assert page.url.endswith("access.html#storage/backup")
    if lang=="en":locale(page,"en")
    click_nav(page, "share")
    click_nav(page, "storage")
    expect(page.locator("#identity")).not_to_be_empty()
    page.go_back()
    expect(page.locator('[data-view=share]')).to_be_visible()
    page.go_forward()
    expect(page.locator('[data-page=locations]')).to_be_visible()
    page.reload()
    expect(page.locator("#disk-free")).not_to_be_empty()
    expect(page.locator("#disk-used")).not_to_be_empty()
    expect(page.locator("#disk-total")).not_to_be_empty()
    for width in (1355, 1759, 2560, 1010):
        page.set_viewport_size({"width":width,"height":820})
        assert page.locator(".studio-nav a:visible").evaluate_all("nodes=>nodes.map(a=>a.getAttribute('href'))")==[
            "/works/", "/library-ui/access.html#storage", "/library-ui/access.html#keys"]
        assert page.evaluate("""()=>document.querySelector(".task-lookup").getBoundingClientRect().bottom <=
            document.querySelector("#transfer-title").getBoundingClientRect().top""")
    if evidence: page.screenshot(path=evidence/"settings-storage.png")
    page.locator('a[href="#storage/import"]').click()
    source = tmp/"originals"
    source.mkdir()
    raw=Path("assetlibrary/demo/sensor.glb").read_bytes()
    doc=source/"泵体.glb"
    doc.write_bytes(raw)
    page.locator("#asset-files").set_input_files(doc)
    page.locator('#ingest [name=name]').fill("泵体归档")
    locale(page, "zh-CN" if lang=="en" else "en")
    expect(page.locator('#ingest [name=name]')).to_have_value("泵体归档")
    locale(page,lang)
    expect(page.locator('#ingest [name=name]')).to_have_value("泵体归档")
    expect(page.locator("#chosen-files li span")).to_contain_text("泵体.glb · ")
    expect(page.locator("#chosen-files button")).to_be_visible()
    # Deliver the commit to the real server, then interrupt its response once.
    def interrupt_commit(route):
        response=route.fetch()
        assert response.ok
        route.abort("connectionreset")
    page.route("**/api/v2/imports/*/commit",interrupt_commit,times=1)
    page.locator("#commit").click()
    expect(page.locator("#msg")).not_to_be_empty()
    page.locator("#commit").click()
    expect(page.locator("#saved-asset")).to_be_visible(timeout=15000)
    report["commit_response_loss"]="Retried the committed upload; exactly one managed asset was created."
    managed=page.locator("#saved-asset").get_attribute("href")
    page.locator("#asset-files").set_input_files(doc)
    page.locator('#ingest [name=source_mode]').select_option("referenced")
    page.locator("#add-source").click()
    page.locator('#root [name=name]').fill("原件")
    page.locator('#root-path').fill(str(source))
    page.locator('#root .primary').click()
    expect(page.locator('#ingest')).to_be_visible()
    page.locator('#ingest [name=name]').fill("泵体外部")
    page.locator("#commit").click()
    expect(page.locator("#saved-asset")).to_be_visible()
    referenced=page.locator("#saved-asset").get_attribute("href")
    assert referenced != managed
    page.locator("#notes-card summary").click()
    page.locator('#source-note [name=name]').fill("泵体线索")
    page.locator('#source-note [name=source]').fill("https://example.org/pump")
    page.locator("#source-note button").click()
    expect(page.locator("#msg")).to_contain_text("Source saved" if lang=="en" else "已保存出处")
    note=page.locator("#saved-asset").get_attribute("href")
    assert len({managed,referenced,note})==3
    report["assets"]={}
    for mode,link in [("managed",managed),("referenced",referenced),("source_only",note)]:
        asset=link.split("/")[-1]
        detail=page.request.get(base+"api/v1/assets/"+asset).json()
        assert detail["name"].startswith("泵体")
        version=detail["versions"][0]["id"]
        members=page.request.get(base+f"api/v2/assets/{asset}/versions/{version}/members").json()
        assert members["source_mode"]==mode
        if mode=="referenced":assert detail["kind"]=="model"
        report["assets"][mode]={"name":detail["name"],"members":len(members["members"]),"external":len(members["external"])}
        if mode=="referenced":
            response=page.request.get(base+f"api/v2/external/{version}/"+doc.name)
            assert response.body()==raw
            doc.rename(source/"offline.txt")
            missing=page.request.get(base+f"api/v2/external/{version}/"+doc.name)
            assert missing.status==422
            (source/"offline.txt").rename(doc)
            report["missing_external_status"]=missing.status
    page.goto(base+"library-ui/storage.html#backup")
    target=tmp/"备份.zip"
    page.locator("#target").fill(str(source))
    page.locator("#prepare").click()
    expect(page.locator("#msg")).not_to_be_empty()
    assert not page.locator("#execute").is_visible()
    page.locator("#target").fill(str(target))
    page.locator("#prepare").click()
    page.locator("#execute").click()
    expect(page.locator("#progress")).to_contain_text(str(target),timeout=25000)
    assert target.is_file()
    with zipfile.ZipFile(target) as archive:
        manifest=json.loads(archive.read("manifest.json"))
        assert manifest["external_excluded"][0]["sha256"]==hashlib.sha256(raw).hexdigest()
    page.goto(base+"library-ui/storage.html#restore")
    restored=tmp/"restored"
    page.locator("#zip-file").set_input_files(target)
    page.locator("#target").fill(str(restored))
    page.locator("#prepare").click()
    page.locator("#execute").click()
    expect(page.locator("#progress")).to_contain_text(str(restored),timeout=30000)
    assert (restored/"library.sqlite3").is_file()
    digest=hashlib.sha256(raw).hexdigest()
    managed_blob=next((tmp/"local").rglob(digest))
    managed_blob.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
    page.goto(base+"library-ui/storage.html#verify")
    page.locator("#prepare").click()
    page.locator("#execute").click()
    expect(page.locator("#resume")).to_be_visible(timeout=20000)
    expect(page.locator("#progress")).to_contain_text("differs" if lang=="en" else "不同")
    managed_blob.write_bytes(raw)
    page.locator("#resume").click()
    expect(page.locator("#progress")).to_contain_text("verified" if lang=="en" else "一致",ignore_case=True,timeout=20000)
    report["verification_recovery"]="Altered a disposable managed original; verification failed, then resumed after restoring its bytes."
    page.goto(base+"library-ui/storage.html#roots")
    page.locator("#root-details summary").click()
    cache=tmp/"cache";cache.mkdir()
    page.locator('#root [name=purpose]').select_option("cache")
    page.locator('#root [name=name]').fill("测试缓存")
    page.locator('#root-path').fill(str(cache))
    page.locator('#root .primary').click()
    expect(page.locator("#roots")).to_contain_text("测试缓存")
    generated=cache/"generated";generated.mkdir()
    candidate=generated/"frame.cache";candidate.write_bytes(b"cached")
    changed=generated/"changed.cache";changed.write_bytes(b"original")
    keep=generated/"readme.txt";keep.write_bytes(b"retain")
    page.goto(base+"library-ui/storage.html#cleanup")
    page.locator("#prepare").click()
    expect(page.locator("#execute")).to_be_visible()
    changed.write_bytes(b"modified-after-preflight")
    page.locator("#execute").click()
    expect(page.locator("#progress")).to_contain_text("Freed" if lang=="en" else "已释放",timeout=15000)
    assert not candidate.exists() and keep.exists()
    assert changed.read_bytes()==b"modified-after-preflight"
    report["cleanup"]={"generated_file_removed":True,"unrelated_preserved":True,"changed_since_preflight_preserved":True}
    page.goto(base+"library-ui/scene-preferences.html")
    expect(page.locator("#display-pane")).to_be_visible()
    expect(page.locator("#test-raster")).to_be_enabled(timeout=30000)
    page.locator("#test-raster").click()
    expect(page.locator("#test-raster")).to_be_enabled(timeout=60000)
    report["raster"]=page.locator("#raster-results").inner_text()
    for kind in ("gpu","gl"):
        field=page.locator(f'#raster-preference [value={kind}]')
        if field.is_enabled():
            field.check()
            assert page.evaluate("localStorage.getItem('lancove.scene.raster')")==kind
            page.reload()
            expect(field).to_be_checked()
    page.locator("#test-raster").click()
    expect(page.locator("#test-raster")).to_be_enabled(timeout=60000)
    if evidence: page.screenshot(path=evidence/"settings-display.png")
    saved=page.evaluate("localStorage.getItem('lancove.scene.raster')")
    page.set_viewport_size({"width":1440,"height":960})
    page.goto(base+"library-ui/scene.html")
    expect(page.locator("#add")).to_be_enabled(timeout=60000)
    page.locator("#add").click()
    choice=page.locator("#models .choice").filter(has_text="泵体归档")
    choice.locator("button").click()
    expect(choice.locator(".row")).to_have_count(2)
    choice.locator(".row").nth(1).locator("button").click()
    expect(page.locator("#picker")).not_to_be_visible(timeout=20000)
    page.locator("#settings").click()
    expect(page.locator("#raster")).to_be_enabled()
    if "WebGPU" in report["raster"] and "ms / frame" in report["raster"].split("WebGL")[0]:
        page.locator("#raster").select_option("gpu")
        expect(page.locator("#active-raster")).to_contain_text("WebGPU",timeout=60000)
    assert page.evaluate("localStorage.getItem('lancove.scene.raster')")==saved
    page.locator("#photo").click()
    page.locator("#take-photo").click()
    page.locator('#shoot [value=quick]').check()
    page.locator("#photo-size").select_option("1280")
    page.locator("#render-photo").click()
    expect(page.locator("#download-photo")).to_be_visible(timeout=60000)
    with page.expect_download() as downloading:
        page.locator("#download-photo").click()
    destination=tmp/"preview.png";downloading.value.save_as(destination)
    png=destination.read_bytes()
    assert png.startswith(b"\x89PNG")
    assert struct.unpack(">II",png[16:24])==(1280,720)
    if evidence:(evidence/"scene-photo-720p.png").write_bytes(png)
    report["scene_photo"]={"width":1280,"height":720,"bytes":len(png),"default_after_scene_override":saved}
    page.goto(base+"library-ui/access.html#share")
    for width in (1208,1010,390):
        page.set_viewport_size({"width":width,"height":820})
        if width==390:
            mobile_menu_survives_owner_loading(page)
        click_nav(page,"storage")
        expect(page.locator("#identity")).not_to_be_empty()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        click_nav(page,"share")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.locator("#recheck").click()
        expect(page.locator("#checked-status")).not_to_be_empty()
        click_nav(page,"api")
        expect(page.locator("#docs-content h1").first).to_be_visible()
        if width>740:
            page.wait_for_function("""() => {
                const [toc, article] = ['.docs-layout .contents','#docs-content'].map(
                    selector => document.querySelector(selector).getBoundingClientRect());
                return Math.abs(toc.top-article.top)<1 && Math.abs(toc.bottom-article.bottom)<1
                    && Math.abs(article.bottom-innerHeight)<2;
            }""",timeout=5000)
        else:
            page.locator("#toc-toggle").click()
            expect(page.locator("#endpoint-search")).to_be_visible()
            page.locator("#toc-toggle").click()
        click_nav(page,"share")
        if width==390 and evidence:page.screenshot(path=evidence/"settings-share-mobile.png")
    page.set_viewport_size({"width":1010,"height":820})
    page.locator(".appearance summary").click()
    page.locator('.appearance [name=mode][value=dark]').check()
    page.locator(".appearance summary").click()
    if evidence:
        # The shell animates theme changes. Capture after the header settles.
        page.screenshot(path=evidence/"settings-share-dark.png",animations="disabled")

    # Dark surfaces must be distinguishable even without the accent color.
    click_nav(page,"keys")
    expect(page.locator("#create")).to_be_visible()
    def dark_levels():
        return page.evaluate(r"""() => {
          const gray = selector => {
            const bg=getComputedStyle(document.querySelector(selector)).backgroundColor;
            const [r,g,b]=bg.match(/\d+/g).map(Number);
            if (r!==g || r!==b || !bg.startsWith('rgb(')) throw Error(selector+' '+bg);
            return r;
          };
          return [gray('.settings-content'),gray('#create'),gray('#create .receipt'),
                  gray('#guest-name'),gray('#create .options'),
                  gray('#create [data-days][aria-pressed=true]'),gray('#access-tabs [aria-current]')];
        }""")
    page.locator("#access-tabs [aria-current]").hover()
    levels=dark_levels()
    canvas,editor,review,field,track,selected,tab=levels
    assert canvas==0 and editor==tab and editor-canvas>=12 and review-editor>=12, levels
    assert field<editor and selected-track>=24, levels
    page.locator('#create [data-days="7"]').click()
    expect(page.locator('#create [data-days="7"]')).to_have_attribute('aria-pressed','true')
    assert dark_levels()[5]==selected
    if evidence:
        page.screenshot(path=evidence/"settings-keys-dark.png",animations="disabled")

    page.goto(base+"library-ui/storage.html#migrate")
    new=tmp/"migrated"
    page.locator("#target").fill(str(new))
    page.locator("#prepare").click()
    page.locator("#execute").click()
    expect(page.locator("#progress")).to_contain_text(str(new),timeout=30000)
    with contextlib.closing(sqlite3.connect(new/"library.sqlite3")) as db:
        assert db.execute("SELECT count(*) FROM media WHERE deleted IS NULL").fetchone()[0]==3
    with contextlib.closing(sqlite3.connect(tmp/"local"/"library.sqlite3")) as db:
        assert db.execute("SELECT max(retired) FROM write_barrier").fetchone()[0]==1
    with contextlib.closing(sqlite3.connect(restored/"library.sqlite3")) as db:
        assert db.execute("SELECT count(*) FROM media WHERE deleted IS NULL").fetchone()[0]==3
    report["migration"]={"old_library_read_only":True,"new_live_assets":3}
    report["backup_restored"]=True
    report["layout_widths"]=[1208,1010,390]
    assert not errors, errors
    page.close()


def shared_tasks(browser, base, console, evidence, report):
    owner=browser.new_page(viewport={"width":1208,"height":820})
    visitor=browser.new_page()
    remote=browser.new_page()
    owner.goto(console+"library-ui/access.html#account")
    if report["task_language"]=="en":locale(owner,"en")
    owner.locator('#credentials [name=username]').fill("qaOwner")
    password=os.urandom(16).hex()
    field=owner.locator('#credentials [name=password]')
    field.fill("abc");owner.locator("#credentials .primary").click()
    assert field.evaluate("el=>el.validity.tooShort")
    field.fill(password)
    owner.locator("#show-password").click()
    assert field.get_attribute("type")=="text"
    owner.locator("#show-repeat").click()
    expect(owner.locator("#repeat-password")).to_have_attribute("type","text")
    owner.locator("#show-repeat").click()
    owner.locator("#repeat-password").fill(password+"x")
    owner.locator("#credentials .primary").click()
    expect(owner.locator("#match-error")).to_be_visible()
    owner.locator("#repeat-password").fill(password)
    owner.locator("#show-password").click()
    owner.locator("#credentials .primary").click()
    expect(owner.locator("#owner-name")).to_have_text("qaOwner")
    remote.goto(base+"library-ui/access.html")
    if report["task_language"]=="en":locale(remote,"en")
    remote.locator("#login-panel details summary").click()
    remote.locator('#remote-login [name=username]').fill("qaOwner")
    remote.locator('#remote-login [name=password]').fill(password)
    remote.locator('#remote-login .primary').click()
    expect(remote.locator("#key-management")).to_be_visible()
    if "127.0.0.1" not in base:
        remote.goto(base+"library-ui/scene-preferences.html")
        expect(remote.locator("#raster-results dt")).to_have_count(2,timeout=30000)
        assert not remote.evaluate("isSecureContext")
        assert remote.locator('#raster-preference [value=gpu]').is_disabled()
        report["insecure_lan_gpu"]="WebGPU unavailable with reason; no preference change"
    click_nav(owner,"share")
    assert owner.request.get(console+"api/access/keys").json()["lan_bound"] == ("127.0.0.1" not in base)
    owner.locator("#require").uncheck()
    if owner.locator("#policy-form .primary").is_enabled():owner.locator("#policy-form .primary").click()
    visitor.goto(base+"library/")
    expect(visitor.locator("#main h1,main h1").first).to_be_visible()
    assert visitor.request.get(base+"api/v1/info").json()["can_manage"] is False
    assert visitor.request.get(base+"api/access/keys").status==403
    owner.locator("#require").check()
    owner.route("**/api/access/policy",lambda route:route.fulfill(status=503,content_type="application/json",
               body=json.dumps({"error":"QA simulated unavailable service"})),times=1)
    owner.locator("#policy-form .primary").click()
    expect(owner.locator("#policy-result")).to_contain_text("unavailable service")
    assert visitor.request.get(base+"api/v1/info").status==200
    owner.locator("#policy-form .primary").click()
    expect(owner.locator("#policy-result")).not_to_be_empty()
    assert visitor.request.get(base+"api/v1/info").status in (401,403)
    click_nav(owner,"keys")
    expect(owner.locator("#create")).to_be_visible()
    # Review is read-only. The interactive directory field and review must not
    # show the same prompt. Opening and cancelling defaults must leave no grants.
    assert owner.locator("#scope-value").inner_text()!=owner.locator("#pass-scope").inner_text()
    owner.locator("#preset-open").click()
    # The palette is a shell preference, not a per-permission status. Test a
    # separate dialog as well as controls inside the settings workspace.
    assert owner.evaluate("""() => {
        const root=document.documentElement, old=root.dataset.accent;
        const colors=()=>{
            const nodes=document.querySelectorAll("#create .primary,#scope-open,#access-tabs [aria-current],#preset .preset-modes button,#default-options input");
            return Array.from(nodes,el=>{
                const s=getComputedStyle(el);
                return [s.color,s.backgroundColor,s.borderColor,s.accentColor,s.boxShadow].join("/");
            }).join("|");
        };
        try {
            const samples=["blue","orange","rose","teal","purple","white"].map(accent=>{
                root.dataset.accent=accent;
                return colors();
            });
            return new Set(samples).size===1;
        } finally {
            if(old==null) delete root.dataset.accent;
            else root.dataset.accent=old;
        }
    }""")
    owner.locator('[data-preset="15"]').click()
    expect(owner.locator("#default-options input:checked")).to_have_count(4)
    owner.locator("#default-options label").last.click()
    expect(owner.locator("#default-options input:checked")).to_have_count(3)
    assert owner.locator("#default-options input").evaluate_all(
        "items => new Set(items.map(el => Math.round(el.getBoundingClientRect().right))).size") == 1
    owner.keyboard.press("Escape")
    expect(owner.locator("#extra input:checked")).to_have_count(0)
    expect(owner.locator("#preset-open")).to_be_focused()
    owner.locator("#preset-open").click()
    owner.locator('[data-preset="1"]').click()
    owner.locator("#defaults .primary").click()
    expect(owner.locator("#extra input:checked")).to_have_count(1)
    owner.locator('[data-mode="0"]').click()
    owner.locator('#create [name=name]').fill("QA read")
    scope=owner.locator('#create [name=scope]')
    download=owner.locator('#create [name=download]')
    expect(scope).to_have_value("")
    expect(download).not_to_be_checked()
    owner.locator("#create .primary").click()
    expect(owner.locator("#directory")).to_be_visible()
    owner.locator("#whole").check()
    owner.locator("#clear-scope").click()
    expect(scope).to_have_value("")
    owner.locator("#whole").check()
    owner.locator("#scope-done").click()
    owner.locator('[data-mode="1"]').click()
    expect(download).to_be_checked()
    owner.locator("#create .primary").click()
    expect(owner.locator("#confirm-download input")).to_be_focused()
    owner.locator("#confirm-download input").check()
    owner.locator("#create .primary").click()
    expect(owner.locator("#secret")).to_be_visible()
    code=owner.locator("#secret").input_value()
    owner.locator("#issued [data-close]").click()
    visitor.goto(base+"library-ui/access.html")
    if report["task_language"]=="en":locale(visitor,"en")
    visitor.locator('#login [name=code]').fill(code)
    visitor.locator('#login .primary').click()
    visitor.wait_for_url("**/library/")
    expect(visitor.locator("main h1").first).to_be_visible()
    vi=visitor.request.get(base+"api/v1/info").json()
    assert not vi["can_manage"] and vi["can_download"]
    assert visitor.request.get(base+"api/access/keys").status==403
    click_nav(owner,"account")
    expect(owner.locator("#session-count")).to_have_text("1")
    if evidence:owner.screenshot(path=evidence/"settings-account.png")
    owner.locator("#sign-out-all").click()
    owner.locator("#confirm-signout").click()
    expect(owner.locator("#session-count")).to_have_text("0")
    assert remote.request.get(base+"api/access/keys").status in (401,403)
    assert visitor.request.get(base+"api/v1/info").status==200
    expect(owner.locator("#owner-name")).to_have_text("qaOwner")
    owner.locator("#disable-owner").click();owner.locator("#confirm-disable").click()
    expect(owner.locator("#credential-panel")).not_to_have_class("settings-task configured")
    expect(owner.locator("#disable-row")).to_be_hidden()
    expect(owner.locator("#owner-name")).not_to_have_text("qaOwner")
    assert remote.request.get(base+"api/access/keys").status in (401,403)
    assert visitor.request.get(base+"api/v1/info").status==200
    report["permissions"]=["remote owner signed in","keyless visitor read only","key enforced after save","download key signed in","owner disabled; visitor key retained"]
    for p in (owner,remote,visitor):p.close()


def legacy_source_task(browser, command, wheel, tmp, evidence):
    root=tmp/"legacy-1.8.2"
    # Run the earlier release only to generate data; all user interaction runs on the candidate.
    script="""import json,sys
sys.path.insert(0,sys.argv[1])
from assetlibrary import __version__
from assetlibrary.web import create_app
assert __version__=="1.8.2",__version__
client=create_app(sys.argv[2]).test_client()
headers={"X-Library-Request":"1"}
job=client.post("/api/v2/imports",json={"name":"旧版出处","source_mode":"source_only","source":"https://example.org/old-pump","files":[]},headers=headers)
assert job.status_code==201,job.data
saved=client.post("/api/v2/imports/"+job.json["id"]+"/commit",json={},headers=headers)
assert saved.status_code==200,saved.data
older=client.post("/api/v2/imports",json={"name":"旧版已补件","source_mode":"source_only","source":"https://example.org/received","files":[]},headers=headers)
filled=client.post("/api/v2/imports/"+older.json["id"]+"/commit",json={},headers=headers).json["asset_id"]
import io
asset=client.get("/api/v1/assets/"+filled).json
updated=client.post("/api/v1/assets/"+filled+"/versions",data={"meta":json.dumps({"rev":asset["rev"]}),"files":(io.BytesIO(b"original"),"part.txt")},headers=headers)
assert updated.status_code==201,updated.data
print(json.dumps([saved.json["asset_id"],saved.json["version_id"],filled]))"""
    env=dict(os.environ,PYTHONUTF8="1")
    output=subprocess.check_output([command[0],"-I","-c",script,str(wheel.resolve()),str(root)],encoding="utf8",env=env)
    asset,original,filled=json.loads(output)
    with serve(command,root) as (base,_):
        page=browser.new_page()
        page.goto(base+"library/#/a/"+asset)
        expect(page.locator("h1").filter(has_text="旧版出处")).to_be_visible()
        page.locator('[data-act="version"]').click()
        raw=Path("assetlibrary/demo/sensor.glb").read_bytes()
        page.locator('#editor [name=files]').set_input_files({"name":"sensor.glb","mimeType":"model/gltf-binary","buffer":raw})
        page.locator("#confirm").click()
        expect(page.locator("#editor")).not_to_be_visible()
        page.reload()
        expect(page.locator("h1").filter(has_text="旧版出处")).to_be_visible()
        detail=page.request.get(base+"api/v1/assets/"+asset).json()
        current,old=detail["versions"]
        assert old["id"]==original
        modes=[page.request.get(base+f"api/v2/assets/{asset}/versions/{v['id']}/members").json()["source_mode"] for v in (old,current)]
        assert modes==["source_only","managed"]
        assert page.request.get(base+"api/v1/versions/"+current["id"]+"/files/0").body()==raw
        traits=page.request.get(base+"api/v2/assets?q=old-pump").json()["items"]
        assert len(traits)==1
        result={"created_with":"1.8.2","source_wheel_sha256":hashlib.sha256(wheel.read_bytes()).hexdigest(),
                "version_modes":modes,"same_asset_id":True,"uploaded_original_bytes":len(raw),
                "asset_availability":traits[0]["traits"]["availability"]}
        assert result["asset_availability"]=="managed"
        prefilled=page.request.get(base+"api/v2/assets?q=received").json()["items"]
        assert len(prefilled)==1 and prefilled[0]["id"]==filled
        assert prefilled[0]["traits"]["availability"]=="managed"
        result["already_filled_before_upgrade"]="managed"
        if evidence:
            (evidence/"legacy-source.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
            page.screenshot(path=evidence/"legacy-source.png")
        page.close()
        return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--server-python",required=True)
    parser.add_argument("--installed",action="store_true",help="Use isolated mode to load the wheel installed in server-python")
    parser.add_argument("--task-language",choices=("zh-CN","en"),default="en")
    parser.add_argument("--legacy-wheel",type=Path)
    parser.add_argument("--legacy-only",action="store_true")
    parser.add_argument("--chrome")
    parser.add_argument("--evidence",type=Path)
    parser.add_argument("--lan-host",default="127.0.0.1")
    args=parser.parse_args()
    command=[args.server_python, "-X", "utf8"]+(["-I"] if args.installed else [])+["-m","assetlibrary.cli"]
    if args.evidence:args.evidence.mkdir(parents=True,exist_ok=True)
    report={"client":"Same-host independent Chromium contexts","shared_host":args.lan_host,"task_language":args.task_language}
    with tempfile.TemporaryDirectory() as raw, sync_playwright() as pw:
        tmp=Path(raw)
        browser=pw.chromium.launch(executable_path=args.chrome,headless=True,
                                   args=["--enable-unsafe-swiftshader","--no-proxy-server"])
        if args.legacy_wheel:
            report["legacy_source"]=legacy_source_task(browser,command,args.legacy_wheel,tmp,args.evidence)
        if not args.legacy_only:
            with serve(command,tmp/"local") as (base,_):
                local_tasks(browser,base,tmp,args.evidence,report)
            with serve(command,tmp/"shared","--host",args.lan_host,"--lan-browse") as (base,console):
                shared_tasks(browser,base,console,args.evidence,report)
        browser.close()
    result=json.dumps(report,ensure_ascii=False,indent=2)
    if args.evidence and not args.legacy_only:(args.evidence/"settings-results.json").write_text(result,encoding="utf8")
    print(result)


if __name__=="__main__":
    main()

