"""Run the native settings flow against disposable Windows libraries and loopback listeners."""
import argparse
import ctypes
import shutil
import hashlib
import json
import socket
import sqlite3
import tempfile
import time
from contextlib import closing
from pathlib import Path
from tkinter import Tk, ttk
from unittest.mock import patch

import win32gui
import win32ui

from assetlibrary import desktop, known_libraries
from assetlibrary.backup import backup_file
from assetlibrary.desktop_language import LanguagePreference
from assetlibrary.desktop_service import DesktopService, read_identity
from assetlibrary.library import Library


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


def end_window(win):
    for callback in win.tk.splitlist(win.tk.call("after", "info")):
        script=win.tk.call("after","info",callback)[0]
        if script in (win._tclCommands or []):
            win.after_cancel(callback)
    win.destroy()


def screenshot(win, path):
    win.update()
    handle = win32gui.GetParent(win.winfo_id())
    x1, y1, x2, y2 = win32gui.GetWindowRect(handle)
    window_dc = win32gui.GetWindowDC(handle)
    source = win32ui.CreateDCFromHandle(window_dc)
    memory = source.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(source, x2 - x1, y2 - y1)
    memory.SelectObject(bitmap)
    try:
        assert ctypes.windll.user32.PrintWindow(handle, memory.GetSafeHdc(), 2)
        bitmap.SaveBitmapFile(memory, str(path))
    finally:
        memory.DeleteDC()
        source.DeleteDC()
        win32gui.ReleaseDC(handle, window_dc)
        win32gui.DeleteObject(bitmap.GetHandle())


