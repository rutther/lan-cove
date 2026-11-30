import argparse
import ipaddress
import json
import os
import socket
import sqlite3
import sys
import webbrowser
import zipfile
from pathlib import Path

from waitress import create_server

from . import __version__
from .backup import backup_file, restore
from .library import Library, Problem
from .sample import examples
from .web import REQUEST_LIMIT, create_app


def app_home():
    if sys.platform=="win32":
        return Path(os.environ.get("LOCALAPPDATA",Path.home()))/"AssetTeam"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local"/"share"))/"asset-team"


def make_server(root,host,port,shared,*,lan_browse=False,updater=None):
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        raise Problem("请选择本机的 IPv4 地址。") from None
    if ip.version!=4 or ip.is_unspecified or ip.is_multicast or not (ip.is_loopback or (shared and ip.is_private)):
        raise Problem("单机模式使用 127.0.0.1。团队模式请指定本机局域网地址。")
    if not 0<=port<=65535:
        raise Problem("端口须在 0 至 65535 之间。")
    app=create_app(root,shared=shared,host=host,lan_browse=lan_browse,updater=updater)
    options=dict(threads=6,channel_timeout=180,max_request_body_size=REQUEST_LIMIT+1048576,
                 asyncore_loop_timeout=.3,clear_untrusted_proxy_headers=True)
    if sys.platform=="win32":
        # A reused Windows port can deliver a browser request to a different library.
        listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        try:
            listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            listener.bind((host,port))
            server=create_server(app,sockets=[listener],**options)
        except BaseException:
            listener.close()
            raise
    else:
        server=create_server(app,host=host,port=port,**options)
    server.admin_url=f"http://127.0.0.1:{server.effective_port}/"
    server.console=None
    if shared:
        # Both listeners use the same request dispatcher and event loop.
        listener=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
        try:
            if sys.platform=="win32":
                listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            try:
                listener.bind(("127.0.0.1",0 if ip.is_loopback else int(server.effective_port)))
            except OSError:
                listener.bind(("127.0.0.1",0))
            server.console=create_server(app,sockets=[listener],map=server._map,_dispatcher=server.task_dispatcher,**options)
            app.config["OWNER_PORT"]=str(server.console.effective_port)
            server.admin_url=f"http://127.0.0.1:{server.console.effective_port}/"
        except BaseException:
            listener.close()
            server.close()
            server.task_dispatcher.shutdown()
            raise
    server.library_config = app.config
    if updater:
        def network_busy():
            listeners = (server, server.console) if server.console else (server,)
            return any(channel.request or channel.requests or channel.total_outbufs_len
                       for listener in listeners for channel in list(listener.active_channels.values()))
        updater.network_busy = network_busy
    return server,app.extensions["library"],f"http://{host}:{server.effective_port}/"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv and sys.platform != "win32":
        argv = ["serve", "--no-browser"]
    parser=argparse.ArgumentParser(prog="asset-team",description="资产组工作台")
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="command")
    serve=sub.add_parser("serve",help="打开制作工作区")
    serve.add_argument("--data-dir",type=Path,default=app_home()/"Library")
    serve.add_argument("--host",default="127.0.0.1")
    serve.add_argument("--port",type=int,default=8786)
    serve.add_argument("--team",action="store_true",help="启用组员登录与邀请")
    serve.add_argument("--lan-browse",action="store_true",help="允许局域网设备免邀请浏览素材，启用团队模式")
    serve.add_argument("--no-browser",action="store_true")
    seed=sub.add_parser("demo",help="向空库加入原创示例")
    seed.add_argument("--data-dir",type=Path,required=True)
    gallery=sub.add_parser("media-examples",help="向空库加入多媒体素材示例")
    gallery.add_argument("--data-dir",type=Path,required=True)
    back=sub.add_parser("backup",help="导出完整备份");back.add_argument("--data-dir",type=Path,required=True);back.add_argument("output",type=Path)
    rest=sub.add_parser("restore",help="恢复到尚不存在的目录");rest.add_argument("archive",type=Path);rest.add_argument("target",type=Path)
    desktop=sub.add_parser("desktop",help="打开桌面启动器")
    desktop.add_argument("--background",action="store_true",help="在通知区域启动，不打开浏览器")
    recover=sub.add_parser("checkout",help="根据工程定位文件，从服务取回经过核验的固定版本")
    recover.add_argument("locator",type=Path)
    recover.add_argument("destination",type=Path)
    recover.add_argument("--server",help="资料库 HTTP 地址")
    args=parser.parse_args(argv)
    try:
        if args.command=="checkout":
            from .client import recover
            print(recover(args.locator,args.destination,args.server,os.environ.get("ASSET_TEAM_TOKEN")));return 0
        if args.command=="desktop" or args.command is None:
            if sys.platform != "win32":
                raise Problem("桌面托盘适用于 Windows。在 Linux 上运行 asset-team serve --no-browser。")
            from .desktop import run
            run(background=getattr(args,"background",False));return 0
        if args.command=="restore":
            print(restore(args.archive,args.target));return 0
        if args.command=="backup":
            if not (args.data_dir/"library.sqlite3").is_file():
                raise Problem("所选目录内没有资料库。")
            backup_file(Library(args.data_dir),args.output);print(args.output);return 0
        if args.command=="demo":
            examples(Library(args.data_dir));return 0
        if args.command=="media-examples":
            from .catalog_examples import media_examples
            media_examples(Library(args.data_dir));return 0
        shared=args.team or args.lan_browse
        from .updates import Updater
        updater = Updater(app_home())
        server,lib,url=make_server(args.data_dir,args.host,args.port,shared,lan_browse=args.lan_browse,updater=updater)
        if sys.platform.startswith("linux") and updater.base:
            command = [sys.executable, "-I", str(updater.base / "start.py"), *argv,
                       "--port", str(server.effective_port)]
            updater.finish = lambda: os.execv(sys.executable, command)
        updater.schedule()
        address=server.admin_url
        print(url,flush=True)
        if shared:
            print("本机管理 "+address,flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        server.run()
    except (Problem,OSError,sqlite3.Error,zipfile.BadZipFile,ValueError,json.JSONDecodeError) as e:
        print(f"无法完成操作 · {e}",file=sys.stderr);return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
