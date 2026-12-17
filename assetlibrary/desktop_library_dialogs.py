"""Native, cancellable library tasks used from the desktop workspace."""

from pathlib import Path, PureWindowsPath
from tkinter import Canvas, StringVar, Toplevel, filedialog, ttk


def _window(parent, title):
    win = Toplevel(parent)
    win.withdraw()
    win.title(title)
    win.transient(parent)
    win.columnconfigure(0, weight=1)
    density = float(parent.tk.call("tk", "scaling")) / (96 / 72)
    width = min(parent.winfo_screenwidth() - 24, round(475 * min(density, 1.25)))
    body = ttk.Frame(win, padding=(18, 14))
    body.grid(row=0, column=0, sticky="nsew")
    body.columnconfigure(0, weight=1)
    footer = ttk.Frame(win, style="Shell.TFrame", padding=(13, 9))
    footer.grid(row=1, column=0, sticky="ew")
    win.bind("<Escape>", lambda _event: win.destroy())

    def present(focus):
        win.update_idletasks()
        height = win.winfo_reqheight()
        x = max(
            0,
            min(
                parent.winfo_rootx() + (parent.winfo_width() - width) // 2,
                parent.winfo_screenwidth() - width,
            ),
        )
        y = max(
            0,
            min(
                parent.winfo_rooty() + (parent.winfo_height() - height) // 2,
                parent.winfo_screenheight() - height - 44,
            ),
        )
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.minsize(min(width, 340), height)
        win.deiconify()
        win.grab_set()
        focus.focus_set()

    return win, body, footer, present


def absent_drive(root):
    """Check the Windows mounted drive mask without touching the drive or waiting on UNC paths."""
    from os import name as os_name

    if os_name != "nt" or not root:
        return False
    drive = PureWindowsPath(root).drive.upper()
    if len(drive) != 2 or not "A" <= drive[0] <= "Z" or drive[1] != ":":
        return False
    from ctypes import windll

    mask = windll.kernel32.GetLogicalDrives()
    return bool(mask and not mask & (1 << (ord(drive[0]) - ord("A"))))


def library_title(record):
    """Display recorded project context, or distinguish a generic folder by its parent."""
    from .known_libraries import display_name
    name = display_name(record.get("name"), record.get("root")) or record.get("library_id") or "—"
    project = record.get("project_name") or record.get("project")
    if not project and record.get("root"):
        path = Path(record["root"])
        project = path.parent.name
    return f"{project} / {name}" if project and project != name else name


class LibraryList(ttk.Frame):
    """A keyboard-accessible list whose scroll area is independent of the settings shell."""

    def __init__(self, parent, icon, open_record, tr):
        super().__init__(parent)
        self.icon = icon
        self.open_record = open_record
        self.tr = tr
        self.buttons = []
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.canvas = Canvas(
            self,
            height=100,
            width=1,
            highlightthickness=0,
            background="white",
            takefocus=False,
        )
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar = ttk.Scrollbar(
            self, orient="vertical", command=self.canvas.yview, takefocus=False
        )
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.rows = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window(0, 0, anchor="nw", window=self.rows)
        self.rows.columnconfigure(0, weight=1)
        self.rows.bind(
            "<Configure>",
            lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.window, width=e.width),
        )
        self.winfo_toplevel().bind("<MouseWheel>", self._wheel, add=True)

    def _wheel(self, event):
        target = self.winfo_containing(event.x_root, event.y_root)
        while target is not None:
            if target is self:
                direction = -1 if event.delta > 0 else 1
                self.canvas.yview_scroll(
                    direction * max(1, abs(event.delta) // 120), "units"
                )
                return "break"
            target = getattr(target, "master", None)

    def _reveal(self, row):
        self.update_idletasks()
        height = self.rows.winfo_height()
        visible = self.canvas.winfo_height()
        offset = self.canvas.canvasy(0)
        top = row.winfo_y()
        bottom = top + row.winfo_height()
        if top < offset:
            self.canvas.yview_moveto(top / max(1, height))
        elif bottom > offset + visible:
            self.canvas.yview_moveto((bottom - visible) / max(1, height))

    def render(self, records):
        for child in self.rows.winfo_children():
            child.destroy()
        self.buttons.clear()
        if not records:
            ttk.Label(
                self.rows, text=self.tr("暂无其他存储库"), style="Muted.TLabel"
            ).grid(sticky="w", pady=12)
        for i, record in enumerate(records):
            row = ttk.Frame(self.rows, padding=(4, 4))
            row.grid(row=i * 2, column=0, sticky="ew")
            row.columnconfigure(0, weight=1)
            missing = not record.get("root")
            name = ttk.Label(
                row,
                text=library_title(record),
                style="ListName.TLabel",
                image=self.icon,
                compound="left",
                width=1,
                anchor="w",
            )
            name.grid(row=0, column=0, sticky="ew")
            location_text = record.get("root") or self.tr("待定位")
            if absent_drive(record.get("root")):
                location_text = self.tr("磁盘未连接") + " · " + location_text
            location = ttk.Label(
                row, text=location_text, style="Quiet.TLabel", anchor="w", width=1
            )
            location.grid(row=1, column=0, sticky="ew", padx=(18, 0))
            for text in (location, name):
                text.bind(
                    "<Configure>",
                    lambda e, w=text: w.configure(wraplength=max(90, e.width - 20)),
                )
            button = ttk.Button(
                row,
                text=self.tr("定位…" if missing else "打开"),
                style="Row.TButton",
                command=lambda r=record: self.open_record(r),
            )
            button.grid(row=0, column=1, rowspan=2, sticky="e", padx=(9, 6))
            button.bind("<FocusIn>", lambda _e, r=row: self._reveal(r))
            button.bind("<Return>", lambda _e, b=button: b.invoke())
            for key, target in (
                ("Down", i + 1),
                ("Up", i - 1),
                ("Home", 0),
                ("End", len(records) - 1),
            ):
                button.bind("<" + key + ">", lambda _e, n=target: self._focus_row(n))
            for label in (name, location):
                label.bind("<Button-1>", lambda _e, b=button: b.invoke())
            ttk.Frame(self.rows, style="ListRule.TFrame", height=1).grid(
                row=i * 2 + 1, column=0, sticky="ew"
            )
            self.buttons.append(button)
        self.canvas.yview_moveto(0)

    def _focus_row(self, index):
        self.buttons[min(max(0, index), len(self.buttons) - 1)].focus_set()
        return "break"


def library_paths(name, parent, archive=None):
    if (not isinstance(name, str) or not name or name in (".", "..") or name != name.strip(" .")
            or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in name) or PureWindowsPath(name).is_reserved()):
        raise ValueError("请使用有效的文件夹名称。")
    directory = Path(parent)
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError("请选择已存在的存放目录。")
    dest = directory / name
    if dest.exists():
        raise ValueError("同名文件或目录已存在，请换一个名称。")
    source = Path(archive) if archive is not None else None
    if source is not None and (not source.is_absolute() or not source.is_file() or source.suffix.lower() != ".zip"):
        raise ValueError("请选择由资产组工作台导出的完整 ZIP 备份。")
    return source, dest