def accept(profile, images):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    original = Library(profile / "工厂资料库")
    other = Library(profile / "包装线")
    known_libraries.remember(profile,other.root,read_identity(other.root))
    known_libraries.remember(profile,original.root,read_identity(original.root),network={"port":port})
    backup = profile / "包装线.zip"
    backup_file(other, backup)
    # Keep independently located folders distinct even when both contain the same database.
    twin=profile/"复制目录"/"工厂资料库"
    shutil.copytree(original.root,twin)
    known_libraries.remember(profile,twin,read_identity(twin),opened=False)
    lost=Library(profile/"待定位工程"/"其他库")
    legacy_key=hashlib.sha256(b"unresolved historical path").hexdigest()
    (profile/("library-"+legacy_key+".json")).write_text(json.dumps(read_identity(lost.root)),encoding="utf8")

    (profile / "disable-update-check").touch()
    (profile / "desktop.json").write_text(json.dumps({"root": str(original.root), "port": port}), encoding="utf8")
    LanguagePreference(profile).set("zh-CN")
    services = []

    def service_factory(*args):
        service = DesktopService(*args)
        services.append(service)
        return service

    def drive(win):
        service = services[0]
        def texts():
            return {str(w.cget("text")) for w in descendants(win) if "text" in w.keys() and w.winfo_ismapped()}
        def widget(label):
            return next(w for w in descendants(win) if "text" in w.keys() and w.winfo_ismapped() and str(w.cget("text")) == label)
        def click(label):
            value = widget(label)
            assert not value.instate(["disabled"]), label
            value.invoke()
            win.update()
        def capture(name):
            if images:
                screenshot(win, images / (name + ".bmp"))
        try:
            win.update()
            assert win.winfo_ismapped()
            desktop.webbrowser.open.assert_not_called()
            assert service.running and service.lib.root == original.root
            assert any(text.endswith("工厂资料库") for text in texts()) and "网络设置草稿" not in texts()
            capture("settings-library-zh")
            click("打开当前库")
            desktop.webbrowser.open.assert_called_once_with(service.server.admin_url)
            with patch.object(win, "clipboard_clear") as clear, patch.object(win, "clipboard_append") as append:
                click("复制访问地址")
                clear.assert_called_once()
                append.assert_called_once_with(service.url)
            for label, fragment in (("管理主账号","account"),("文件存储","storage"),("访问密钥","keys")):
                click(label)
                desktop.webbrowser.open.assert_called_with(service.server.admin_url+"library-ui/access.html#"+fragment)
            with patch.object(desktop.dialogs.filedialog,"askdirectory",return_value=""):
                click("打开其他目录…")
            assert service.lib.root==original.root
            click("网络访问")
            click("局域网共享")
            adapter=next(w for w in descendants(win) if isinstance(w,ttk.Treeview) and w.winfo_ismapped())
            assert adapter.get_children()==("127.0.0.2","127.0.0.3")
            adapter.selection_set("127.0.0.3")
            win.update()
            assert "●" in adapter.item("127.0.0.3","text")
            assert not service.shared
            capture("settings-network-draft-zh")
            click("撤销草稿")
            port_entry=next(w for w in descendants(win) if isinstance(w,ttk.Entry) and not isinstance(w,ttk.Combobox) and w.winfo_ismapped())
            port_entry.delete(0,"end")
            port_entry.insert(0,"99999")
            assert widget("应用并重新连接").instate(["disabled"])
            with socket.socket() as probe:
                probe.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                probe.bind(("127.0.0.1",0))
                next_port=probe.getsockname()[1]
                port_entry.delete(0,"end");port_entry.insert(0,str(next_port))
                old_url=service.url
                with patch.object(desktop.messagebox,"showerror") as error:
                    click("应用并重新连接")
                    error.assert_called_once()
                assert service.url==old_url and service.updater.launch["port"]==port
            port_entry.delete(0,"end");port_entry.insert(0,str(next_port))
            click("应用并重新连接")
            assert int(service.server.effective_port)==next_port
            click("网络访问")
            click("局域网共享")
            with closing(sqlite3.connect(original.database)) as db:
                db.execute("INSERT INTO maintenance_jobs VALUES('test','move','running','copying','{}','{}','test','now')")
                db.commit()
                click("应用并重新连接")
                assert not service.shared and "当前有存储作业，请在作业完成后应用。" in texts()
                db.execute("DELETE FROM maintenance_jobs WHERE id='test'")
                db.commit()
            click("应用并重新连接")
            assert service.shared and service.lib.root == original.root
            listener = service.server
            guest_before=service.lan_browse
            click("需要密钥" if guest_before else "免密只读")
            click("应用访客权限")
            assert service.server is listener and service.lan_browse!=guest_before
            click("English")
            win.update()
            assert "Active settings" in texts()
            capture("settings-network-en")
            from tkinter import Toplevel
            from assetlibrary import desktop_update_window
            service.updater.state="current"
            with patch.object(desktop_update_window,"show_update_window") as assistant:
                click("Software updates")
                assert "Check for updates" in texts()
                assert "Active settings" not in texts()
                assistant.assert_not_called()
                assert not any(isinstance(w,Toplevel) for w in win.winfo_children())
                click("中文")
                assert "检查更新" in texts() and "Check for updates" not in texts()
                capture("settings-updates-zh")
                click("English")
                click("Libraries")
            def open_row(path):
                listing=next(w for w in descendants(win) if isinstance(w,desktop.dialogs.LibraryList))
                button=next(b for b in listing.buttons if any("text" in w.keys() and str(w.cget("text"))==str(path) for w in b.master.winfo_children()))
                button.invoke()
                win.update()
            with patch.object(desktop.dialogs.filedialog,"askdirectory",side_effect=AssertionError("unexpected chooser")):
                open_row(other.root)
            assert service.lib.root==other.root and not service.shared
            desktop.webbrowser.open.assert_called_with(service.server.admin_url)
            assert str(twin) in texts()
            old_url=service.url
            with patch.object(desktop.dialogs.filedialog,"askdirectory",return_value=str(other.root)),patch.object(desktop.messagebox,"showerror") as error:
                click("Locate…")
                error.assert_called_once()
                assert service.url==old_url
            with patch.object(desktop.dialogs.filedialog,"askdirectory",return_value=str(lost.root)):
                click("Locate…")
            assert service.lib.root==lost.root
            assert not any(row.get("needs_location") and row.get("instance_id")==service.identity["instance_id"] for row in known_libraries.entries(profile))
            open_row(other.root)
            def complete(stay,restoring,name):
                click("Restore a backup" if restoring else "New library")
                if restoring:
                    with patch.object(desktop.dialogs.filedialog,"askopenfilename",return_value=str(backup)):
                        click("Choose backup…")
                from tkinter import Toplevel
                modal=next(w for w in win.winfo_children() if isinstance(w,Toplevel))
                entries=[w for w in descendants(modal) if isinstance(w,ttk.Entry)]
                field=entries[1 if restoring else 0]
                field.delete(0,"end");field.insert(0,name)
                previous=service.lib.root
                click("Restore as a copy" if restoring else "Create library")
                deadline=time.monotonic()+10
                while "Stay in current library" not in texts() and time.monotonic()<deadline:
                    win.update()
                    time.sleep(.02)
                assert "Stay in current library" in texts() and service.lib.root==previous
                assert (profile/name/"library.sqlite3").is_file()
                if restoring: capture("settings-restore-en")
                click("Stay in current library" if stay else ("Open restored copy" if restoring else "Open new library"))
                assert service.lib.root==(previous if stay else profile/name)
            complete(True,False,"新库一")
            complete(False,True,"恢复一")
            complete(True,True,"恢复二")
            complete(False,False,"新库二")
            assert original.root.is_dir() and other.root.is_dir()
        finally:
            service.close()
            end_window(win)

    with patch.object(desktop, "app_home", return_value=profile), patch.object(Tk, "mainloop", drive), patch.object(
            desktop, "DesktopService", service_factory), patch.object(desktop, "lan_ips", return_value=["127.0.0.2","127.0.0.3"]), patch.object(
            desktop.webbrowser, "open", return_value=True), patch.object(desktop.messagebox, "showerror",
            side_effect=lambda *args, **kw: (_ for _ in ()).throw(AssertionError(args))):
        from assetlibrary.cli import main
        assert main([])==0


