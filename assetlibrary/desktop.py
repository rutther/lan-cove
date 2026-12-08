"""Windows notification-area settings and local desktop launcher."""
import ipaddress
import json
import os
import queue
import shutil
import socket
import sqlite3
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path, PureWindowsPath
from tkinter import BooleanVar, Entry, Menu, PhotoImage, StringVar, Tk, filedialog, messagebox, simpledialog, ttk

from . import __version__, DEVELOPMENT_CHECKOUT, known_libraries
from .backup import restore
from .cli import app_home
from .desktop_language import LanguagePreference
from .desktop_service import DesktopService, check_remembered, read_identity, startup_library


def settings_style(win):
    page, white, ink, muted = "#F7F8FA", "#FFFFFF", "#192435", "#536275"
    border = "#B7C1CC"
    blue, blue_hover, tint = "#1859BB", "#174B9A", "#DEEBFC"
    win.configure(background=page)
    style = ttk.Style(win)
    style.theme_use("clam")
    font = ("Microsoft YaHei UI", 10)
    style.configure(".", font=font, foreground=ink, background=white)
    style.configure("Shell.TFrame", background=page)
    style.configure("Rule.TFrame", background=border)
    style.configure("Address.TFrame", background=tint)
    style.configure("Brand.TLabel", background=page, font=(font[0], 11, "bold"))
    style.configure("Section.TLabel", background=page, font=(font[0], 13, "bold"))
    style.configure("Muted.TLabel", foreground=muted)
    style.configure("Footer.TLabel", foreground=muted, background=page)
    style.configure("Name.TLabel", background=page, font=(font[0], 11, "bold"))
    style.configure("AddressLabel.TLabel", background=tint, foreground=muted)
    style.configure("Status.TLabel", background=page, foreground=muted)
    style.configure("Running.TLabel", background=page, foreground=blue)
    style.configure("TButton", padding=(11, 6), bordercolor=border, lightcolor=white, darkcolor=white,
                    background=white, focusthickness=2, focuscolor=blue)
    style.map("TButton", background=[("disabled", page), ("pressed", tint), ("active", tint)],
              foreground=[("disabled", muted)])
    style.configure("Primary.TButton", background=blue, foreground=white, bordercolor=blue,
                    lightcolor=blue, darkcolor=blue, focuscolor=tint)
    style.map("Primary.TButton", background=[("disabled", page), ("pressed", blue_hover), ("active", blue_hover)],
              foreground=[("disabled", muted), ("!disabled", white)],
              bordercolor=[("disabled", border)])
    style.configure("TCheckbutton", padding=(0, 5), focuscolor=blue, background=page)
    style.map("TCheckbutton", background=[("active", tint)], foreground=[("disabled", muted)])
    if "vista" in style.theme_names():
        if "Settings.check" not in style.element_names():
            style.element_create("Settings.check", "from", "vista", "Checkbutton.indicator")
        style.layout("TCheckbutton", [
            ("Checkbutton.padding", {"sticky": "nswe", "children": [
                ("Settings.check", {"side": "left", "sticky": "w"}),
                ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                    ("Checkbutton.label", {"sticky": "nswe"}),
                ]}),
            ]}),
        ])
    style.configure("TCombobox", padding=(5, 4), bordercolor=border, arrowcolor=muted)
    style.map("TCombobox", fieldbackground=[("disabled", page), ("readonly", white)])
    win.option_add("*TCombobox*Listbox.background", white)
    win.option_add("*TCombobox*Listbox.foreground", ink)
    return tint, ink, blue


def lan_ips():
    found = []
    try:
        entries = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    except OSError:
        return found
    for row in entries:
        addr = row[4][0]
        ip = ipaddress.ip_address(addr)
        if ip.is_private and not (ip.is_loopback or ip.is_link_local or ip.is_unspecified) and addr not in found:
            found.append(addr)
    # Ask the OS which local adapter it would route from. UDP connect sends no data.
    if len(found) > 1:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                sock.connect(("192.0.2.1", 9))
                preferred = sock.getsockname()[0]
            found.sort(key=lambda addr: addr != preferred)
        except OSError:
            pass
    return found


