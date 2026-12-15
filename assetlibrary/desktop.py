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
from tkinter import BooleanVar, Entry, PhotoImage, StringVar, Tk, messagebox, ttk

from . import __version__, DEVELOPMENT_CHECKOUT, known_libraries, maintenance
from . import desktop_library_dialogs as dialogs
from .backup import restore
from .cli import app_home
from .desktop_language import LanguagePreference
from .desktop_native import NativeSettings
from .desktop_service import DesktopService, check_remembered, read_identity, startup_library
from .desktop_workspace import DesktopWorkspace
from .library import Problem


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
    style.configure("ActiveName.TLabel",background="#F2F6FF",foreground=ink,font=(font[0],-21))
    style.configure("ListName.TLabel",foreground=ink,font=(font[0],-15))
    style.configure("Row.TButton",padding=(9,3),foreground=blue)
    style.configure("ListRule.TFrame",background="#DDE4EB")
    style.configure("NetworkURL.TLabel",background="#F2F6FF",foreground=ink,font=("Segoe UI",-18))
    style.configure("Lang.TButton",padding=(9,3))
    style.configure("LanguageOn.TButton",background=tint,foreground=blue,bordercolor=blue,padding=(9,3))
    style.configure("Utility.TButton",padding=(8,3),bordercolor=border)
    style.configure("Adapter.Treeview",rowheight=round(26*min(density,1.12)),padding=2,background=white,fieldbackground=white,bordercolor=border)
    style.map("Adapter.Treeview",background=[("selected",tint)],foreground=[("selected",blue)])
    style.layout("Choice.TRadiobutton",style.layout("TButton"))
    style.configure("Choice.TRadiobutton",padding=(12,5),width=0,anchor="center",focuscolor=blue,focusthickness=1,
                    borderwidth=1,relief="raised",lightcolor=white,darkcolor=white,bordercolor=border,background=white)
    style.map("Choice.TRadiobutton",background=[("selected",tint),("active",page)],foreground=[("selected",blue)],bordercolor=[("selected",blue)])
    return tint, ink, blue