def accept_background(profile):
    from assetlibrary.cli import main
    from assetlibrary.windows_tray import Tray, MANAGE
    import win32con

    library=Library(profile/"Startup library")
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    (profile/"desktop.json").write_text(json.dumps({"root":str(library.root),"port":port}),encoding="utf8")
    (profile/"disable-update-check").touch()
    trays=[]
    services=[]
    def tray_factory(*args):
        tray=Tray(*args)
        trays.append(tray)
        return tray
    def service_factory(*args):
        service=DesktopService(*args)
        services.append(service)
        return service
    def drive(win):
        try:
            win.update()
            assert services[0].running and not win.winfo_ismapped()
            desktop.webbrowser.open.assert_not_called()
            trays[0].on_icon(None,0,0,win32con.WM_LBUTTONUP)
            deadline=time.monotonic()+2
            while not desktop.webbrowser.open.called and time.monotonic()<deadline:
                win.update();time.sleep(.01)
            desktop.webbrowser.open.assert_called_once_with(services[0].server.admin_url)
            assert not win.winfo_ismapped()
            trays[0].dispatch(MANAGE)
            deadline=time.monotonic()+2
            while not win.winfo_ismapped() and time.monotonic()<deadline:
                win.update();time.sleep(.01)
            assert win.winfo_ismapped()
        finally:
            services[0].close()
            end_window(win)
    # An isolated Windows desktop has no Explorer notification area. Supply only
    # its successful icon registration and exercise the real tray event handler.
    with patch.object(desktop,"app_home",return_value=profile), patch.object(Tk,"mainloop",drive), patch.object(
            desktop,"DesktopService",service_factory),patch("assetlibrary.windows_tray.Tray",tray_factory),patch.object(
            Tray,"install",lambda self:setattr(self,"visible",True)),patch.object(desktop.webbrowser,"open",return_value=True):
        assert main(["desktop","--background"])==0


