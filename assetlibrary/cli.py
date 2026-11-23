import argparse
import ipaddress
import json
import os
import sqlite3
import sys
import webbrowser
import zipfile
from pathlib import Path

from waitress import create_server

from . import __version__, team
from .backup import backup_file, restore
from .library import Library, Problem
from .sample import examples
from .web import REQUEST_LIMIT, create_app


def app_home():
    if sys.platform=="win32":
        return Path(os.environ.get("LOCALAPPDATA",Path.home()))/"AssetTeam"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local"/"share"))/"asset-team"


def make_server(root,host,port,shared):
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        raise Problem("请选择本机的 IPv4 地址。") from None
    if ip.version!=4 or ip.is_unspecified or ip.is_multicast or not (ip.is_loopback or (shared and ip.is_private)):
        raise Problem("单机模式使用 127.0.0.1。团队模式请指定本机局域网地址。")
    if not 0<=port<=65535:
        raise Problem("端口须在 0 至 65535 之间。")
    app=create_app(root,shared=shared,host=host)
    server=create_server(app,host=host,port=port,threads=6,channel_timeout=180,
                         max_request_body_size=REQUEST_LIMIT+1048576,asyncore_loop_timeout=.3,
                         clear_untrusted_proxy_headers=True)
    return server,app.extensions["library"],f"http://{host}:{server.effective_port}/"


def lead_url(lib,url,shared):
    if not shared:
        return url
    with lib.connect(write=True) as db:
        return url+"#/invite/"+team.issue(db,"lead")


def main(argv=None):
    parser=argparse.ArgumentParser(prog="asset-team",description="资产组工作台")
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="command")
    serve=sub.add_parser("serve",help="打开制作工作区")
    serve.add_argument("--data-dir",type=Path,default=app_home()/"Library")
    serve.add_argument("--host",default="127.0.0.1")
    serve.add_argument("--port",type=int,default=8786)
    serve.add_argument("--team",action="store_true",help="启用组员登录与邀请")
    serve.add_argument("--no-browser",action="store_true")
    seed=sub.add_parser("demo",help="向空库加入原创示例")
    seed.add_argument("--data-dir",type=Path,required=True)
    back=sub.add_parser("backup",help="导出完整备份");back.add_argument("--data-dir",type=Path,required=True);back.add_argument("output",type=Path)
    rest=sub.add_parser("restore",help="恢复到尚不存在的目录");rest.add_argument("archive",type=Path);rest.add_argument("target",type=Path)
    sub.add_parser("desktop",help="打开桌面启动器")
    args=parser.parse_args(argv)
    try:
        if args.command=="desktop" or args.command is None:
            from .desktop import run
            run();return 0
        if args.command=="restore":
            print(restore(args.archive,args.target));return 0
        if args.command=="backup":
            if not (args.data_dir/"library.sqlite3").is_file():
                raise Problem("所选目录内没有资料库。")
            backup_file(Library(args.data_dir),args.output);print(args.output);return 0
        if args.command=="demo":
            examples(Library(args.data_dir));return 0
        server,lib,url=make_server(args.data_dir,args.host,args.port,args.team)
        address=lead_url(lib,url,args.team)
        print(address,flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        server.run()
    except (Problem,OSError,sqlite3.Error,zipfile.BadZipFile,ValueError,json.JSONDecodeError) as e:
        print(f"无法完成操作 · {e}",file=sys.stderr);return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