def library_form(parent, tr, restoring, default_parent, confirm):
    title = tr("从备份恢复" if restoring else "新建存储库")
    win, body, footer, present = _window(parent, title)
    name = StringVar()
    folder = StringVar(value=str(default_parent))
    archive = StringVar()
    error = StringVar()

    def browse_zip():
        chosen = filedialog.askopenfilename(
            title=tr("选择要打开的整库 ZIP"),
            filetypes=[(tr("ZIP 备份"), "*.zip")],
            parent=win,
        )
        if chosen:
            archive.set(chosen)
            if not name.get():
                name.set(Path(chosen).stem + "-" + tr("恢复副本"))

    def browse_folder():
        chosen = filedialog.askdirectory(
            title=tr("存放目录"), mustexist=True, parent=win
        )
        if chosen:
            folder.set(chosen)

    row = 0
    if restoring:
        ttk.Label(body, text=tr("整库 ZIP 备份")).grid(row=row, column=0, sticky="w")
        row += 1
        archive_row = ttk.Frame(body)
        archive_row.grid(row=row, column=0, sticky="ew", pady=(3, 10))
        archive_row.columnconfigure(0, weight=1)
        ttk.Entry(archive_row, textvariable=archive).grid(row=0, column=0, sticky="ew")
        pick_zip = ttk.Button(archive_row, text=tr("选择备份…"), command=browse_zip)
        pick_zip.grid(row=0, column=1, padx=(6, 0))
        row += 1
    ttk.Label(body, text=tr("副本名称" if restoring else "存储库名称")).grid(
        row=row, column=0, sticky="w"
    )
    row += 1
    name_entry = ttk.Entry(body, textvariable=name)
    name_entry.grid(row=row, column=0, sticky="ew", pady=(3, 10))
    row += 1
    ttk.Label(body, text=tr("存放目录")).grid(row=row, column=0, sticky="w")
    row += 1
    location = ttk.Frame(body)
    location.grid(row=row, column=0, sticky="ew", pady=(3, 6))
    row += 1
    location.columnconfigure(0, weight=1)
    ttk.Entry(location, textvariable=folder).grid(row=0, column=0, sticky="ew")
    ttk.Button(location, text=tr("浏览…"), command=browse_folder).grid(
        row=0, column=1, padx=(6, 0)
    )
    ttk.Label(body, textvariable=error, foreground="#96372e", wraplength=390).grid(
        row=row, column=0, sticky="w"
    )

    def submit():
        try:
            source, dest = library_paths(name.get(), folder.get(), archive.get() if restoring else None)
        except (ValueError, OSError) as exc:
            error.set(tr(str(exc)))
            return
        win.destroy()
        confirm(restoring, source, dest)

    ttk.Button(
        footer,
        text=tr("恢复为独立副本" if restoring else "创建存储库"),
        command=submit,
        style="Primary.TButton",
    ).pack(side="right")
    ttk.Button(footer, text=tr("取消"), command=win.destroy).pack(side="right", padx=7)
    present(pick_zip if restoring else name_entry)


def show_result(parent, tr, restoring, path, name, current, open_created, warning=None):
    win, body, footer, present = _window(
        parent, tr("已恢复独立副本" if restoring else "存储库已创建")
    )
    ttk.Label(body, text=name, style="PanelTitle.TLabel", wraplength=400).grid(
        row=0, column=0, sticky="w"
    )
    ttk.Label(body, text=str(path), style="Muted.TLabel", wraplength=400).grid(
        row=1, column=0, sticky="w", pady=(5, 9)
    )
    ttk.Label(
        body,
        text=tr("当前仍在使用 {name}", name=current)
        if current
        else tr("尚未打开存储库"),
    ).grid(row=2, column=0, sticky="w")
    if warning:
        ttk.Label(
            body, text=tr("未能保存存储库书签，可从上方路径打开。"), wraplength=390
        ).grid(row=3, column=0, sticky="w")

    def go():
        win.destroy()
        open_created()

    ttk.Button(
        footer,
        text=tr("打开恢复副本" if restoring else "打开新存储库"),
        command=go,
        style="Primary.TButton",
    ).pack(side="right")
    stay = ttk.Button(
        footer, text=tr("留在当前库" if current else "完成"), command=win.destroy
    )
    stay.pack(side="right", padx=7)
    present(stay)
