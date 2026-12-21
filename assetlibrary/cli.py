import argparse
import ipaddress
import json
import os
import socket
import sqlite3
import sys
import threading
import webbrowser
import zipfile
from pathlib import Path

from waitress import create_server

from . import __version__
from .backup import backup_file, restore
from .library import Library, Problem
from .sample import examples
from .web import create_app
from .scene_import import REQUEST_LIMIT as SCENE_IMPORT_REQUEST_LIMIT


def windows_local_appdata():
    import ctypes
    location = ctypes.create_unicode_buffer(32768)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x001c, None, 0, location) or not location.value:
        raise OSError("无法取得当前 Windows 用户的本地应用数据目录。")
    return Path(location.value)


def app_home():
    if sys.platform=="win32":
        location = os.environ.get("LOCALAPPDATA")
        return (Path(location) if location else windows_local_appdata()) / "AssetTeam"
    return Path(os.environ.get("XDG_DATA_HOME",Path.home()/".local"/"share"))/"asset-team"


def make_server(root,host,port,shared,*,lan_browse=False,updater=None,activity_tracker=None,independent=False):
    try:
        ip=ipaddress.ip_address(host)
    except ValueError:
        raise Problem("请选择本机的 IPv4 地址。") from None
    if ip.version!=4 or ip.is_unspecified or ip.is_multicast or not (ip.is_loopback or (shared and ip.is_private)):
        raise Problem("单机模式使用 127.0.0.1。团队模式请指定本机局域网地址。")
    if not 0<=port<=65535:
        raise Problem("端口须在 0 至 65535 之间。")
    if updater:
        updater.bind_library(root,host,port,shared,lan_browse,independent=independent)
    app=create_app(root,shared=shared,host=host,lan_browse=lan_browse,updater=updater)
    if activity_tracker is not None:
        app.wsgi_app = activity_tracker.middleware(app.wsgi_app)
    # Waitress parses the loop timeout as integer seconds. Its default blocks until I/O.
    options=dict(threads=6,channel_timeout=180,max_request_body_size=SCENE_IMPORT_REQUEST_LIMIT,
                 clear_untrusted_proxy_headers=True)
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
    def network_busy():
        listeners = (server, server.console) if server.console else (server,)
        return any(channel.request or channel.requests or channel.total_outbufs_len
                   for listener in listeners for channel in list(listener.active_channels.values()))
    server.network_busy = network_busy
    if updater:
        updater.network_busy = server.network_busy
        updater.verify_restart(root,int(server.effective_port))
    return server,app.extensions["library"],f"http://{host}:{server.effective_port}/"