def adapter_aliases():
    """Map IPv4 addresses to Windows interface names without starting a shell."""
    if os.name != "nt":
        return {}
    import ctypes
    from ctypes import wintypes

    class AddressRow(ctypes.Structure):
        _fields_ = [(name,wintypes.DWORD) for name in ("addr","index","mask","broadcast","reassembly")]
        _fields_ += [("reserved",wintypes.WORD),("kind",wintypes.WORD)]

    api=ctypes.windll.iphlpapi
    size=wintypes.ULONG()
    if api.GetIpAddrTable(None,ctypes.byref(size),False)!=122 or size.value<4:
        return {}
    data=ctypes.create_string_buffer(size.value)
    if api.GetIpAddrTable(data,ctypes.byref(size),False):
        return {}
    count=wintypes.DWORD.from_buffer(data).value
    if 4+count*ctypes.sizeof(AddressRow)>size.value:
        return {}
    names={}
    for row in (AddressRow*count).from_buffer(data,4):
        luid=ctypes.c_ulonglong()
        name=ctypes.create_unicode_buffer(257)
        if (not api.ConvertInterfaceIndexToLuid(row.index,ctypes.byref(luid)) and
                not api.ConvertInterfaceLuidToAlias(ctypes.byref(luid),name,len(name))):
            names[socket.inet_ntoa(row.addr.to_bytes(4,"little"))]=name.value
    return names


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
            if record.get("status") == "pending" and updater.matches_install(record):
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
    updater.desktop_busy = lambda: busy or (service.running and maintenance.has_active_job(service.lib)) or service.views_busy()
    exiting = False
    commands = queue.SimpleQueue()
    restore_result = queue.SimpleQueue()
    native_job = {}
    last_open = 0.0
    last_open_url = ""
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

    updates_page = None

    def install_handoff(version):
        from .desktop_update_window import show_update_window
        show_update_window(win,updater,service,preference,install_version=version)

    def switch_page(page):
        nonlocal active_page, updates_page
        active_page = page
        if page=="updates" and updates_page is None:
            from .desktop_update_panel import UpdatePanel
            updates_page=UpdatePanel(window,updater,preference,install_handoff)
            updates_page.grid(row=1,column=1,sticky="nsew")
        for name,section in (("library",library),("network",network),("updates",updates_page)):
            if section is not None:
                if name==page: section.grid()
                else: section.grid_remove()
        for button,name in ((library_tab,"library"),(network_tab,"network"),(update_tab,"updates")):
            button.configure(style="CurrentTab.TButton" if page==name else "Tab.TButton")
        if page=="updates":
            updates_page.refresh()
        elif page=="network":
            refresh_adapters()
        changed()

    library_tab = ttk.Button(rail, text="资料库列表", image=icons["library"], compound="left", command=lambda: switch_page("library"))
    network_tab = ttk.Button(rail, text="网络访问", image=icons["network"],compound="left", command=lambda: switch_page("network"))
    update_tab = ttk.Button(rail,text="软件更新",image=icons["update"],compound="left",style="Tab.TButton",command=lambda:switch_page("updates"))
    for idx,nav in enumerate((library_tab,network_tab,update_tab)):
        nav.grid(row=idx,column=0,sticky="ew",pady=2)
    language_bar=ttk.Frame(brand)
    language_bar.pack(side="right")
    language_buttons={}
    for label,value in (("中文","zh-CN"),("English","en")):
        button=ttk.Button(language_bar,text=label,style="Lang.TButton",command=lambda lang=value:choose_language(lang))
        button.pack(side="left")
        language_buttons[value]=button

    page_padding = (15, 8) if compact else (21, 12)
    library = ttk.Frame(window, style="Page.TFrame", padding=page_padding)
    network = ttk.Frame(window, style="Page.TFrame", padding=page_padding)
    for page in (library, network):
        page.grid(row=1, column=1, sticky="nsew")
        page.columnconfigure(0, weight=1)

    library.rowconfigure(3, weight=1)
    heading = ttk.Frame(library)
    heading.grid(row=0,column=0,sticky="ew",pady=(0,8))
    ttk.Label(heading,text="资料库工作台",style="Title.TLabel").pack(side="left")
    switch_button = ttk.Button(heading,text="打开其他目录…",command=lambda: choose())
    switch_button.pack(side="right")

    hero=ttk.Frame(library,style="Hero.TFrame",padding=(12,7))
    hero.grid(row=1,column=0,sticky="ew",pady=(0,8))
    hero.columnconfigure(0,weight=1)
    badge=ttk.Label(hero,textvariable=status,style="Status.TLabel")
    badge.grid(row=0,column=0,sticky="w")
    name_label=ttk.Label(hero,textvariable=current_name,style="ActiveName.TLabel",anchor="w",width=1)
    name_label.grid(row=1,column=0,sticky="ew")
    open_button=ttk.Button(hero,text="打开览库",style="Primary.TButton",command=lambda: browse())
    open_button.grid(row=0,column=1,rowspan=2,sticky="e",padx=(8,0))
    path_label=ttk.Label(hero,textvariable=current_path,style="HeroMeta.TLabel",anchor="w",width=1)
    path_label.grid(row=2,column=0,columnspan=2,sticky="ew")
    path_label.bind("<Configure>",lambda e:path_label.configure(wraplength=max(160,e.width-4)))
    name_label.bind("<Configure>",lambda e:name_label.configure(wraplength=max(140,e.width-4)))
    info=ttk.Frame(hero,style="Hero.TFrame")
    info.grid(row=3,column=0,columnspan=2,sticky="ew",pady=(2,0))
    info.columnconfigure(1,weight=1)
    ttk.Label(info,textvariable=address_label,style="HeroMeta.TLabel").grid(row=0,column=0,sticky="w",padx=(0,7))
    url_entry=Entry(info,textvariable=address,width=14,state="readonly",font=("Segoe UI",-13),
                    foreground=ink,readonlybackground="#F2F6FF",borderwidth=0,highlightthickness=0)
    url_entry.grid(row=0,column=1,sticky="ew")
    copy_button=ttk.Button(info,text="复制访问地址",style="HeroLink.TButton",command=lambda: copy_address())
    copy_button.grid(row=0,column=2,sticky="e")
    listing_head=ttk.Frame(library)
    listing_head.grid(row=2,column=0,sticky="ew",pady=(2,3))
    ttk.Label(listing_head,text="其他资料库",style="PanelTitle.TLabel").pack(side="left")
    library_count=StringVar()
    ttk.Label(listing_head,textvariable=library_count,style="Quiet.TLabel").pack(side="right",padx=6)
    library_list=dialogs.LibraryList(library,icons["folder"],lambda r:open_record(r),tr)
    library_list.grid(row=3,column=0,sticky="nsew")
    history_buttons=library_list.buttons

    actions=ttk.Frame(library)
    actions.grid(row=4,column=0,sticky="ew",pady=(9,3))
    buttons=[]
    for col,(label,icon,callback) in enumerate((("新建资料库","new",lambda:create_task(False)),
                                               ("从备份恢复","restore",lambda:create_task(True)))):
        item=ttk.Button(actions,text=label,image=icons[icon],compound="left",command=callback)
        item.grid(row=0,column=col,sticky="w",padx=(0,7))
        buttons.append(item)
    tools_row=ttk.Frame(library)
    tools_row.grid(row=5,column=0,sticky="w",pady=(3,0))
    def open_setting(fragment):
        if service.running:
            try:
                if not webbrowser.open(service.server.admin_url+"library-ui/access.html#"+fragment):
                    raise OSError("无法打开系统默认浏览器。")
            except OSError as exc:
                changed(str(exc))
    admin_buttons=[]
    for label,icon,fragment in (("访问密钥","key","keys"),("管理主账号","account","account"),("文件存储","storage","storage")):
        btn=ttk.Button(tools_row,text=label,image=icons[icon],compound="left",style="Utility.TButton",command=lambda f=fragment:open_setting(f))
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

    ttk.Label(network,text="网络访问",style="Title.TLabel").grid(row=0,column=0,sticky="w",pady=(0,9))
    live=ttk.Frame(network,style="Hero.TFrame",padding=(12,8))
    live.grid(row=1,column=0,sticky="ew",pady=(0,8))
    live.columnconfigure(0,weight=1)
    ttk.Label(live,text="当前生效",style="HeroMeta.TLabel").grid(row=0,column=0,sticky="w")
    ttk.Label(live,textvariable=status,style="Running.TLabel").grid(row=0,column=1,sticky="e")
    ttk.Label(live,textvariable=address,style="NetworkURL.TLabel").grid(row=1,column=0,sticky="w")

    live_guest=ttk.Label(live,textvariable=guest_summary,style="HeroMeta.TLabel")
    live_guest.grid(row=1,column=1,sticky="e")

    edit=ttk.Frame(network)
    edit.grid(row=2,column=0,sticky="ew")
    edit.columnconfigure(0,weight=1)
    def segment(parent,row,title,variable,items):
        ttk.Label(parent,text=title,style="PanelTitle.TLabel").grid(row=row,column=0,sticky="w",pady=(5,3))
        choices=ttk.Frame(parent)
        choices.grid(row=row+1,column=0,sticky="w")
        result=[]
        for i,(label,value) in enumerate(items):
            item=ttk.Radiobutton(choices,text=label,variable=variable,value=value,style="Choice.TRadiobutton",command=lambda:changed())
            item.grid(row=0,column=i,sticky="ew",padx=(0,4))
            result.append(item)
        return result
    access_modes=segment(edit,0,"访问范围",mode,(("仅本机",False),("局域网共享",True)))
    shared_box=access_modes[1]
    lan_settings=ttk.Frame(edit)
    lan_settings.grid(row=2,column=0,sticky="ew")
    lan_settings.columnconfigure(0,weight=1)
    guest_modes=segment(lan_settings,0,"访客权限",browse_lan,(("需要密钥",False),("免密只读",True)))
    adapter_head=ttk.Frame(lan_settings)
    adapter_head.grid(row=2,column=0,sticky="ew",pady=(7,2))
    ttk.Label(adapter_head,text="网卡地址",style="PanelTitle.TLabel").pack(side="left")
    refresh_button=ttk.Button(adapter_head,text="刷新",style="Row.TButton",command=lambda:refresh_adapters())
    refresh_button.pack(side="right")
    adapter_box=ttk.Frame(lan_settings)
    adapter_box.grid(row=3,column=0,sticky="ew")
    adapter_box.columnconfigure(0,weight=1)
    adapter_list=ttk.Treeview(adapter_box,show="tree",selectmode="browse",height=2,style="Adapter.Treeview")
    adapter_list.column("#0",width=180,minwidth=80,stretch=True)
    adapter_list.grid(row=0,column=0,sticky="ew")
    adapter_scroll=ttk.Scrollbar(adapter_box,orient="vertical",command=adapter_list.yview,takefocus=False)
    adapter_list.configure(yscrollcommand=adapter_scroll.set)
    adapter_scroll.grid(row=0,column=1,sticky="ns")
    empty_adapter=ttk.Label(adapter_box,text="尚无可用的局域网地址，请连接网络后重新选择。",style="Muted.TLabel",wraplength=390)
    adapter_names=adapter_aliases()
    def render_adapters():
        existing=adapter_list.get_children()
        if tuple(ips)!=existing:
            adapter_list.delete(*existing)
            for ip in ips:
                adapter_list.insert("","end",iid=ip)
        for ip in ips:
            alias=adapter_names.get(ip)
            name=f"{alias}   {ip}" if alias else ip
            adapter_list.item(ip,text=("●   " if ip==adapter.get() else "○   ")+name)
        adapter_list.configure(height=min(3,max(1,len(ips))))
        if ips:
            empty_adapter.grid_remove()
            adapter_list.grid()
        else:
            adapter_list.grid_remove()
            empty_adapter.grid(row=0,column=0,sticky="w")
        if len(ips)>3: adapter_scroll.grid()
        else: adapter_scroll.grid_remove()
        if adapter.get() in ips:
            key=adapter.get()
            if adapter_list.selection()!=(key,):
                adapter_list.selection_set(key)
                adapter_list.focus(key)
                adapter_list.see(key)
        elif adapter_list.selection():
            adapter_list.selection_remove(*adapter_list.selection())

    def refresh_adapters():
        ips[:]=lan_ips()
        adapter_names.clear()
        adapter_names.update(adapter_aliases())
        if adapter.get() not in ips:
            adapter.set(next(iter(ips),""))
        render_adapters()
        changed()

    def pick_adapter(_event):
        selection=adapter_list.selection()
        if selection and selection[0]!=adapter.get():
            adapter.set(selection[0])
            render_adapters()
            changed()
    adapter_list.bind("<<TreeviewSelect>>",pick_adapter)
    port_row=ttk.Frame(edit)
    port_row.grid(row=3,column=0,sticky="ew",pady=(8,0))
    ttk.Label(port_row,text="端口").pack(side="left",padx=(0,8))
    port_entry=ttk.Entry(port_row,textvariable=port_draft,width=8)
    port_entry.pack(side="left")
    port_entry.bind("<FocusOut>",lambda _:port_entry.selection_clear())
    effect_label=ttk.Label(edit,textvariable=network_effect,style="Quiet.TLabel",wraplength=475)
    effect_label.grid(row=4,column=0,sticky="w",pady=(4,0))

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
            if isinstance(widget, (ttk.Label, ttk.Button, ttk.Radiobutton)) and not widget.cget("textvariable"):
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
        for language,button in language_buttons.items():
            button.configure(style="LanguageOn.TButton" if language==displayed_language else "Lang.TButton")
        if active_page=="updates" and updates_page is not None:
            updates_page.refresh()
        win.title(tr("览库 · 设置"))
        for widget, source in static_labels:
            widget.configure(text=tr(source))
        version_label.configure(text=tr("版本 {version}", version=__version__) + ("\n" + tr("开发版") if DEVELOPMENT_CHECKOUT else ""))
        refresh_history()
        sync_status()
        changed(feedback_source or None)
        fit_content()

    def choose_language(language):
        try:
            preference.set(language)
        except OSError as exc:
            messagebox.showerror(tr("设置未应用"), tr(str(exc)), parent=win)
            return
        repaint_language()


    def copy_address():
        if service.running:
            win.clipboard_clear()
            win.clipboard_append(service.url)
            changed("已复制访问地址")

    def show(page=None):
        if native.available:
            try:
                native.show(page)
                return
            except OSError:
                update_log.exception("Could not open the Windows settings window")
        if page == "updates":
            switch_page("updates")
        elif page == "libraries":
            switch_page("library")
        win.deiconify(); win.lift(); win.focus_force()

    def browse():
        nonlocal last_open,last_open_url
        if not service.running:
            show(); return
        if last_open_url==service.server.admin_url and time.monotonic() - last_open < .5:
            return
        last_open = time.monotonic()
        try:
            url = service.server.admin_url
            last_open_url=url
            if not webbrowser.open(url):
                raise OSError("系统未能启动默认浏览器。")
            service.note_opened()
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
        return active_page=="network" and (listener_changed() or guest_changed())

    feedback_source = ""

    def changed(message=None):
        nonlocal feedback_source
        pending = dirty()
        for control in (*access_modes,*guest_modes,port_entry,refresh_button):
            control.state(["disabled"] if busy else ["!disabled"])
        if mode.get():
            lan_settings.grid()
        else:
            lan_settings.grid_remove()
        if busy: adapter_list.state(["disabled"])
        else: adapter_list.state(["!disabled"])
        for btn in buttons:
            btn.state(["disabled"] if busy else ["!disabled"])
        for btn in [switch_button,*history_buttons]:
            btn.state(["disabled"] if busy else ["!disabled"])
        if listener_changed():
            effect = "应用后重新连接当前资料库，访问地址可能改变。"
        elif guest_changed():
            effect = "访客权限将立即生效，连接地址保持不变。"
        else:
            effect = ""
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
        if network_effect.get(): effect_label.grid()
        else: effect_label.grid_remove()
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
            feedback_source = service.bookmark_error or ""
        else:
            feedback_source = "尚未打开资料库"
        feedback.set(tr(feedback_source))
        if active_page=="updates" or (not pending and not feedback_source):
            footer.grid_remove()
        else:
            footer.grid()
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
            current_name.set(dialogs.library_title(dict(service.identity,root=str(service.lib.root))))
            current_path.set(str(service.lib.root))
            guest_summary.set(tr("免密只读" if service.lan_browse else "需要密钥") if service.shared else "")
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
            render_adapters()
        changed(message)

    def discard():
        reset(scope=active_page)
        (shared_box if active_page == "network" else switch_button).focus_set()

    def refresh_history():
        records=known_libraries.entries(home)
        active_path=service.lib.root if service.running else None
        others=[row for row in records if not row.get("root") or Path(row["root"])!=active_path]
        library_count.set(tr("{count} 个资料库",count=len(others)))
        library_list.render(others)

    def activate_selected(path, expected, *, launch=False):
        nonlocal draft_root, draft_kind, draft_identity
        try:
            selected=Path(path).resolve()
            identity=check_remembered(selected,expected)
            draft_root,draft_identity,draft_kind=selected,identity,"existing"
            switch_page("library")
            if commit():
                if launch:
                    browse()
            else:
                reset(feedback_source,"library")
        except (OSError, ValueError, sqlite3.Error) as exc:
            messagebox.showerror(tr("无法选择资料库"),str(path)+"\n"+tr(str(exc)),parent=win)

    def choose(expected=None):
        if busy:return
        selected=dialogs.filedialog.askdirectory(title=tr("选择已有资料库（含 library.sqlite3）"),mustexist=True,parent=win)
        if selected:
            activate_selected(selected,expected or {},launch=True)

    def open_record(record):
        if busy:return
        if dialogs.absent_drive(record.get("root")):
            changed("请连接保存此资料库的磁盘，再点击打开。")
        elif record.get("root"):
            activate_selected(record["root"],record,launch=True)
        else:
            choose(record)

    def create_task(restoring):
        if busy:return
        dialogs.library_form(win,tr,restoring,service.lib.root.parent if service.running else home,prepare_library)

    def prepare_library(restoring,archive,dest):
        nonlocal busy
        if updater.state in ("installing","restarting"):
            changed("更新完成后可应用设置。")
            return False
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
                try: known_libraries.remember(home,dest,identity,opened=False,reinstate=True)
                except (OSError,sqlite3.Error) as exc: warning=str(exc)
                restore_result.put((dest,identity,restoring,None,warning))
            except Exception as exc:
                restore_result.put((dest,{},restoring,str(exc),None))
        threading.Thread(target=worker,daemon=True).start()
        return True

    def apply_settings(path, identity, *, network, shared=False, host="127.0.0.1", lan_browse=False, port=None):
        if busy:
            raise Problem("请等待当前操作完成，再应用更改。", 409)
        if updater.state in ("installing", "restarting"):
            raise Problem("更新完成后可应用设置。", 409)
        active_port = int(service.server.effective_port) if service.running else 8786
        if not network:
            saved = known_libraries.network_settings(home, path)
            shared = bool(saved.get("shared") and saved.get("bind") in lan_ips())
            host = saved["bind"] if shared else "127.0.0.1"
            port = saved.get("port", 8786)
            lan_browse = saved.get("lan_browse", False)
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError("请输入 1 至 65535 之间的端口。")
        if network and shared and host not in lan_ips():
            raise ValueError("当前网卡没有这个 IPv4 地址。请重新选择监听地址。")
        if service.running and (not network or (shared, host, port) != (service.shared, service.host, active_port)):
            if updater.network_busy() or updater.active:
                raise Problem("请等待当前传输完成，再应用更改。", 409)
            with service.lib.connect() as db:
                if db.execute("SELECT 1 FROM maintenance_jobs WHERE state IN ('running','pausing') LIMIT 1").fetchone():
                    raise Problem("当前有存储作业，请在作业完成后应用。", 409)
        check_remembered(path, identity)
        service.activate(path, shared, host, lan_browse=lan_browse, preferred_port=port,
                         user_opened=not network, strict_port=network and port != active_port)
        sync_status()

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
            apply_settings(path, service.identity if network_page else draft_identity, network=network_page,
                           shared=shared, host=host, lan_browse=lan_browse,
                           port=int(port_draft.get()) if network_page else None)
            # A network draft belongs to the library on which it was prepared.
            reset("更改已应用", "network" if network_page else "all")
            (shared_box if network_page else open_button).focus_set()
            return True
        except Exception as exc:
            sync_status(); changed("应用失败，当前设置见上方运行状态。")
            messagebox.showerror(tr("设置未应用"), tr(str(exc)), parent=win)

    def native_interfaces():
        aliases = adapter_aliases()
        return [{"name": aliases.get(ip, ""), "address": ip} for ip in lan_ips()]

    def native_open(request):
        raw_path = request.get("path")
        if not isinstance(raw_path, str) or not Path(raw_path).is_absolute():
            raise ValueError("请选择资料库的完整路径。")
        path = Path(raw_path).resolve()
        expected = known_libraries.at_path(home, path) or {}
        expected_id = request.get("instance_id")
        if expected_id and expected.get("instance_id") != expected_id:
            expected = {"instance_id": expected_id}
        apply_settings(path, expected, network=False)
        reset(scope="all")
        return workspace.snapshot()

    def native_network(request):
        lib = workspace.require_library(request)
        shared, guest, host = request.get("shared"), request.get("lan_browse"), request.get("host")
        if type(shared) is not bool or type(guest) is not bool or not isinstance(host, str):
            raise ValueError("网络设置无效。")
        apply_settings(lib.root, service.identity, network=True, shared=shared, lan_browse=guest,
                       host=host if shared else "127.0.0.1", port=request.get("port"))
        reset(scope="network")
        return workspace.snapshot()

    def native_language(request):
        preference.set(request.get("language"))
        repaint_language()
        return workspace.snapshot()

    def native_browse(request):
        workspace.require_library(request)
        if not webbrowser.open(service.server.admin_url):
            raise OSError("系统未能启动默认浏览器。")
        service.note_opened()

    def browse_directory(request):
        url = service.open_local_view(request.get("key"))
        if not webbrowser.open(url + "#/?scope=directory"):
            raise OSError("系统未能启动默认浏览器。")
        return {}

    def register_directory(request):
        path = Path(request.get("path", ""))
        if not path.is_absolute():
            raise ValueError("请选择资料库的完整路径。")
        saved = known_libraries.at_path(home, path) or {}
        expected = request.get("instance_id") or saved.get("instance_id")
        identity = check_remembered(path, {"instance_id": expected})
        if not identity.get("instance_id"):
            from .library import Library
            with Library(path).connect() as db:
                identity = dict(db.execute("SELECT name,library_id,instance_id FROM library_identity").fetchone())
        known_libraries.remember(home, path, identity, opened=False, reinstate=True, replaces=request.get("previous_path"))
        if not service.running:
            native_open({"path": str(path), "instance_id": identity["instance_id"]})
        return {}

    def native_library_task(request, restoring):
        if busy:
            raise Problem("请等待当前操作完成，再应用更改。", 409)
        if updater.state in ("installing", "restarting"):
            raise Problem("更新完成后可应用设置。", 409)
        parent, archive = request.get("parent"), request.get("archive", "")
        if not isinstance(parent, str) or not isinstance(archive, str):
            raise ValueError("请选择已存在的存放目录。")
        source, dest = dialogs.library_paths(request.get("name"), parent, archive if restoring else None)
        if not prepare_library(restoring, source, dest):
            raise Problem("更新完成后可应用设置。", 409)
        native_job.clear()
        native_job["state"] = "working"
        return dict(native_job)

    def native_update(request):
        action = request.get("action")
        if action == "check":
            updater.check()
        elif action == "download":
            updater.prepare_package(request.get("version"), request.get("digest"))
        elif action == "install":
            workspace.require_library(request)
            live = updater.status()
            version = request.get("version")
            if live["state"] != "available" or not live["package_ready"] or version != live["latest"]:
                raise ValueError("版本状态已变化，请重新检查更新。")
            updater.validate_target(version, request.get("digest"))
            install_handoff(version)
        elif action == "recover":
            if updater.status()["recovery"]:
                open_updates()
        elif action != "status":
            raise ValueError("未知的桌面操作。")
        state = updater.status()
        state["message"] = tr(state["message"])
        if len(state["notes"]) > 64000:
            state["notes"] = state["notes"][:64000]
        return state

    workspace = DesktopWorkspace(service, preference, native_interfaces, {
        "open-library": native_open, "network": native_network, "language": native_language,
        "open-browser": native_browse, "update": native_update,
        "browse-directory": browse_directory, "register-directory": register_directory,
        "forget-directory": lambda request: service.forget_directory(request.get("key")),
        "create-library": lambda request: native_library_task(request, False),
        "restore-library": lambda request: native_library_task(request, True),
        "library-job": lambda _: dict(native_job),
    }, notice=feedback.get)
    native = NativeSettings(workspace)

    def close():
        nonlocal exiting
        if updater.state == "installing":
            show(); messagebox.showinfo(tr("正在更新"), tr("更新完成后服务会自动重启。"), parent=win); return
        if busy:
            show(); messagebox.showinfo(tr("正在恢复备份"), tr("恢复完成后即可退出。"), parent=win); return
        if (service.running and maintenance.has_active_job(service.lib)) or service.views_busy():
            show()
            messagebox.showinfo(tr("资料库与存储"), tr("请等待存储作业完成，或先暂停作业。"), parent=win)
            return
        exiting = True
        native.close(); service.close(); win.destroy()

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
        native.drain()
        if displayed_language != preference.language:
            repaint_language()
        if busy and not restore_result.empty():
            dest, identity, restoring, error, warning = restore_result.get()
            busy = False
            if native_job.get("state") == "working":
                native_job.update(state="failed" if error else "complete", path=str(dest),
                                  error=tr(error) if error else "", warning=tr(warning) if warning else "")
                reset(scope="library")
            elif error:
                changed("恢复失败" if restoring else "创建失败"); show(); messagebox.showerror(tr("无法恢复备份" if restoring else "创建失败"), tr(error), parent=win)
            else:
                reset("恢复副本已准备好，可以打开。" if restoring else "已创建空资料库","library")
                show()
                dialogs.show_result(win,tr,restoring,dest,identity["name"],service.identity.get("name","") if service.running else "",
                                    lambda:activate_selected(dest,identity,launch=True),warning)
        while not commands.empty() and not exiting:
            action = commands.get()
            if action == OPEN:browse()
            elif action == MANAGE:show()
            elif action == "libraries":show("libraries")
            elif action == COPY:copy_address()
            elif action == CHECK:show("updates")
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
        updater.open_settings = lambda: commands.put("libraries")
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
                service.retry_update(record)
                sync_status()
                return

            initial, settings = load_startup_target()
            if retry:
                check_remembered(initial, settings)
            current_ips = lan_ips()
            ips[:] = current_ips
            render_adapters()
            shared = bool(settings.get("shared")) and settings.get("bind") in ips
            offline = bool(settings.get("shared")) and not shared
            port = settings.get("port", 8786)
            if type(port) != int or not 1 <= port <= 65535:
                port = 8786
            service.activate(initial, shared, settings["bind"] if shared else "127.0.0.1",
                             remember=not offline, user_opened=False, preferred_port=port,
                             lan_browse=settings.get("lan_browse", True) is True, strict_port=retry)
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
        native.close()
        updater.stop.set()
        if tray:tray.close()

