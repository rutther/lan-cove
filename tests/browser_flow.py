"""Exercise the real team workflow in three separate browser sessions."""
import argparse
import hashlib
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary import team
from assetlibrary.library import Library


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));return s.getsockname()[1]


def run(args):
    with tempfile.TemporaryDirectory(prefix="asset-team-ui-") as tmp:
        work=Path(tmp)
        port=free_port()
        url=f"http://127.0.0.1:{port}/"
        command=[str(args.exe)] if args.exe else [str(args.server_python),"-m","assetlibrary.cli"]
        proc=subprocess.Popen(command+["serve","--team","--no-browser","--port",str(port),"--data-dir",str(work/"library")],
                              cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(200):
                try:
                    with urlopen(url+"api/info",timeout=.25):break
                except OSError:
                    if proc.poll() is not None:raise RuntimeError("Server stopped")
                    time.sleep(.1)
            else:raise RuntimeError("Server did not start")
            lib=Library(work/"library")
            with lib.connect(write=True) as db:administrator=team.issue(db,"lead")
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=str(args.chrome) if args.chrome else None)
                contexts=[browser.new_context(viewport={"width":1280,"height":850}) for _ in range(3)]
                admin,maker,reviewer=[c.new_page() for c in contexts]
                errors=[]
                for page in [admin,maker,reviewer]:page.on("pageerror",lambda e:errors.append(str(e)))
                def button(page,name):return page.get_by_role("button",name=name,exact=True)
                def click(page,name):button(page,name).click()
                def dialog(page):return page.get_by_role("dialog")
                def fill(page,name,value):dialog(page).locator('[name="'+name+'"]').fill(value)
                def pick(page,name,label):dialog(page).locator('[name="'+name+'"]').select_option(label=label)
                def save(page,name):
                    dialog(page).get_by_role("button",name=name,exact=True).click()
                    expect(dialog(page)).not_to_be_visible()
                def card(page,name):return page.locator("article.record").filter(has=page.get_by_role("heading",name=name,exact=True))
                admin.goto(url+"#/invite/"+administrator)
                expect(admin.get_by_role("heading",name="全部资产")).to_be_visible()
                admin.goto(url+"team/#/desk")
                expect(admin.get_by_role("heading",name="安排第一项制作任务")).to_be_visible()
                admin.get_by_role("link",name="成员",exact=True).click()
                for name,page in [("制作甲",maker),("审定乙",reviewer)]:
                    click(admin,"＋ 添加成员");fill(admin,"name",name);save(admin,"保存")
                    card(admin,name).get_by_role("button",name="生成邀请链接").click()
                    link=dialog(admin).locator("#invite-link").input_value()
                    page.goto(link);expect(page.get_by_role("heading",name="全部资产")).to_be_visible()
                    expect(page.locator(".local-indicator")).to_contain_text(name)
                    dialog(admin).get_by_role("button",name="关闭",exact=True).click()
                admin.get_by_role("link",name="任务",exact=True).click()
                click(admin,"新建制作任务");fill(admin,"title","轴承组件");fill(admin,"project_name","测试片")
                fill(admin,"place","第 3 集 / 镜头 4");fill(admin,"brief","显示轴承定位面。")
                save(admin,"建立任务");click(admin,"分派任务")
                pick(admin,"owner","制作甲");pick(admin,"reviewer","审定乙");save(admin,"保存分工")
                expect(admin.locator(".titlebar")).to_contain_text("制作中")
                job_url=admin.url;maker.goto(job_url)
                click(maker,"提交制作文件")
                data=lambda v:{"name":"bearing.glb","mimeType":"application/octet-stream","buffer":v}
                dialog(maker).locator("input[name=file]").set_input_files(data(b"first cut"))
                save(maker,"提交审定");expect(maker.locator(".titlebar")).to_contain_text("待审")
                expect(button(maker,"审定提交")).to_have_count(0)
                reviewer.goto(job_url);click(reviewer,"审定提交");pick(reviewer,"decision","退回修改")
                fill(reviewer,"note","定位面被遮挡，请调整。");save(reviewer,"保存审定")
                maker.reload();expect(maker.locator(".returnnote")).to_contain_text("定位面被遮挡")
                click(maker,"提交制作文件")
                dialog(maker).locator("input[name=file]").set_input_files(data(b"revised cut"))
                save(maker,"提交审定");reviewer.reload();click(reviewer,"审定提交");save(reviewer,"保存审定")
                maker.reload();click(maker,"登记交付");save(maker,"确认交付")
                expect(maker.locator(".titlebar")).to_contain_text("已交付")
                maker.get_by_role("link",name="查看使用位置",exact=True).click()
                click(maker,"管理");click(maker,"核对交付文件")
                dialog(maker).locator("input[name=file]").set_input_files(data(b"revised cut"));save(maker,"开始核对")
                expect(maker.locator("#use-results")).to_contain_text("文件相符")
                admin.bring_to_front()
                expect(admin.locator(".titlebar")).to_contain_text("已交付",timeout=12000)
                admin.locator(".submitted").click()
                with admin.expect_download() as got:admin.get_by_role("link",name="下载文件",exact=True).click()
                assert Path(got.value.path()).read_bytes()==b"revised cut"
                admin.get_by_role("link",name="v01",exact=True).click()
                expect(admin.locator(".columns")).to_contain_text("已退修")
                with admin.expect_download() as got:admin.get_by_role("link",name="下载文件",exact=True).click()
                assert Path(got.value.path()).read_bytes()==b"first cut"
                click(admin,"备份工作区")
                with admin.expect_download() as got:admin.get_by_role("link",name="下载完整备份").click()
                backup=work/"user-backup.zip";got.value.save_as(backup)
                from assetlibrary.backup import restore
                restored=Library(restore(backup,work/"restored"))
                with restored.connect() as db:
                    assert db.execute("SELECT status FROM jobs").fetchone()[0]=="delivered"
                    assert restored.list_uses(db)[0]["verification"]=="match"
                admin.goto(url+"team/#/desk")
                admin.set_viewport_size({"width":390,"height":844});admin.reload()
                expect(admin.get_by_role("heading",name="制作任务",exact=True)).to_be_visible()
                assert admin.evaluate("document.documentElement.scrollWidth <= innerWidth")
                assert not errors,errors
                browser.close()
                print("PASS: three members, one-time invitations, assignment, return, revised upload, approval, delivery, file check, both downloads, backup restore, mobile viewport.")
        finally:
            if os.name=="nt" and args.exe and proc.poll() is None:
                subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],capture_output=True)
            elif proc.poll() is None:
                proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--exe",type=Path)
    p.add_argument("--server-python",type=Path,default=Path(sys.executable))
    p.add_argument("--chrome",type=Path)
    run(p.parse_args())