def run(background=False):
    win = Tk()
    win.withdraw()
    home = app_home()
    preference = LanguagePreference(home)
    tr = preference.text
    win.title(tr("览库 · 设置"))
    tint, ink, blue = settings_style(win)
    artwork = Path(__file__).with_name("static")
    if os.name == "nt":
        win.iconbitmap(default=str(artwork / "tray.ico"))
    else:
        icon = PhotoImage(file=str(artwork / "icon.png"))
        win.iconphoto(True, icon)

    from .updates import Updater
    updater = Updater(home)
    updater.desktop = True
    updater.language_preferences = preference
    service = DesktopService(home / "desktop.json", updater)
    initial = home / "Library"
    saved = {}
    startup_error = ""
    try:
        initial,saved = startup_library(home)
    except (OSError,ValueError,sqlite3.Error) as exc:
        startup_error = str(exc)

    pending=updater.profile_receipt(initial,"",0)
    if pending.is_file():
        try:
            record=json.loads(pending.read_text(encoding="utf8"))
            if record.get("status")=="pending" and record.get("to")==updater.current:
                initial=Path(record["root"])
                launch=record["launch"]
                saved=dict(record["identity"],root=str(initial),bind=launch["host"],port=launch["port"],
                           shared=launch["shared"],lan_browse=launch["lan_browse"])
                updater.bind_library(initial,launch["host"],launch["port"],launch["shared"],launch["lan_browse"])
                startup_error=""
        except (OSError,ValueError,KeyError,sqlite3.Error) as e:
            startup_error=str(e)
    draft_root = initial
    draft_kind = "current"
    draft_identity = {}
    tray = None
    busy = False
    updater.desktop_busy = lambda: busy
    exiting = False
    commands = queue.SimpleQueue()
    restore_result = queue.SimpleQueue()
    last_open = 0.0
    mode = BooleanVar(value=False)
    browse_lan = BooleanVar(value=True)
    ips = lan_ips()
    adapter = StringVar(value=saved.get("bind") if saved.get("bind") in ips else next(iter(ips), ""))
    status = StringVar(value=tr("正在启动"))
    current_name = StringVar(value=tr("尚未打开资料库"))
    current_path = StringVar(value="—")
    address = StringVar(value="—")
    address_label = StringVar(value=tr("访问地址"))
    disk = StringVar()
    selection = StringVar()
    feedback = StringVar()
    window = ttk.Frame(win, style="Shell.TFrame", padding=(24, 15))
    window.pack(fill="both", expand=True)
    window.columnconfigure(0, weight=1)
    brand = ttk.Frame(window, style="Shell.TFrame")
    brand.grid(row=0, column=0, sticky="ew", pady=(0, 12))
    mark = PhotoImage(master=win, file=str(artwork / "desktop-wordmark.png"))
    ttk.Label(brand, image=mark, style="Brand.TLabel").pack(side="left")
    selected_language = StringVar(value=preference.language)
    language_menu = ttk.Menubutton(brand, text="Language / 语言")
    choices = Menu(language_menu, tearoff=False)
    for label, value in (("简体中文", "zh-CN"), ("English", "en")):
        choices.add_radiobutton(label=label, value=value, variable=selected_language, command=lambda: choose_language())
    language_menu.configure(menu=choices)
    language_menu.pack(side="right")
    version_label = ttk.Label(brand, style="Footer.TLabel")
    version_label.pack(side="right", padx=8)
    def open_updates():
        if service.running:
            route="updates.html" if updater.recovery_error else "access.html#updates"
            webbrowser.open(service.server.admin_url + "library-ui/"+route)
    ttk.Button(brand, text="检查更新", command=open_updates).pack(side="right", padx=10)

    def section(row, title, description):
        ttk.Frame(window, height=1, style="Rule.TFrame").grid(row=row, column=0, sticky="ew")
        line = ttk.Frame(window, style="Shell.TFrame", padding=(0, 13))
        line.grid(row=row + 1, column=0, sticky="ew")
        line.columnconfigure(0, minsize=164)
        line.columnconfigure(1, weight=1)
        side = ttk.Frame(line, style="Shell.TFrame", width=151)
        side.grid(row=0, column=0, sticky="nsw", padx=(0, 13))
        ttk.Label(side, text=title, style="Section.TLabel").grid(sticky="w")
        ttk.Label(side, text=description, style="Footer.TLabel", wraplength=143).grid(sticky="w", pady=(4, 0))
        body = ttk.Frame(line, style="Shell.TFrame")
        body.grid(row=0, column=1, sticky="ew")
        return body

    access = section(1, "网页访问", "打开网页或分享地址。")
    access.columnconfigure(0, weight=1)
    badge = ttk.Label(access, textvariable=status, style="Status.TLabel")
    badge.grid(row=0, column=0, sticky="w", pady=(0, 7))
    address_panel = ttk.Frame(access, style="Address.TFrame", padding=(11, 7))
    address_panel.grid(row=1, column=0, sticky="ew")
    ttk.Label(address_panel, textvariable=address_label, style="AddressLabel.TLabel").pack(anchor="w")
    url_entry = Entry(address_panel, textvariable=address, width=31, state="readonly", font=("Consolas", 11),
          readonlybackground=tint, foreground=ink, borderwidth=0,
          highlightthickness=1, highlightbackground=tint, highlightcolor=blue,
          relief="flat")
    url_entry.pack(fill="x", pady=(2, 0))
    access_actions = ttk.Frame(access, style="Shell.TFrame")
    access_actions.grid(row=2, column=0, sticky="w", pady=(7, 0))
    open_button = ttk.Button(access_actions, text="打开网页", style="Primary.TButton", command=lambda: browse())
    open_button.pack(side="left", padx=(0, 7))
    copy_button = ttk.Button(access_actions, text="复制访问地址", command=lambda: copy_address())
    copy_button.pack(side="left")
    def open_access():
        if service.running:
            webbrowser.open(service.server.admin_url+"library-ui/access.html")
    ttk.Button(access_actions,text="密钥与主账号",command=open_access).pack(side="left",padx=(7,0))

    lib_box = section(3, "当前资料库", "选择要使用的资料库，或打开整库 ZIP。")
    lib_box.columnconfigure(0, weight=1)
    ttk.Label(lib_box, textvariable=disk, style="Footer.TLabel").grid(row=0, column=1, sticky="e")
    ttk.Label(lib_box, textvariable=current_name, style="Name.TLabel",
              wraplength=290).grid(row=0, column=0, sticky="w", pady=(0, 4))
    ttk.Label(lib_box, textvariable=current_path, style="Footer.TLabel", wraplength=490).grid(row=2, column=0, columnspan=2, sticky="w")
    pending_library = ttk.Label(lib_box, textvariable=selection, style="Footer.TLabel", wraplength=490)
    pending_library.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
    pending_library.grid_remove()
    actions = ttk.Frame(lib_box, style="Shell.TFrame")
    actions.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 0))
    known = []
    recent = ttk.Combobox(lib_box, state="readonly", postcommand=lambda: load_known())
    recent.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(8,0))
    recent.set(tr("切换到曾打开的资料库…"))
    recent.bind("<<ComboboxSelected>>", lambda _: select_known())
    buttons = []
    for name, action in (("选择已有库…", lambda: choose()), ("新建空库…", lambda: new()),
                         ("从 ZIP 打开资料库…", lambda: recover())):
        btn = ttk.Button(actions, text=name, command=action)
        btn.pack(side="left", padx=(0, 6)); buttons.append(btn)
    storage_button = ttk.Button(actions, text="资产存储位置", command=lambda: open_storage())
    storage_button.pack(side="left")

    network = section(5, "网络访问", "设置局域网访问权限。")
    network.columnconfigure(0, weight=1)
    shared_box = ttk.Checkbutton(network, text="允许可信局域网设备访问", variable=mode, command=lambda: changed())
    shared_box.grid(row=1, column=0, sticky="w", pady=(4, 0))
    adapter_box = ttk.Frame(network, style="Shell.TFrame")
    adapter_box.grid(row=1, column=1, rowspan=2, sticky="e", padx=(10, 0))
    ttk.Label(adapter_box, text="监听地址", style="Footer.TLabel").pack(anchor="w")
    combo = ttk.Combobox(adapter_box, textvariable=adapter, values=ips, width=16, state="readonly")
    combo.pack(anchor="e")
    combo.bind("<<ComboboxSelected>>", lambda _: changed())
    guest_box = ttk.Checkbutton(network, text="允许局域网免密浏览（只读）", variable=browse_lan, command=lambda: changed())
    guest_box.grid(row=2, column=0, sticky="w")

    ttk.Frame(window, height=1, style="Rule.TFrame").grid(row=7, column=0, sticky="ew")
    footer = ttk.Frame(window, style="Shell.TFrame")
    footer.grid(row=8, column=0, sticky="ew", pady=(10, 0))
    footer.columnconfigure(0, weight=1)
    ttk.Label(footer, textvariable=feedback, style="Footer.TLabel", wraplength=310).grid(row=0, column=0, sticky="w")
    cancel = ttk.Button(footer, text="撤销更改", command=lambda: reset())
    cancel.grid(row=0, column=1, padx=6)
    apply = ttk.Button(footer, text="应用", style="Primary.TButton", command=lambda: commit())
    apply.grid(row=0, column=2)
    win.resizable(True, True)
    # Only capture literal widget labels. Library identities, paths, and editable
    # values are assigned through variables and retain their original text.
    static_labels = []
    def collect_labels(parent):
        for widget in parent.winfo_children():
            if isinstance(widget, (ttk.Label, ttk.Button, ttk.Checkbutton)) and not widget.cget("textvariable"):
                source = str(widget.cget("text"))
                if source:
                    static_labels.append((widget, source))
            collect_labels(widget)
    collect_labels(window)
    displayed_language = None

    def repaint_language():
        nonlocal displayed_language
        displayed_language = preference.language
        selected_language.set(displayed_language)
        win.title(tr("览库 · 设置"))
        for widget, source in static_labels:
            widget.configure(text=tr(source))
        version_label.configure(text=tr("版本 {version}", version=__version__) + (" · " + tr("开发版") if DEVELOPMENT_CHECKOUT else ""))
        if recent.current() < 0:
            recent.set(tr("切换到曾打开的资料库…"))
        sync_status()
        changed(feedback_source or None)
        win.update_idletasks()
        win.minsize(win.winfo_reqwidth(), win.winfo_reqheight())

    def choose_language():
        try:
            preference.set(selected_language.get())
        except OSError as exc:
            selected_language.set(preference.language)
            messagebox.showerror(tr("设置未应用"), tr(str(exc)), parent=win)
            return
        repaint_language()


    def copy_address():
        if service.running:
            win.clipboard_clear()
            win.clipboard_append(service.url)
            changed("已复制访问地址")

    def show():
        win.deiconify(); win.lift(); win.focus_force()

    def browse():
        nonlocal last_open
        if not service.running:
            show(); return
        if time.monotonic() - last_open < .5:
            return
        last_open = time.monotonic()
        try:
            url = service.server.admin_url
            if not webbrowser.open(url):
                raise OSError("系统未能启动默认浏览器。")
        except Exception as exc:
            changed(str(exc)); show()

    def open_storage():
        if service.running and not service.shared:
            if not webbrowser.open(service.url + "library-ui/storage.html"):
                changed("无法打开系统默认浏览器。")

    def dirty():
        return (draft_kind != "current" or mode.get() != service.shared or
                (mode.get() and (adapter.get() != service.host or browse_lan.get() != service.lan_browse)))

    feedback_source = ""

    def changed(message=None):
        nonlocal feedback_source
        pending = dirty()
        if draft_kind == "current":
            pending_library.grid_remove()
        else:
            selection.set(tr({"new": "待新建空库", "existing": "待切换", "restored": "待切换到恢复副本"}[draft_kind])
                          + "  " + str(draft_root)
                          + ("\n" + tr("应用后，此库将允许局域网免密浏览。") if mode.get() and browse_lan.get() else ""))
            pending_library.grid()
        combo.configure(state="readonly" if mode.get() and not busy else "disabled")
        shared_box.state(["disabled"] if busy else ["!disabled"])
        guest_box.state(["!disabled"] if mode.get() and not busy else ["disabled"])
        for btn in buttons:
            btn.state(["disabled"] if busy else ["!disabled"])
        recent.configure(state="disabled" if busy else "readonly")
        for btn in (apply, cancel):
            btn.state(["!disabled"] if pending and not busy else ["disabled"])
        for btn in (open_button, copy_button):
            btn.state(["!disabled"] if service.running else ["disabled"])
        storage_button.state(["!disabled"] if service.running and not service.shared else ["disabled"])
        if service.shared:
            storage_button.pack_forget()
        else:
            storage_button.pack(side="left")
        feedback_source = message if message is not None else ("有未应用的更改" if pending else service.bookmark_error or "设置已生效")
        feedback.set(tr(feedback_source))

    def sync_status():
        if service.running:
            status.set(tr("运行中 · 局域网共享" if service.shared else "运行中 · 仅本机"))
            address.set(service.url)
            address_label.set(tr("局域网访问地址" if service.shared else "本机访问地址"))
            current_name.set(service.identity["name"])
            current_path.set(str(service.lib.root))
            try:
                disk.set(tr("磁盘可用 {space} GiB", space=f"{shutil.disk_usage(service.lib.root).free / 1024**3:.1f}"))
            except OSError:
                disk.set(tr("资料库磁盘不可用"))
        else:
            current_name.set(tr("尚未打开资料库"))
            status.set(tr("服务未运行")); address.set("—"); disk.set("")
            address_label.set(tr("访问地址"))
        badge.configure(style="Running.TLabel" if service.running else "Status.TLabel")
        if tray:
            tray.set_status(status.get(), service.url if service.running else "", address_label.get())

    def reset(message=None):
        nonlocal draft_root, draft_kind, draft_identity
        draft_root = service.lib.root if service.lib else initial
        draft_kind, draft_identity = "current", {}
        mode.set(service.shared)
        browse_lan.set(service.lan_browse)
        adapter.set(service.host if service.shared else next(iter(ips), ""))
        recent.set(tr("切换到曾打开的资料库…"))
        changed(message)

    def load_known():
        known[:] = known_libraries.entries(home)
        recent.configure(values=[r["name"]+"　·　"+r["root"] for r in known])

    def select_known():
        index = recent.current()
        if 0 <= index < len(known):
            entry = known[index]
            select_path(entry["root"], entry)

    def select_path(selected, expected):
        nonlocal draft_root, draft_kind, draft_identity
        try:
            path = Path(selected).resolve()
            identity = check_remembered(path,expected)
            draft_root, draft_identity = path, identity
            draft_kind = "current" if service.running and path == service.lib.root and identity == service.identity else "existing"
            changed()
        except (OSError,ValueError,sqlite3.Error) as exc:
            messagebox.showerror(tr("无法选择资料库"),str(selected)+"\n"+tr(str(exc)),parent=win)

    def choose():
        selected = filedialog.askdirectory(title=tr("选择已有资料库（含 library.sqlite3）"), mustexist=True, parent=win)
        if selected:
            select_path(selected,{})

    def new():
        nonlocal draft_root, draft_kind, draft_identity
        parent = filedialog.askdirectory(title=tr("新库将建在哪个目录下？"), mustexist=True, parent=win)
        if not parent:return
        name = simpledialog.askstring(tr("新建空库"), tr("资料库名称（同时作为新文件夹名称）"), parent=win)
        if not name:return
        if (name in (".","..") or name != name.strip(" .") or
            any(c in '<>:"/\\|?*' or ord(c)<32 for c in name) or PureWindowsPath(name).is_reserved()):
            messagebox.showinfo(tr("新建空库"), tr("请使用有效的文件夹名称。"), parent=win); return
        path = Path(parent) / name
        if path.exists():
            messagebox.showinfo(tr("新建空库"), tr("同名文件或目录已存在，请换一个名称。"), parent=win); return
        draft_root, draft_kind, draft_identity = path, "new", {}
        changed()

    def recover():
        nonlocal busy
        archive = filedialog.askopenfilename(title=tr("选择要打开的整库 ZIP"), filetypes=[(tr("ZIP 备份"),"*.zip")], parent=win)
        if not archive:return
        parent = filedialog.askdirectory(title=tr("选择放置新资料库的文件夹"), mustexist=True, parent=win)
        if not parent:return
        dest = Path(parent) / (tr("资产库-恢复-") + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        if updater.state in ("installing", "restarting"):
            messagebox.showinfo(tr("正在更新"), tr("更新完成后即可恢复资料库。"), parent=win)
            return
        busy = True; changed("正在还原独立副本，当前服务继续运行…")
        def worker():
            try:
                restore(archive, dest)
                restore_result.put((dest, read_identity(dest), None))
            except Exception as exc:
                restore_result.put((None, {}, str(exc)))
        threading.Thread(target=worker, daemon=True).start()

    def commit():
        nonlocal draft_kind, draft_identity
        if busy or updater.state in ("installing","restarting") or not dirty():return
        host = adapter.get() if mode.get() else "127.0.0.1"
        created_here = False
        try:
            if mode.get() and host not in lan_ips():
                raise ValueError("当前网卡没有这个 IPv4 地址。请重新选择监听地址。")
            if draft_kind == "new":
                draft_root.mkdir()
                created_here = True
            else:
                check_remembered(draft_root, draft_identity or service.identity)
            service.activate(draft_root, mode.get(), host, lan_browse=browse_lan.get())
            sync_status(); reset("更改已应用")
        except Exception as exc:
            if created_here:
                try:
                    draft_root.rmdir()  # Retry can create it again if initialization never wrote any files.
                except OSError:
                    try:
                        draft_identity = read_identity(draft_root)
                        draft_kind = "existing"
                    except (ValueError, OSError, sqlite3.Error):
                        pass
            sync_status(); changed("应用失败，当前设置见上方运行状态。")
            messagebox.showerror(tr("设置未应用"), tr(str(exc)), parent=win)

    def close():
        nonlocal exiting
        if updater.state == "installing":
            show(); messagebox.showinfo(tr("正在更新"), tr("更新完成后服务会自动重启。"), parent=win); return
        if busy:
            show(); messagebox.showinfo(tr("正在恢复备份"), tr("恢复完成后即可退出。"), parent=win); return
        exiting = True
        service.close(); win.destroy()

    def dismiss():
        if tray and tray.visible:
            win.withdraw()
        else:
            close()

    last_health = 0.0
    notified = None
    def pump():
        nonlocal notified
        nonlocal busy, draft_root, draft_kind, draft_identity, last_health
        if displayed_language != preference.language:
            repaint_language()
        if busy and not restore_result.empty():
            dest, identity, error = restore_result.get()
            busy = False
            if error:
                changed("恢复失败"); show(); messagebox.showerror(tr("无法恢复备份"), tr(error), parent=win)
            else:
                draft_root, draft_identity, draft_kind = dest, identity, "restored"
                changed("新资料库已创建。点击「应用」打开它。")
        while not commands.empty() and not exiting:
            action = commands.get()
            if action == OPEN:browse()
            elif action == MANAGE:show()
            elif action == COPY:copy_address()
            elif action == CHECK:open_updates()
            elif action == EXIT:close()
        if not exiting:
            if time.monotonic() - last_health > 5:
                last_health = time.monotonic()
                if updater.state == "available" and tray and updater.release["version"] != notified:
                    notified = updater.release["version"]
                    tray.notify_update(notified)
                if service.server and not service.running and status.get() != tr("服务未运行"):
                    sync_status(); changed("服务意外停止。请重新选择资料库并应用。"); show()
            win.after(80, pump)

    if os.name == "nt":
        from .windows_tray import Tray, OPEN, MANAGE, COPY, EXIT, CHECK
        tray = Tray(home, artwork / "tray.ico", commands.put, tr)
        if tray.existing:
            if not tray.activate_existing(background):
                messagebox.showinfo(tr("览库"), tr("已有实例正在启动，请稍后从通知区域打开。"), parent=win)
            tray.close(); win.destroy(); return
        tray.install()
        updater.open_settings = lambda: commands.put(MANAGE)
        updater.finish = lambda: commands.put(EXIT)
        updater.schedule()
    repaint_language()
    win.protocol("WM_DELETE_WINDOW", dismiss)
    win.after(80, pump)
    if not tray or not tray.visible:show()

    def startup():
        error = startup_error
        if not error:
            try:
                shared = bool(saved.get("shared")) and saved.get("bind") in ips
                offline = bool(saved.get("shared")) and not shared
                port = saved.get("port",8786)
                if type(port) != int or not 1 <= port <= 65535:port = 8786
                service.activate(initial, shared, saved["bind"] if shared else "127.0.0.1",
                                 remember=not offline, preferred_port=port, lan_browse=saved.get("lan_browse",True) is True)
                sync_status(); reset()
                if not background:browse()
                if offline:
                    changed("原共享地址已离线；本次仅供本机访问。"); show()
                return
            except Exception as exc:
                error = str(exc)
        sync_status(); reset(error); show()
        if updater.checkpoint and messagebox.askyesno(tr("更新未完成"),tr(error)+"\n"+tr("使用更新前的程序打开资料库副本？"),parent=win):
            from .update_recovery import open_recovered
            try:open_recovered(updater.checkpoint)
            except Exception as exc:messagebox.showerror(tr("无法恢复"),tr(str(exc)),parent=win)
    win.after(0, startup)
    try:
        win.mainloop()
    finally:
        updater.stop.set()
        if tray:tray.close()

