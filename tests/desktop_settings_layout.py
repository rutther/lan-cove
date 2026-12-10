"""Capture real Windows settings at the supplied screenshot size with per-process Tk scale."""
import argparse
import json
import socket
import subprocess
import sys
import tempfile
from pathlib import Path
from tkinter import Tk, ttk
from unittest.mock import patch
import win32gui

from desktop_settings_acceptance import descendants, end_window, screenshot
from assetlibrary import desktop, known_libraries
from assetlibrary.desktop_language import LanguagePreference
from assetlibrary.desktop_service import DesktopService, read_identity
from assetlibrary.library import Library


def run_case(profile, target, scale, locale):
    library = Library(profile / "工厂项目" / "MediaLibrary")
    for name in ("包装站/工位库","车体装配/定位工装","码垛车间/资产库","输送线/包装线",
                 "调试报告/归档库","海外项目/现场记录","上海工厂/设备模型","饮料产线数字工厂1/览库资料库"):
        other=Library(profile/name)
        known_libraries.remember(profile,other.root,read_identity(other.root))
    known_libraries.remember(profile,library.root,read_identity(library.root))
    (profile / "disable-update-check").touch()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    (profile / "desktop.json").write_text(json.dumps({"root": str(library.root), "port": port}), encoding="utf8")
    LanguagePreference(profile).set(locale)
    tr = LanguagePreference(profile).text
    services, cases = [], []

    def factory(*args):
        service = DesktopService(*args)
        services.append(service)
        return service

    def scaled_tk():
        root = Tk()
        root.tk.call("tk", "scaling", 96 / 72 * scale / 100)
        return root

    def inspect(win):
        def widget(text):
            return next(w for w in descendants(win) if w.winfo_ismapped() and "text" in w.keys()
                        and str(w.cget("text")) == tr(text) and isinstance(w, (ttk.Button, ttk.Checkbutton,ttk.Radiobutton)))
        def press(w, key):
            w.focus_force()
            w.event_generate("<KeyPress-" + key + ">")
            w.event_generate("<KeyRelease-" + key + ">")
            win.update()
        def frame():
            x, y, right, bottom = win32gui.GetWindowRect(win32gui.GetParent(win.winfo_id()))
            return right - x, bottom - y
        def resize():
            win.update()
            w, h = frame()
            win.geometry(f"{836 - (w-win.winfo_width())}x{651 - (h-win.winfo_height())}+20+20")
            win.update()
        def capture(screen, first):
            resize()
            positions = []
            focusable = {}
            for w in descendants(win):
                if not w.winfo_ismapped() or not isinstance(w, (ttk.Button, ttk.Checkbutton, ttk.Radiobutton,ttk.Treeview, ttk.Menubutton)):
                    continue
                x = w.winfo_rootx() - win.winfo_rootx()
                y = w.winfo_rooty() - win.winfo_rooty()
                listing=next(z for z in descendants(win) if isinstance(z,desktop.dialogs.LibraryList))
                if w not in listing.buttons:
                    positions.append((str(w),x,y,w.winfo_width(),w.winfo_height()))
                if not w.instate(["disabled"]):
                    focusable[str(w)] = str(w.cget("text")) if "text" in w.keys() else w.winfo_class()
            first.focus_force()
            win.update()
            visited = []
            for _ in range(len(focusable)+5):
                w = win.focus_get()
                if str(w) in visited:
                    break
                visited.append(str(w))
                if w in listing.buttons:
                    y=w.winfo_rooty()-listing.canvas.winfo_rooty()
                    assert 0<=y and y+w.winfo_height()<=listing.canvas.winfo_height(),(str(w),y)
                w.event_generate("<Tab>")
                win.update()
            assert set(focusable) <= set(visited), (screen, set(focusable)-set(visited))
            assert all(win.nametowidget(key).winfo_ismapped() for key in visited)
            first.focus_force()
            backwards = []
            for _ in visited:
                w = win.focus_get()
                backwards.append(str(w))
                w.event_generate("<Shift-Tab>")
                win.update()
            assert backwards == [visited[0], *reversed(visited[1:])], (backwards, visited)
            assert frame() == (836, 651), frame()
            width, height = win.winfo_width(), win.winfo_height()
            overlaps = []
            for i,(key,x,y,w,h) in enumerate(positions):
                if x < 0 or y < 0 or x+w > width or y+h > height:
                    overlaps.append(key)
                for other,xx,yy,ww,hh in positions[i+1:]:
                    if min(x+w,xx+ww)>max(x,xx) and min(y+h,yy+hh)>max(y,yy):
                        overlaps.append([key,other])
            assert not overlaps, overlaps
            first.focus_force()
            if screen=="library":
                assert len(listing.buttons)==8
                listing.canvas.yview_moveto(0)
                win.update()
            screenshot(win, target / f"{locale}-{scale}-{screen}.bmp")
            cases.append(dict(locale=locale, tk_scale_percent=scale, view=screen,
                              requested_outer=[836,651], actual_outer=frame(), keyboard_order=[focusable.get(k, "URL") for k in visited]))
        try:
            win.deiconify()
            win.update()
            capture("library", widget("打开当前库"))
            press(widget("网络访问"), "space")
            press(widget("局域网共享"), "space")
            assert not services[0].shared
            capture("network", widget("撤销草稿"))
            press(widget("撤销草稿"), "space")
            assert win.focus_get() == widget("局域网共享")
            assert not any(w.winfo_ismapped() and "text" in w.keys() and w.cget("text")==tr("撤销草稿") for w in descendants(win))
            services[0].updater.state="current"
            press(widget("软件更新"),"space")
            capture("updates",widget("检查更新"))
        finally:
            services[0].close()
            end_window(win)

    with patch.object(desktop, "app_home", return_value=profile), patch.object(desktop, "Tk", scaled_tk), patch.object(
            Tk, "mainloop", inspect), patch.object(desktop, "DesktopService", factory), patch.object(
            desktop, "lan_ips", return_value=["127.0.0.2","127.0.0.3"]):
        desktop.run(background=True)
    return cases


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("--case", nargs=2, metavar=("LANG", "SCALE"))
    args = cli.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    if args.case:
        locale, scale = args.case
        with tempfile.TemporaryDirectory(prefix="lancove-layout-") as folder:
            result = run_case(Path(folder), args.output, int(scale), locale)
        path = args.output / f"{locale}-{scale}.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8")
    else:
        results = []
        for locale in ("zh-CN", "en"):
            for scale in (100, 125, 150):
                subprocess.run([sys.executable, __file__, str(args.output), "--case", locale, str(scale)], check=True)
                results.extend(json.loads((args.output / f"{locale}-{scale}.json").read_text(encoding="utf8")))
        (args.output / "checks.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf8")
        for data in results:
            print(data["locale"], data["tk_scale_percent"], data["view"], data["actual_outer"], len(data["keyboard_order"]))