def main(argv=None, *, resuming=False):
    argv = sys.argv[1:] if argv is None else argv
    if not argv and sys.platform != "win32":
        argv = ["serve", "--no-browser"]
    parser=argparse.ArgumentParser(prog="asset-team",description="资产组工作台")
    parser.add_argument("--version",action="version",version=__version__)
    sub=parser.add_subparsers(dest="command")
    from . import modeling
    modeling.parser(sub)
    serve=sub.add_parser("serve",help="打开制作工作区")
    serve.add_argument("--data-dir",type=Path,help="存储库位置，默认沿用桌面启动器选中的库")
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
    recover.add_argument("--server",help="存储库 HTTP 地址")
    prepare=sub.add_parser("prepare-upgrade",help=argparse.SUPPRESS)
    prepare.add_argument("previous",type=Path)
    prepare.add_argument("oldversion")
    sub.add_parser("resume-update",help="继续打开更新前的存储库")
    assistant = sub.add_parser("update-assistant",help="打开独立软件更新窗口")
    assistant.add_argument("--session",type=Path,required=True)
    rollback=sub.add_parser("recover-update",help="用更新前的程序打开恢复副本")
    rollback.add_argument("checkpoint",type=Path)
    args=parser.parse_args(argv)
    try:
        if args.command == "model":
            options = {key: getattr(args, key, None) for key in ("package", "recipe", "output")}
            result = modeling.perform(args.component_home or app_home(), args.action, **options)
            if sys.stdout:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        if args.command == "update-assistant":
            from .desktop_update_window import run_assistant
            return run_assistant(args)
        if args.command=="prepare-upgrade":
            from .update_recovery import legacy_desktop_checkpoint
            legacy_desktop_checkpoint(app_home(),Path(sys.executable).parent,args.previous,args.oldversion,__version__)
            return 0
        if args.command=="resume-update":
            path=Path(os.environ.pop("LAN_COVE_RESUME",""))
            if path.parent.resolve()!=app_home().resolve() or not path.name.startswith("update-"):
                raise ValueError("找不到本次更新记录。")
            record=json.loads(path.read_text(encoding="utf8"))
            launch=record["launch"]
            if launch["desktop"]:
                return main(["desktop","--background"])
            from .update_recovery import identity
            root=Path(launch["root"])
            actual=identity(root)
            if any(actual[k]!=record["identity"][k] for k in ("library_id","instance_id")):
                raise ValueError("找不到更新前的存储库："+str(root))
            return main(["serve","--data-dir",str(root),"--host",launch["host"],"--port",str(launch["port"]),
                         "--no-browser"]+(["--team"] if launch["shared"] else [])+
                        (["--lan-browse"] if launch["lan_browse"] else []), resuming=True)
        if args.command=="recover-update":
            from .update_recovery import open_recovered
            print(open_recovered(args.checkpoint.resolve()))
            return 0
        if args.command=="checkout":
            from .client import recover
            print(recover(args.locator,args.destination,args.server,os.environ.get("ASSET_TEAM_TOKEN")));return 0
        if args.command=="desktop" or args.command is None:
            if sys.platform != "win32":
                raise Problem("桌面托盘适用于 Windows。在 Linux 上运行 asset-team serve --no-browser。")
            from .desktop import run
            run(background=getattr(args,"background",False));return 0
        if args.command=="restore":
            from . import known_libraries
            from .desktop_service import read_identity
            restored = restore(args.archive, args.target)
            known_libraries.remember(app_home(), restored, read_identity(restored), opened=False, reinstate=True)
            print(restored)
            return 0
        if args.command=="backup":
            if not (args.data_dir/"library.sqlite3").is_file():
                raise Problem("所选目录内没有存储库。")
            backup_file(Library(args.data_dir),args.output);print(args.output);return 0
        if args.command=="demo":
            examples(Library(args.data_dir));return 0
        if args.command=="media-examples":
            from .catalog_examples import media_examples
            media_examples(Library(args.data_dir));return 0
        shared=args.team or args.lan_browse
        from .updates import Updater
        updater = Updater(app_home())
        from .desktop_service import DesktopService, check_remembered, startup_library
        from . import known_libraries
        if args.data_dir is None:
            args.data_dir,_ = startup_library(updater.home)
        else:
            entry = known_libraries.at_path(updater.home, args.data_dir)
            if entry:
                check_remembered(args.data_dir,entry)
        server,lib,url=make_server(args.data_dir,args.host,args.port,shared,lan_browse=args.lan_browse,updater=updater)
        host = DesktopService(updater.home / "desktop.json", updater)
        host.server, host.lib, host.thread = server, lib, threading.current_thread()
        server.library_config["DESKTOP_CATALOGS"] = host
        updater.network_busy = lambda: server.network_busy() or host.views_busy()
        if not updater.recovery_error:
            from .update_recovery import identity
            try:
                known_libraries.remember(updater.home,lib.root,identity(lib.root), opened=not resuming, source="serve")
            except (OSError,sqlite3.Error) as exc:
                print(f"未能记录已打开的存储库：{exc}",file=sys.stderr)
        if sys.platform.startswith("linux") and updater.base:
            command = [sys.executable, "-I", str(updater.base / "start.py"), *argv, "--data-dir",str(lib.root),
                       "--port", str(server.effective_port)]
            updater.finish = lambda: os.execv(sys.executable, command)
        elif sys.platform=="win32" and updater.base:
            stop=threading.Event()
            updater.finish=stop.set
        updater.schedule()
        address=server.admin_url
        print(url,flush=True)
        if shared:
            print("本机管理 "+address,flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        if sys.platform=="win32" and updater.base:
            from .desktop_service import retire
            server_thread=threading.Thread(target=server.run,daemon=True)
            server_thread.start()
            try:
                while server_thread.is_alive() and not stop.wait(.5):
                    pass
            finally:
                host.close_views()
                retire(server,server_thread)
        else:
            try:
                server.run()
            finally:
                host.close_views()
    except (Problem,OSError,sqlite3.Error,zipfile.BadZipFile,ValueError,json.JSONDecodeError) as e:
        message=f"无法完成操作 · {e}"
        pending=locals().get("updater")
        if pending and pending.checkpoint:
            message+=f'\n原存储库保留。可执行 recover-update "{pending.checkpoint}" 打开更新前的副本。'
        if sys.stderr is None and sys.platform=="win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,message,"览库",0x10)
        else:
            print(message,file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