def accept_offline_retry(profile):
    from assetlibrary import desktop_update_window as assistant
    from assetlibrary import update_recovery
    from assetlibrary.updates import Updater, snapshot
    from assetlibrary.windows_tray import CHECK, Tray
    import win32con

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    root = profile / "原资料库"
    lib = Library(root)
    (profile / "disable-update-check").touch()
    LanguagePreference(profile).set("zh-CN")
    updater = Updater(profile)
    updater.desktop = True
    receipt = updater.profile_receipt(root, "127.0.0.1", port)
    assistant_path = assistant._session_file(updater)
    assistant_path.parent.mkdir(parents=True)
    assistant_path.write_text("{}", encoding="utf8")
    task = {"id": "6" * 32, "version": updater.current}
    update_recovery.atomic_json(assistant_path.with_name("task.json"), task)
    checkpoint = profile / "updates" / "qa"
    checkpoint.mkdir(parents=True)
    snapshot(root, profile, checkpoint)
    launch = dict(root=str(root), host="127.0.0.1", port=port, shared=False, lan_browse=False, desktop=True)
    record = dict(status="pending", task_id=task["id"], identity=update_recovery.identity(lib.root),
                  root=str(root), checkpoint=str(checkpoint), launch=launch, to=updater.current)
    update_recovery.atomic_json(receipt, record)
    update_recovery.atomic_json(checkpoint / "checkpoint.json", record)
    unplugged = profile / "disk-offline"
    root.rename(unplugged)
    trays, services = [], []

    def remember(collection, factory):
        def make(*args):
            item = factory(*args)
            collection.append(item)
            return item
        return make

    def drive(win):
        def wait_for(condition):
            deadline = time.monotonic() + 7
            while not condition() and time.monotonic() < deadline:
                win.update()
                time.sleep(.04)
            assert condition()

        def retry():
            request = assistant_path.with_name("retry.json")
            update_recovery.atomic_json(request, {"id": task["id"]})
            wait_for(lambda: not request.exists())

        try:
            win.update()
            service, tray = services[0], trays[0]
            assert not service.running and not root.exists()
            assert not json.loads(assistant_path.read_text(encoding="utf8"))["url"]
            def select_update(menu, *args):
                state = ctypes.windll.user32.GetMenuState(menu, CHECK, win32con.MF_BYCOMMAND)
                assert state != -1 and not (state & (win32con.MF_DISABLED | win32con.MF_GRAYED))
                label = ctypes.create_unicode_buffer(128)
                ctypes.windll.user32.GetMenuStringW(menu, CHECK, label, 128, win32con.MF_BYCOMMAND)
                assert label.value == "软件更新"
                return CHECK
            with patch.object(assistant, "show_update_window") as show:
                with patch.object(win32gui, "GetCursorPos", return_value=(20,20)), patch.object(win32gui, "TrackPopupMenu", side_effect=select_update):
                    tray.on_icon(tray.hwnd, 0, 0, win32con.WM_CONTEXTMENU)
                wait_for(lambda: show.call_count == 1)
                service.updater.open_update_window()
                wait_for(lambda: show.call_count == 2)

            retry()
            assert not service.running and not root.exists()
            impostor = Library(root)
            retry()
            assert not service.running and json.loads(receipt.read_text(encoding="utf8"))["status"] == "pending"
            impostor.root.rename(profile / "同名其他库")
            unplugged.rename(root)
            retry()
            wait_for(lambda: service.running)
            assert json.loads(receipt.read_text(encoding="utf8"))["status"] == "verified"
            session = json.loads(assistant_path.read_text(encoding="utf8"))
            assert session["url"] == service.server.admin_url and session["instance"] == record["identity"]["instance_id"]
            # A live listener may need to repeat the content/identity verification in place.
            listener = service.server
            update_recovery.atomic_json(receipt, record)
            service.updater.checkpoint = checkpoint
            retry()
            assert json.loads(receipt.read_text(encoding="utf8"))["status"] == "verified" and service.server is listener
        finally:
            services[0].close()
            end_window(win)

    with patch.object(desktop, "app_home", return_value=profile), patch.object(Tk, "mainloop", drive), patch.object(
            desktop, "DesktopService", remember(services, DesktopService)), patch(
            "assetlibrary.windows_tray.Tray", remember(trays, Tray)):
        desktop.run(background=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lan-cove-settings-") as directory:
        accept(Path(directory).resolve(), args.screenshots)
    with tempfile.TemporaryDirectory(prefix="lancove-background-") as directory:
        accept_background(Path(directory).resolve())
    with tempfile.TemporaryDirectory(prefix="lan-cove-update-retry-") as directory:
        accept_offline_retry(Path(directory).resolve())
    print("Native settings, offline tray and original-library retry checks passed.")
