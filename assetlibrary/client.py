"""Recover a frozen work through HTTP from its portable project locator."""
import json
import os
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .library import Problem, digest_stream
from .snapshots import relative_name


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Problem("服务返回重定向，请核对选定的资料库地址。")


def recover(locator, destination, server, token=None):
    source = locator / ".asset-team.json" if locator.is_dir() else locator
    try:
        identity = json.loads(source.read_text("utf8"))
    except (UnicodeError, ValueError, OSError) as exc:
        raise Problem("无法读取工程定位文件，请确认所选工程目录与文件内容。") from exc
    if not isinstance(identity, dict) or any(not isinstance(identity.get(key), str) or not identity[key].strip()
                                              for key in ("library_id", "work_id", "snapshot_id")):
        raise Problem("定位文件缺少资料库、作品或版本标识。")
    endpoint = server or identity.get("server")
    if not isinstance(endpoint, str) or not endpoint:
        raise Problem("这份旧定位文件未登记服务地址，请用 --server 指定正在运行的库。")
    parts = urlsplit(endpoint)
    if parts.scheme not in ("http","https") or not parts.hostname or parts.username or parts.password or parts.path not in ("","/") or parts.query or parts.fragment:
        raise Problem("请选择有效的资料库 HTTP 服务地址。")
    if not server and parts.hostname not in ("127.0.0.1","localhost","::1"):
        raise Problem("请用 --server 确认这份定位文件指向的远程服务地址。")
    headers = {"X-Library-Request":"1","X-Library-ID":identity["library_id"]}
    if token:
        if not server:
            raise Problem("使用代理凭据时，请通过 --server 明确指定接收凭据的库。")
        headers["Authorization"]="Bearer "+token
    client=build_opener(DirectOnly())
    def read(route):
        try:
            return client.open(Request(endpoint.rstrip("/")+route,headers=headers),timeout=60)
        except HTTPError as exc:
            raise Problem(f"资料库请求失败（HTTP {exc.code}），请核对库身份、项目授权和源件状态。") from exc
        except URLError as exc:
            raise Problem("无法连接定位文件指定的资料库。") from exc
    with read("/api/v2/info") as response:
        if json.load(response)["library_id"]!=identity["library_id"]:
            raise Problem("当前服务与定位文件的资料库身份不同。")
    with read("/api/v2/snapshots/"+quote(identity["snapshot_id"],safe="")+"/manifest") as response:
        manifest=json.load(response)
    if any(manifest[k]!=identity[k] for k in ("work_id","snapshot_id","library_id")):
        raise Problem("工作版本与定位文件不符。")
    target=destination.absolute()
    if target.exists() or not target.parent.is_dir():
        raise Problem("请选择已存在父目录中的新工作目录。")
    with tempfile.TemporaryDirectory(dir=target.parent,prefix=".asset-team-") as temp:
        staged=Path(temp)/"project"
        staged.mkdir()
        for f in manifest["files"]:
            out=staged/relative_name(f["mount"])
            out.parent.mkdir(parents=True,exist_ok=True)
            route="/api/v2/content/"+quote(f["version_id"],safe="")+"/"+quote(f["part_key"],safe="/")
            with read(route) as response,out.open("xb") as handle:
                actual=digest_stream(response,handle)
            if actual!=(f["sha256"],f["bytes"]):
                raise Problem("文件摘要与固定清单不符："+f["mount"])
        identity["server"]=endpoint
        (staged/".asset-team.json").write_text(json.dumps(identity,ensure_ascii=False),"utf8")
        if target.exists():
            raise Problem("工作目录已被占用。")
        os.rename(staged,target)
    return target/manifest["entry"]
