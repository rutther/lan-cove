"""Exercise the two actual listeners and two independent browser sessions."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from playwright.sync_api import expect, sync_playwright


def check(server_python,chrome):
    with tempfile.TemporaryDirectory() as tmp:
        process=subprocess.Popen([server_python,"-X","utf8","-m","assetlibrary.cli","serve","--no-browser",
            "--team","--port","0","--data-dir",tmp],stdout=subprocess.PIPE,encoding="utf8")
        try:
            public=process.stdout.readline().strip()
            console=process.stdout.readline().split()[-1]
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=chrome,headless=True)
                owner=browser.new_context().new_page()
                visitor=browser.new_context().new_page()
                owner.goto(console+"library/")
                owner.get_by_role("link",name="资料库设置").click()
                dialog=owner.locator("#create")
                expect(dialog).to_be_visible()
                dialog.locator("#scope-open").click()
                dialog.locator("#whole").check()
                dialog.locator("#scope-done").click()
                dialog.locator("#rights summary").click()
                expect(dialog.locator("[data-lc-language]")).to_have_count(0)
                dialog.get_by_label("密钥名称",exact=True).fill("采购试用")
                dialog.get_by_label("上传文件和新版本").check()
                dialog.get_by_label("新建资产",exact=True).check()
                dialog.get_by_label("新建资产组",exact=True).check()
                dialog.get_by_role("button",name="生成密钥",exact=True).click()
                expect(owner.get_by_label("新密钥",exact=True)).to_be_visible()
                code=owner.get_by_label("新密钥",exact=True).input_value()
                owner.get_by_role("button",name="完成",exact=True).click()
                visitor.goto(public)
                visitor.get_by_role("link",name="输入访问密钥").click()
                visitor.get_by_label("输入访问密钥",exact=True).fill(code.lower())
                visitor.get_by_role("button",name="进入资料库").click()
                expect(visitor.get_by_role("heading",name="全部资产")).to_be_visible()
                visitor.reload()
                expect(visitor.get_by_role("button",name="新建资产组")).to_be_visible()
                visitor.get_by_role("button",name="新建资产组").click()
                visitor.get_by_label("组名称").fill("供应商")
                visitor.get_by_role("button",name="创建资产组").click()
                expect(visitor.get_by_role("heading",name="供应商")).to_be_visible()
                visitor.get_by_role("button",name="＋ 新建资产").click()
                visitor.locator('input[name=files]').set_input_files({"name":"part.txt","mimeType":"text/plain","buffer":b"sample part"})
                visitor.get_by_role("button",name="创建资产").click()
                expect(visitor.get_by_text("此密钥可查看资产信息。完整预览需要读取原文件。",exact=True)).to_be_visible()
                expect(visitor.get_by_text("sample part",exact=True)).to_have_count(0)
                expect(visitor.get_by_role("button",name="删除",exact=True)).to_have_count(0)
                owner.reload()
                owner.locator(".dots").click()
                owner.get_by_role("button",name="查看详情",exact=True).click()
                expect(owner.locator("#detail progress")).to_be_visible()
                owner.get_by_role("button",name="查看密钥",exact=True).click()
                expect(owner.locator("#secret")).to_have_value(code)
                owner.get_by_role("button",name="完成",exact=True).click()
                owner.locator("#detail [data-close]").click()
                owner.context.grant_permissions(["clipboard-read","clipboard-write"],origin=console.rstrip("/"))
                owner.locator(".dots").click()
                owner.locator("#key-menu [data-command=copy]").click()
                expect(owner.locator("#message")).to_contain_text("已复制")
                assert owner.evaluate("navigator.clipboard.readText()")==code
                owner.locator(".dots").click()
                owner.get_by_role("button",name="修改名称").click()
                owner.locator("#edit-form input").fill("供应商试用")
                owner.get_by_role("button",name="保存",exact=True).click()
                expect(owner.locator("#list")).to_contain_text("供应商试用")
                owner.locator(".dots").click()
                owner.get_by_role("button",name="停用密钥",exact=True).click()
                owner.locator("#edit-ok").click()
                expect(owner.locator("#list")).to_contain_text("已停用")
                visitor.reload()
                expect(visitor.get_by_role("link",name="输入访问密钥")).to_be_visible()
                browser.close()
        finally:
            process.terminate()
            process.wait(timeout=15)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--server-python",required=True)
    parser.add_argument("--chrome",default=os.environ.get("CHROME_BIN"))
    args=parser.parse_args()
    check(args.server_python,args.chrome)

