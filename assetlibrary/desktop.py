"""Windows notification-area settings and local desktop launcher."""
import ipaddress
import json
import logging
import os
import queue
import socket
import sqlite3
import threading
import time
import webbrowser
from contextlib import closing
from pathlib import Path
from tkinter import BooleanVar, Entry, Menu, PhotoImage, StringVar, Tk, messagebox, ttk

from . import __version__, DEVELOPMENT_CHECKOUT, known_libraries
from . import desktop_library_dialogs as dialogs
from .backup import restore
from .cli import app_home
from .desktop_language import LanguagePreference
from .desktop_service import DesktopService, check_remembered, read_identity, startup_library


update_log = logging.getLogger(__name__)


def settings_style(win):
    page, white, ink, muted = "#F2F5F9", "#FFFFFF", "#223349", "#53647A"
    border = "#B7C1CC"
    blue, blue_hover, tint = "#214FD2", "#193DA7", "#E2EAFF"
    win.configure(background=page)
    style = ttk.Style(win)
    style.theme_use("clam")
    density = float(win.tk.call("tk", "scaling")) / (96 / 72)
    font = ("Microsoft YaHei UI", -min(17, round(14 * density)))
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
    style.configure("TButton", width=0, padding=(11, 6), bordercolor=border, lightcolor=white, darkcolor=white,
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
    style.configure("Page.TFrame", background=white)
    style.configure("Panel.TFrame", background=white)
    style.configure("PanelTitle.TLabel", background=white, font=(font[0], -15))
    style.configure("Title.TLabel", background=white, font=(font[0], -22))
    style.configure("Hero.TFrame", background="#F2F6FF")
    style.configure("Hero.TLabel", background="#F2F6FF")
    style.configure("HeroName.TLabel", background="#F2F6FF", foreground=ink, font=(font[0], -24))
    style.configure("Status.TLabel", background="#F2F6FF", foreground=muted)
    style.configure("Running.TLabel", background="#F2F6FF", foreground="#276E59")
    style.configure("Mono.TLabel", background=white, font=("Segoe UI", -14), foreground=ink)
    style.configure("Tab.TButton", anchor="w", background=page, borderwidth=0, padding=(10,8), relief="flat")
    style.configure("CurrentTab.TButton", anchor="w", background=tint, foreground=blue, padding=(10,8), relief="flat", borderwidth=0)
    style.configure("Link.TButton", anchor="w", background=white, borderwidth=0, padding=(5,5), foreground=muted)
    style.configure("Task.TButton", anchor="w", padding=(10,8), background=white)
    style.configure("TCheckbutton", background=white)
    style.configure("Quiet.TLabel", background=white, foreground=muted,font=(font[0],-12))
    style.configure("HeroMeta.TLabel",background="#F2F6FF",foreground=muted)
    style.configure("HeroLink.TButton",background="#F2F6FF",foreground=blue,borderwidth=0,padding=(5,3))
    style.configure("Version.TLabel",background=page,foreground=muted,font=(font[0],-12))
    style.configure("Task.TFrame",background=white,relief="solid",borderwidth=1,bordercolor="#D2DAE6")
    style.configure("Task.TButton",background=white,borderwidth=0,padding=(5,3))
    style.configure("TaskHint.TLabel",background=white,foreground=muted,font=(font[0],-12))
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
    def load_startup_target():
        pending = updater.profile_receipt(home / "Library", "", 0)
        if pending.is_file():
            record = json.loads(pending.read_text(encoding="utf8"))
            if record.get("status") == "pending" and record.get("to") == updater.current:
                root = Path(record["root"])
                launch = record["launch"]
                settings = dict(record["identity"], root=str(root), bind=launch["host"], port=launch["port"],
                                shared=launch["shared"], lan_browse=launch["lan_browse"])
                updater.bind_library(root, launch["host"], launch["port"], launch["shared"], launch["lan_browse"])
                check_remembered(root, record["identity"])
                return root, settings
        return startup_library(home)

    initial = home / "Library"
    startup_attempted = False
    assistant_refresh_pending = False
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
    adapter = StringVar(value=next(iter(ips), ""))
    status = StringVar(value=tr("正在启动"))
    current_name = StringVar(value=tr("尚未打开资料库"))
    current_path = StringVar(value="—")
    address = StringVar(value="—")
    address_label = StringVar(value=tr("访问地址"))
    feedback = StringVar()
    active_page = "library"
    network_effect = StringVar()
    guest_summary = StringVar()
    port_draft = StringVar(value="8786")
    window = ttk.Frame(win, style="Page.TFrame")
    window.pack(fill="both", expand=True)
    window.columnconfigure(1, weight=1)
    window.rowconfigure(1, weight=1)
    brand = ttk.Frame(window, style="Page.TFrame", padding=(16, 7))
    brand.grid(row=0, column=0, columnspan=2, sticky="ew")
    mark = PhotoImage(master=win, file=str(artwork / "desktop-wordmark.png")).subsample(2)
    ttk.Label(brand, image=mark).pack(side="left", padx=(0, 15))
    ttk.Label(brand, text="桌面设置", style="Muted.TLabel").pack(side="left")
    compact = float(win.tk.call("tk", "scaling")) > 1.8
    rail = ttk.Frame(window, style="Shell.TFrame", padding=(7, 16))
    rail.grid(row=1, column=0, rowspan=2, sticky="nswe")
    rail.columnconfigure(0, weight=1)
    rail.rowconfigure(3, weight=1)
    atlas=PhotoImage(master=win,file=str(artwork/"desktop-workspace-icons.png"))
    icons={}
    for index,name in enumerate(("library","network","update","folder","new","restore","key","account","storage")):
        icon=PhotoImage(master=win,width=18,height=18)
        win.tk.call(str(icon),"copy",str(atlas),"-from",index*18,0,index*18+18,18)
        icons[name]=icon
    def open_updates():
        from .desktop_update_window import show_update_window
        show_update_window(win, updater, service, preference)

    def switch_page(page):
        nonlocal active_page
        active_page = page
        (network if page == "library" else library).grid_remove()
        (library if page == "library" else network).grid()
        for button, name in ((library_tab, "library"), (network_tab, "network")):
            button.configure(style="CurrentTab.TButton" if page == name else "Tab.TButton")
        changed()

    library_tab = ttk.Button(rail, text="当前资料库", image=icons["library"], compound="left", command=lambda: switch_page("library"))
    network_tab = ttk.Button(rail, text="网络访问", image=icons["network"],compound="left", command=lambda: switch_page("network"))
    update_tab = ttk.Button(rail,text="软件更新",image=icons["update"],compound="left",style="Tab.TButton",command=open_updates)
    for idx,nav in enumerate((library_tab,network_tab,update_tab)):
        nav.grid(row=idx,column=0,sticky="ew",pady=2)
    selected_language = StringVar(value=preference.language)
    language_menu = ttk.Menubutton(brand, text="中文 / EN", width=7)
    choices = Menu(language_menu, tearoff=False)
    for label, value in (("简体中文", "zh-CN"), ("English", "en")):
        choices.add_radiobutton(label=label, value=value, variable=selected_language, command=lambda: choose_language())
    language_menu.configure(menu=choices)
    language_menu.pack(side="right")

    page_padding = (15, 8) if compact else (21, 12)
    library = ttk.Frame(window, style="Page.TFrame", padding=page_padding)
    network = ttk.Frame(window, style="Page.TFrame", padding=page_padding)
    for page in (library, network):
        page.grid(row=1, column=1, sticky="nsew")
        page.columnconfigure(0, weight=1)

    def panel(parent, row):
        frame = ttk.Frame(parent, style="Panel.TFrame", padding=(14, 6 if compact else 10))
        frame.grid(row=row, column=0, sticky="ew", pady=(0, 10))
        frame.columnconfigure(0, weight=1)
        return frame

    heading=ttk.Frame(library)
    heading.grid(row=0,column=0,sticky="ew",pady=(0,9))
    ttk.Label(heading,text="当前资料库",style="Title.TLabel").pack(side="left")
    switch_button=ttk.Button(heading,text="切换资料库",command=lambda: choose())
    switch_button.pack(side="right")
    hero=ttk.Frame(library,style="Hero.TFrame",padding=(14,10))
    hero.grid(row=1,column=0,sticky="ew",pady=(0,8))
    hero.columnconfigure(0,weight=1)
    name_label=ttk.Label(hero,textvariable=current_name,style="HeroName.TLabel",anchor="w",wraplength=360)
    name_label.grid(row=0,column=0,sticky="ew")
    badge=ttk.Label(hero,textvariable=status,style="Status.TLabel")
    badge.grid(row=1,column=0,sticky="w")
    open_button=ttk.Button(hero,text="打开资料库",style="Primary.TButton",command=lambda: browse())
    open_button.grid(row=0,column=1,rowspan=2,sticky="e",padx=(8,0))
    info=ttk.Frame(hero,style="Hero.TFrame")
    info.grid(row=2,column=0,columnspan=2,sticky="ew",pady=(9,0))
    info.columnconfigure(1,weight=1)
    ttk.Label(info,text="存放目录",style="HeroMeta.TLabel").grid(row=0,column=0,sticky="w",padx=(0,8))
    path_label=ttk.Label(info,textvariable=current_path,style="Hero.TLabel",wraplength=370)
    path_label.grid(row=0,column=1,columnspan=2,sticky="ew",pady=3)
    path_label.bind("<Configure>",lambda event:path_label.configure(wraplength=max(170,event.width-4)))
    ttk.Label(info,textvariable=address_label,style="HeroMeta.TLabel").grid(row=1,column=0,sticky="w",padx=(0,8))
    url_entry=Entry(info,textvariable=address,width=16,state="readonly",font=("Segoe UI",-14),
                    foreground=ink,readonlybackground="#F2F6FF",borderwidth=0,highlightthickness=0)
    url_entry.grid(row=1,column=1,sticky="ew")
    copy_button=ttk.Button(info,text="复制访问地址",style="HeroLink.TButton",command=lambda: copy_address())
    copy_button.grid(row=1,column=2,sticky="e")
    ttk.Label(library,text="管理资料库",style="PanelTitle.TLabel").grid(row=3,column=0,sticky="w",pady=(10,5))
    actions=ttk.Frame(library)
    actions.grid(row=4,column=0,sticky="ew")
    for col in (0,1): actions.columnconfigure(col,weight=1,uniform="actions")
    buttons=[]
    for col,(label,icon,callback) in enumerate((("新建资料库","new",lambda: create_task(False)),
                                              ("从备份恢复","restore",lambda: create_task(True)))):
        card=ttk.Frame(actions,style="Task.TFrame",padding=(7,4))
        card.grid(row=0,column=col,sticky="ew",padx=(0,5) if col==0 else (5,0))
        item=ttk.Button(card,text=label,image=icons[icon],compound="left",style="Task.TButton",command=callback)
        item.pack(fill="x")
        hint=ttk.Label(card,text="在指定位置创建空库" if col==0 else "将 ZIP 恢复为独立副本",style="TaskHint.TLabel")
        hint.pack(fill="x",padx=(25,1),pady=(0,2))
        hint.bind("<Configure>",lambda event,w=hint:w.configure(wraplength=max(60,event.width-3)))
        for surface in (hint,card):
            surface.bind("<Button-1>",lambda _event,b=item: b.invoke())
        buttons.append(item)
    history=ttk.Frame(library)
    history.grid(row=5,column=0,sticky="ew",pady=(10,0))
    ttk.Label(history,text="曾打开的资料库",style="PanelTitle.TLabel").pack(anchor="w")
    history_items=ttk.Frame(history)
    history_items.pack(fill="x",pady=(2,0))
    history_buttons=[]
    tools_row=ttk.Frame(library)
    tools_row.grid(row=6,column=0,sticky="w",pady=(8,0))
    def open_setting(fragment):
        if service.running:
            try:
                if not webbrowser.open(service.server.admin_url+"library-ui/access.html#"+fragment):
                    raise OSError("无法打开系统默认浏览器。")
            except OSError as exc:
                changed(str(exc))
    admin_buttons=[]
    for label,icon,fragment in (("访问密钥","key","keys"),("管理主账号","account","account"),("文件存储","storage","storage")):
        btn=ttk.Button(tools_row,text=label,image=icons[icon],compound="left",style="Link.TButton",command=lambda f=fragment:open_setting(f))
        btn.pack(side="left",padx=(0,4))
        admin_buttons.append(btn)
    def recover_previous_library():
        if not messagebox.askyesno(tr("更新未完成"), tr("使用更新前的程序打开资料库副本？"), parent=win):
            return
        try:
            updater.recover()
        except (OSError, ValueError) as exc:
            messagebox.showerror(tr("无法恢复"), tr(str(exc)), parent=win)
        changed()

    recovery_button = ttk.Button(tools_row, text="打开更新前的资料库副本…", command=recover_previous_library)

    ttk.Label(network, text="网络访问", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 12))
    live = panel(network, 1)
    ttk.Label(live, text="当前生效", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(live, textvariable=status, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(4, 0))
    ttk.Label(live, textvariable=address, style="Mono.TLabel").grid(row=2, column=0, sticky="w")
    ttk.Label(live, textvariable=guest_summary, style="Muted.TLabel").grid(row=3, column=0, sticky="w")
    edit = panel(network, 2)
    ttk.Label(edit, text="网络设置草稿", style="PanelTitle.TLabel").grid(row=0, column=0, sticky="w")
    shared_box = ttk.Checkbutton(edit, text="允许可信局域网设备访问", variable=mode, command=lambda: changed())
    shared_box.grid(row=1, column=0, columnspan=2, sticky="w")
    guest_box = ttk.Checkbutton(edit, text="允许局域网免密浏览（只读）", variable=browse_lan, command=lambda: changed())
    guest_box.grid(row=2, column=0, columnspan=2, sticky="w")
    ttk.Label(edit, text="监听地址", style="PanelTitle.TLabel").grid(row=3, column=0, sticky="w", pady=(10, 0))
    combo = ttk.Combobox(edit, textvariable=adapter, values=ips, width=16, state="readonly")
    combo.grid(row=3, column=1, sticky="e", pady=(10, 0))
    def refresh_adapters():
        ips[:] = lan_ips()
        combo.configure(values=ips)
        changed()

    ttk.Label(edit, text="端口").grid(row=4, column=0, sticky="w", pady=(7,0))
    port_entry=ttk.Entry(edit, textvariable=port_draft, width=9)
    port_entry.grid(row=4,column=1,sticky="e",pady=(7,0))
    combo.configure(postcommand=refresh_adapters)
    combo.bind("<<ComboboxSelected>>", lambda _: changed())
    ttk.Label(edit, textvariable=network_effect, style="Muted.TLabel", wraplength=460).grid(row=5, column=0, columnspan=2, sticky="w", pady=(6, 0))

    footer = ttk.Frame(window, style="Shell.TFrame", padding=(22, 9))
    footer.grid(row=2, column=1, sticky="ew")
    footer.columnconfigure(0, weight=1)
    version_label = ttk.Label(rail, style="Version.TLabel",wraplength=145)
    version_label.grid(row=4,column=0,sticky="sw",padx=4)
    ttk.Label(footer, textvariable=feedback, style="Footer.TLabel", wraplength=390).grid(row=0, column=0, sticky="w")
    cancel = ttk.Button(footer, text="撤销草稿", command=lambda: discard())
    cancel.grid(row=0, column=1, padx=6)
    apply = ttk.Button(footer, style="Primary.TButton", command=lambda: commit())
    apply.grid(row=0, column=2)
    win.resizable(True, True)
    win.geometry("820x612")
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

    def fit_content():
        win.update_idletasks()
        win.minsize(700, max(465, min(610, win.winfo_reqheight())))

    def repaint_language():
        nonlocal displayed_language
        displayed_language = preference.language
        selected_language.set(displayed_language)
        win.title(tr("览库 · 设置"))
        for widget, source in static_labels:
            widget.configure(text=tr(source))
        version_label.configure(text=tr("版本 {version}", version=__version__) + ("\n" + tr("开发版") if DEVELOPMENT_CHECKOUT else ""))
        refresh_history()
        sync_status()
        changed(feedback_source or None)
        fit_content()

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

    def listener_changed():
        return (mode.get() != service.shared or (mode.get() and adapter.get() != service.host)
                or port_draft.get() != str(service.server.effective_port if service.running else 8786))

    def guest_changed():
        return mode.get() and browse_lan.get() != service.lan_browse

    def dirty():
        if active_page == "library":
            return draft_kind != "current"
        return listener_changed() or guest_changed()

    feedback_source = ""

    def changed(message=None):
        nonlocal feedback_source
        pending = dirty()
        combo.configure(state="readonly" if mode.get() and not busy else "disabled")
        shared_box.state(["disabled"] if busy else ["!disabled"])
        guest_box.state(["!disabled"] if mode.get() and not busy else ["disabled"])
        for btn in buttons:
            btn.state(["disabled"] if busy else ["!disabled"])
        for btn in [switch_button,*history_buttons]:
            btn.state(["disabled"] if busy else ["!disabled"])
        if listener_changed():
            effect = "应用后重新连接当前资料库，访问地址可能改变。"
        elif guest_changed():
            effect = "访客权限将立即生效，连接地址保持不变。"
        else:
            effect = "修改后可在这里查看对访问的影响。"
        network_effect.set(tr(effect))
        port_value = port_draft.get()
        valid_port = port_value.isascii() and port_value.isdecimal() and len(port_value)<=5 and 1<=int(port_value)<=65535
        network_possible = valid_port and service.running and (not mode.get() or adapter.get() in ips)
        if active_page == "network" and not service.running:
            network_effect.set(tr("打开资料库后可应用网络设置。"))
        elif active_page == "network" and mode.get() and adapter.get() not in ips:
            network_effect.set(tr("尚无可用的局域网地址，请连接网络后重新选择。"))
        elif active_page == "network" and not valid_port:
            network_effect.set(tr("请输入 1 至 65535 之间的端口。"))
        if active_page == "network":
            label = "应用并重新连接" if listener_changed() else "应用访客权限"
        else:
            label = {"new": "创建并打开", "restored": "打开恢复副本", "existing": "切换到此库", "current": "应用"}[draft_kind]
        apply.configure(text=tr(label))
        for btn in (apply, cancel):
            if pending:
                btn.grid()
                btn.state(["!disabled"] if not busy else ["disabled"])
            else:
                btn.grid_remove()
        if active_page == "network" and not network_possible:
            apply.state(["disabled"])
        for btn in admin_buttons:
            btn.state(["!disabled"] if service.running else ["disabled"])
        for btn in (open_button, copy_button):
            btn.state(["!disabled"] if service.running else ["disabled"])
        if updater.recovery_error and updater.checkpoint:
            recovery_button.pack(side="left", padx=(6, 0))
            recovery_button.state(["disabled"] if updater.recovering else ["!disabled"])
        else:
            recovery_button.pack_forget()
        if message is not None:
            feedback_source = message
        elif pending:
            feedback_source = "有未应用的更改"
        elif service.running:
            feedback_source = service.bookmark_error or "设置已生效"
        else:
            feedback_source = "尚未打开资料库"
        feedback.set(tr(feedback_source))
        fit_content()

    def sync_status():
        nonlocal assistant_refresh_pending
        if startup_attempted:
            from .desktop_update_window import refresh_assistant_endpoint
            try:
                refresh_assistant_endpoint(updater, service, preference)
                assistant_refresh_pending = False
            except OSError as exc:
                assistant_refresh_pending = True
                # The next health check republishes the endpoint if the assistant was reading it.
                update_log.warning("Could not refresh the update assistant address: %s", exc)
        if service.running:
            status.set(tr("运行中 · 局域网共享" if service.shared else "运行中 · 仅本机"))
            address.set(service.url)
            address_label.set(tr("局域网访问地址" if service.shared else "本机访问地址"))
            current_name.set(service.identity["name"])
            current_path.set(str(service.lib.root))
            guest_text = "此地址仅供这台电脑访问。"
            if service.shared:
                guest_text = "同一局域网内可免密浏览。" if service.lan_browse else "局域网访客需要访问密钥。"
            guest_summary.set(tr(guest_text))
        else:
            current_name.set(tr("尚未打开资料库"))
            status.set(tr("服务未运行")); address.set("—")
            address_label.set(tr("访问地址"))
            current_path.set("—")
            guest_summary.set("")
        badge.configure(style="Running.TLabel" if service.running else "Status.TLabel")
        if tray:
            tray.set_status(status.get(), service.url if service.running else "", address_label.get())

    def reset(message=None, scope="all"):
        nonlocal draft_root, draft_kind, draft_identity
        if scope in ("all", "library"):
            draft_root = service.lib.root if service.lib else initial
            draft_kind, draft_identity = "current", {}
            refresh_history()
        if scope in ("all", "network"):
            port_draft.set(str(service.server.effective_port if service.running else 8786))
            mode.set(service.shared)
            browse_lan.set(service.lan_browse)
            adapter.set(service.host if service.shared else next(iter(ips), ""))
        changed(message)

    def discard():
        reset(scope=active_page)
        (shared_box if active_page == "network" else switch_button).focus_set()

    def refresh_history():
        records=known_libraries.entries(home)
        for child in history_items.winfo_children(): child.destroy()
        history_buttons.clear()
        others=[r for r in records if r.get("opened",True) and (not service.running or Path(r["root"])!=service.lib.root)]
        if not others:
            ttk.Label(history_items,text=tr("暂无其他资料库"),style="Quiet.TLabel").pack(anchor="w")
        for entry in others[:2]:
            row=ttk.Frame(history_items)
            row.pack(fill="x")
            row.columnconfigure(1,weight=1)
            button=ttk.Button(row,text=entry["name"],image=icons["folder"],compound="left",
                              style="Link.TButton",command=lambda r=entry:choose(r))
            button.grid(row=0,column=0,sticky="w")
            location=ttk.Label(row,text=entry["root"],width=1,anchor="w",style="Quiet.TLabel")
            location.grid(row=0,column=1,sticky="ew",padx=(6,0))
            location.bind("<Button-1>",lambda _event,b=button:b.invoke())
            history_buttons.append(button)

    def activate_selected(path,expected):
        nonlocal draft_root,draft_kind,draft_identity
        try:
            selected=Path(path).resolve()
            identity=check_remembered(selected,expected)
            draft_root,draft_identity,draft_kind=selected,identity,"existing"
            switch_page("library")
            commit()
            if draft_kind!="current":
                reset(feedback_source, "library")
        except (OSError,ValueError,sqlite3.Error) as exc:
            messagebox.showerror(tr("无法选择资料库"),str(path)+"\n"+tr(str(exc)),parent=win)

    def choose(entry=None):
        if busy:return
        dialogs.choose_library(win,tr,known_libraries.entries(home),service.lib.root if service.running else None,
                               entry,activate_selected)

    def create_task(restoring):
        if busy:return
        dialogs.library_form(win,tr,restoring,service.lib.root.parent if service.running else home,prepare_library)

    def prepare_library(restoring,archive,dest):
        nonlocal busy
        if updater.state in ("installing","restarting"):
            changed("更新完成后可应用设置。")
            return
        busy=True
        changed("正在还原独立副本，当前服务继续运行…" if restoring else "正在创建资料库…")
        def worker():
            try:
                if restoring:
                    restore(archive,dest)
                else:
                    from .library import Library
                    dest.mkdir()
                    Library(dest)
                identity=read_identity(dest)
                if restoring and identity["name"]!=dest.name:
                    with closing(sqlite3.connect(dest/"library.sqlite3")) as db:
                        db.execute("UPDATE library_identity SET name=?",(dest.name,))
                        db.commit()
                    identity=read_identity(dest)
                # A completed copy remains available even when the current library stays open.
                warning=None
                try: known_libraries.remember(home,dest,identity,opened=False)
                except OSError as exc: warning=str(exc)
                restore_result.put((dest,identity,restoring,None,warning))
            except Exception as exc:
                restore_result.put((dest,{},restoring,str(exc),None))
        threading.Thread(target=worker,daemon=True).start()

    def commit():
        nonlocal draft_kind, draft_identity
        if busy or not dirty():
            return
        if updater.state in ("installing", "restarting"):
            changed("更新完成后可应用设置。")
            return
        network_page = active_page == "network"
        shared = mode.get() if network_page else service.shared
        host = (adapter.get() if shared else "127.0.0.1") if network_page else service.host
        lan_browse = browse_lan.get() if network_page else service.lan_browse
        path = service.lib.root if network_page and service.lib else draft_root
        try:
            if service.running and (not network_page or listener_changed()):
                if updater.network_busy() or updater.active:
                    changed("请等待当前传输完成，再应用更改。")
                    return
                with closing(sqlite3.connect((service.lib.root / "library.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
                    if db.execute("SELECT 1 FROM maintenance_jobs WHERE state IN ('running','pausing') LIMIT 1").fetchone():
                        changed("当前有存储作业，请在作业完成后应用。")
                        return
            if network_page and shared and host not in (refreshed := lan_ips()):
                ips[:] = refreshed
                combo.configure(values=refreshed)
                raise ValueError("当前网卡没有这个 IPv4 地址。请重新选择监听地址。")
            check_remembered(path, service.identity if network_page else draft_identity)
            current_port = int(service.server.effective_port) if service.running else 8786
            requested_port = int(port_draft.get()) if network_page else current_port
            service.activate(path, shared, host, lan_browse=lan_browse, preferred_port=requested_port,
                             strict_port=network_page and requested_port!=current_port)
            sync_status()
            # A network draft belongs to the library on which it was prepared.
            reset("更改已应用", "network" if network_page else "all")
            (shared_box if network_page else open_button).focus_set()
        except Exception as exc:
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
    last_assistant_poll = 0.0
    last_recovery_message = None
    notified = None
    def pump():
        nonlocal notified, last_assistant_poll, last_recovery_message
        nonlocal busy, draft_root, draft_kind, draft_identity, last_health
        if displayed_language != preference.language:
            repaint_language()
        if busy and not restore_result.empty():
            dest, identity, restoring, error, warning = restore_result.get()
            busy = False
            if error:
                changed("恢复失败" if restoring else "创建失败"); show(); messagebox.showerror(tr("无法恢复备份" if restoring else "创建失败"), tr(error), parent=win)
            else:
                reset("恢复副本已准备好，可以打开。" if restoring else "已创建空资料库","library")
                show()
                dialogs.show_result(win,tr,restoring,dest,identity["name"],service.identity.get("name","") if service.running else "",
                                    lambda:activate_selected(dest,identity),warning)
        while not commands.empty() and not exiting:
            action = commands.get()
            if action == OPEN:browse()
            elif action == MANAGE:show()
            elif action == COPY:copy_address()
            elif action == CHECK:open_updates()
            elif action == EXIT:close()
        if not exiting:
            if time.monotonic() - last_assistant_poll >= 1:
                from .desktop_update_window import consume_assistant_retry
                last_assistant_poll = time.monotonic()
                if updater.recovery_error and updater.message != last_recovery_message:
                    last_recovery_message = updater.message
                    changed(updater.message)
                try:
                    if not busy and consume_assistant_retry(updater):
                        startup(retry=True)
                except OSError as exc:
                    update_log.warning("Could not read update retry request: %s", exc)
            if time.monotonic() - last_health > 5:
                last_health = time.monotonic()
                if assistant_refresh_pending:
                    sync_status()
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
        updater.open_update_window = lambda: commands.put(CHECK)
        updater.finish = lambda: commands.put(EXIT)
        updater.schedule()
    port_draft.trace_add("write", lambda *_: changed())
    switch_page("library")
    repaint_language()
    win.protocol("WM_DELETE_WINDOW", dismiss)
    win.after(80, pump)
    if not background or not tray or not tray.visible:show()

    def startup(retry=False):
        nonlocal initial, startup_attempted
        startup_attempted = True
        try:
            if retry and service.running:
                record = json.loads(updater.receipt_path.read_text(encoding="utf8"))
                if service.lib.root != Path(record["root"]).resolve():
                    raise ValueError("这个位置的资料库已更换。请重新选择要打开的库。")
                check_remembered(service.lib.root, record["identity"])
                updater.verify_restart(service.lib.root, int(service.server.effective_port))
                sync_status()
                return

            initial, settings = load_startup_target()
            if retry:
                check_remembered(initial, settings)
            current_ips = lan_ips()
            ips[:] = current_ips
            combo.configure(values=current_ips)
            shared = bool(settings.get("shared")) and settings.get("bind") in ips
            offline = bool(settings.get("shared")) and not shared
            port = settings.get("port", 8786)
            if type(port) != int or not 1 <= port <= 65535:
                port = 8786
            service.activate(initial, shared, settings["bind"] if shared else "127.0.0.1",
                             remember=not offline, preferred_port=port, lan_browse=settings.get("lan_browse", True) is True)
            sync_status()
            reset()
            if offline:
                changed("原共享地址已离线；本次仅供本机访问。")
                show()
        except Exception as exc:
            error = str(exc)
            if updater.checkpoint:
                updater.recovery_error = updater.message = error
                updater.state = "error"
            sync_status()
            reset(error)
            if not retry:
                show()

    win.after(0, startup)
    try:
        win.mainloop()
    finally:
        updater.stop.set()
        if tray:tray.close()

