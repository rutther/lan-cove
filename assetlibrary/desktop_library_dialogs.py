"""Native, cancellable library tasks used from the desktop workspace."""

from pathlib import Path, PureWindowsPath
from tkinter import StringVar, Toplevel, filedialog, ttk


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


def choose_library(parent, tr, records, current, initial, activate):
    win, body, footer, present = _window(parent, tr("切换资料库"))
    ttk.Label(body, text=tr("本机资料库"), style="PanelTitle.TLabel").grid(
        row=0, column=0, sticky="w"
    )
    table = ttk.Treeview(
        body,
        columns=("name", "path"),
        show="headings",
        height=min(6, max(2, len(records))),
        selectmode="browse",
    )
    table.heading("name", text=tr("资料库名称"))
    table.heading("path", text=tr("存放目录"))
    table.column("name", width=115, minwidth=65)
    table.column("path", width=225, minwidth=120)
    table.grid(row=1, column=0, sticky="ew", pady=8)
    items = list(records)

    def redraw():
        for key in table.get_children():
            table.delete(key)
        for index, row in enumerate(items):
            table.insert("", "end", iid=str(index), values=(row["name"], row["root"]))

    redraw()

    def select_dir():
        selected = filedialog.askdirectory(
            title=tr("选择已有资料库（含 library.sqlite3）"), mustexist=True, parent=win
        )
        if not selected:
            return
        path = Path(selected).resolve()
        index = next((i for i, r in enumerate(items) if Path(r["root"]) == path), None)
        if index is None:
            items.append({"name": path.name, "root": str(path)})
            index = len(items) - 1
            redraw()
        table.selection_set(str(index))
        table.see(str(index))
        sync()

    browse = ttk.Button(body, text=tr("选择其他目录…"), command=select_dir)
    browse.grid(row=2, column=0, sticky="w")
    selected_text = StringVar()
    ttk.Label(
        body, textvariable=selected_text, wraplength=395, style="Muted.TLabel"
    ).grid(row=3, column=0, sticky="w", pady=(8, 0))

    def finish():
        if not table.selection():
            return
        row = items[int(table.selection()[0])]
        win.destroy()
        activate(row["root"], row)

    confirm = ttk.Button(
        footer, text=tr("切换到此库"), command=finish, style="Primary.TButton"
    )
    confirm.pack(side="right")
    ttk.Button(footer, text=tr("取消"), command=win.destroy).pack(side="right", padx=7)

    def sync(*_):
        selected = table.selection()
        path = Path(items[int(selected[0])]["root"]) if selected else None
        selected_text.set(str(path) if path else "")
        confirm.state(["!disabled"] if path and path != current else ["disabled"])

    table.bind("<<TreeviewSelect>>", sync)
    table.bind("<Return>", lambda _: confirm.invoke())
    default = next(
        (
            i
            for i, r in enumerate(items)
            if Path(r["root"]) == (Path(initial["root"]) if initial else current)
        ),
        None,
    )
    if default is not None:
        table.selection_set(str(default))
        table.focus(str(default))
        table.see(str(default))
    sync()
    present(table if items else browse)


def library_form(parent, tr, restoring, default_parent, confirm):
    title = tr("从备份恢复" if restoring else "新建资料库")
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
    ttk.Label(body, text=tr("副本名称" if restoring else "资料库名称")).grid(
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
        label = name.get()
        if (
            not label
            or label in (".", "..")
            or label != label.strip(" .")
            or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in label)
            or PureWindowsPath(label).is_reserved()
        ):
            error.set(tr("请使用有效的文件夹名称。"))
            name_entry.focus_set()
            return
        directory = Path(folder.get())
        if not directory.is_absolute() or not directory.is_dir():
            error.set(tr("请选择已存在的存放目录。"))
            return
        dest = directory / label
        if dest.exists():
            error.set(tr("同名文件或目录已存在，请换一个名称。"))
            return
        source = Path(archive.get()) if restoring else None
        if restoring and (not source.is_file() or source.suffix.lower() != ".zip"):
            error.set(tr("请选择由资产组工作台导出的完整 ZIP 备份。"))
            return
        win.destroy()
        confirm(restoring, source, dest)

    ttk.Button(
        footer,
        text=tr("恢复为独立副本" if restoring else "创建资料库"),
        command=submit,
        style="Primary.TButton",
    ).pack(side="right")
    ttk.Button(footer, text=tr("取消"), command=win.destroy).pack(side="right", padx=7)
    present(pick_zip if restoring else name_entry)


def show_result(parent, tr, restoring, path, name, current, open_created, warning=None):
    win, body, footer, present = _window(
        parent, tr("已恢复独立副本" if restoring else "资料库已创建")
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
        else tr("尚未打开资料库"),
    ).grid(row=2, column=0, sticky="w")
    if warning:
        ttk.Label(
            body, text=tr("未能保存资料库书签，可从上方路径打开。"), wraplength=390
        ).grid(row=3, column=0, sticky="w")

    def go():
        win.destroy()
        open_created()

    ttk.Button(
        footer,
        text=tr("打开恢复副本" if restoring else "打开新资料库"),
        command=go,
        style="Primary.TButton",
    ).pack(side="right")
    stay = ttk.Button(
        footer, text=tr("留在当前库" if current else "完成"), command=win.destroy
    )
    stay.pack(side="right", padx=7)
    present(stay)
