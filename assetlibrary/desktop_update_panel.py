"""Software updates inside desktop settings. Only an installation needs a surviving window."""
from pathlib import Path
from queue import Empty, SimpleQueue
import threading
import time
from tkinter import PhotoImage, ttk
import webbrowser


class UpdatePanel(ttk.Frame):
    def __init__(self, parent, updater, preference, install_handoff):
        super().__init__(parent, style="Page.TFrame", padding=(20, 12))
        self.updater = updater
        self.preference = preference
        self.handoff = install_handoff
        self.timer = None
        self.checking_install = None
        self.checked_install = None
        self.results = SimpleQueue()
        self.error = ""
        self.action = None
        self.last_drawn = None
        self.columnconfigure(0, weight=1)

        self.title = ttk.Label(self, style="Title.TLabel")
        self.title.grid(row=0, column=0, sticky="w", pady=(0, 14))
        card = ttk.Frame(self, style="Hero.TFrame", padding=(16, 14))
        card.grid(row=1, column=0, sticky="ew")
        card.columnconfigure(0, weight=1)
        self.logo = PhotoImage(file=str(Path(__file__).parent / "static" / "desktop-wordmark.png")).subsample(2)
        ttk.Label(card, image=self.logo, style="Hero.TLabel").grid(row=0, column=0, sticky="w")
        self.version = ttk.Label(card, style="HeroName.TLabel", anchor="w")
        self.version.grid(row=1, column=0, sticky="w", pady=(7, 0))

        status = ttk.Frame(self, padding=(0, 16))
        status.grid(row=2, column=0, sticky="ew")
        status.columnconfigure(0, weight=1)
        self.head = ttk.Label(status, style="PanelTitle.TLabel", wraplength=320)
        self.head.grid(row=0, column=0, sticky="w")
        self.button = ttk.Button(status, style="Primary.TButton", command=self._activate)
        self.button.grid(row=0, column=1, sticky="e", padx=(8, 0))
        self.detail = ttk.Label(status, style="Quiet.TLabel", justify="left", wraplength=460)
        self.detail.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.detail.bind("<Configure>", lambda event: self.detail.configure(wraplength=max(230, event.width)))
        self.progress = ttk.Progressbar(status, maximum=100)
        self.progress.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        self.progress.grid_remove()
        self.bind("<Map>", lambda _: self.refresh())
        self.bind("<Unmap>", self._stop)
        self.bind("<Destroy>", self._stop)

    def _stop(self, event):
        if event.widget is self and self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None

    def _t(self, zh, en):
        return en if self.preference.language == "en" else zh

    def _probe(self, key):
        if self.checking_install == key:
            return
        self.checking_install = key

        def inspect():
            try:
                result = self.updater.preflight()
            except (OSError, ValueError) as exc:
                result = {"state": "unknown", "detail": str(exc)}
            self.results.put((key, result))

        threading.Thread(target=inspect, name="Check installation files", daemon=True).start()

    def refresh(self):
        if not self.winfo_ismapped():
            return
        data = self.updater.status()
        if data["state"] == "idle" and not data["recovery"]:
            self.updater.check()
            data = self.updater.status()
        key = (self.updater.launch.get("root"), data.get("latest"))
        while True:
            try:
                completed, result = self.results.get_nowait()
            except Empty:
                break
            if completed == key and self.checking_install == completed:
                self.checked_install = (key, result)
                self.checking_install = None

        self._draw(data, key)
        if self.timer is None:
            self.timer = self.after(400, self._poll)

    def _poll(self):
        self.timer = None
        self.refresh()

    def _draw(self, data, key):
        t = self._t
        state = data["state"]
        latest = data.get("latest") or ""
        details = ""
        label = ""
        action = None
        percent = None
        if not data.get("package_ready"):
            self.checked_install = None
        if data["recovery"] or state in ("installing", "restarting"):
            title = t("更新正在恢复原库", "Reopening the original library") if data["recovery"] else t("正在安装更新", "Installing update")
            label, action = t("查看进度", "View progress"), "monitor"
        elif state in ("idle", "checking"):
            title = t("正在检查更新…", "Checking for updates…")
        elif state == "current":
            title = t("已是最新版本", "You're up to date")
            label, action = t("检查更新", "Check for updates"), "check"
            if data.get("checked"):
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(data["checked"]))
                details = t("上次检查  ", "Last checked  ") + when
        elif state == "downloading":
            title = t("正在下载 ", "Downloading ") + latest
            total = data.get("total_bytes") or 0
            count = data.get("downloaded_bytes") or 0
            if total:
                percent = min(100, count * 100 / total)
                details = f"{count / 1048576:.1f} / {total / 1048576:.1f} MiB   ·   {percent:.0f}%"
        elif state == "available" and not data.get("installable"):
            title = t("发现新版 ", "Version available: ") + latest
            label, action = t("查看发布页", "View release"), "release"
        elif state == "available" and not data.get("package_ready"):
            title = t("发现新版 ", "Version available: ") + latest
            label, action = t("下载更新", "Download update"), "download"
        elif state == "available" and not key[0]:
            title = t("安装包已就绪", "Ready to install")
            details = t("先打开一个资料库，安装后会回到该库。", "Open a library first. It will reopen after installation.")
        elif state == "available":
            if not self.checked_install or self.checked_install[0] != key:
                title = t("正在检查安装条件…", "Checking installation requirements…")
                self._probe(key)
            else:
                preflight = self.checked_install[1]
                if preflight["state"] == "ready":
                    title = t("可以安装 ", "Ready to install ") + latest
                    details = t("安装时会短暂关闭资料库，完成后自动打开。", "Your library will briefly close and then reopen.")
                    label, action = t("安装并重新打开", "Install and reopen"), "install"
                else:
                    title = t("安装前需要处理", "Installation needs attention")
                    owners = []
                    for owner in preflight.get("owners", ()):
                        if owner.get("managed"):
                            continue
                        for service in owner.get("services", ()):
                            owners.append(f"{service.get('library_name') or owner['name']}  {service['host']}:{service['port']}")
                        if not owner.get("services"):
                            owners.append(f"{owner.get('name', '')}  ·  PID {owner.get('pid', '')}")
                    details = (t("请先退出：", "Close first: ") + "、".join(owners)) if owners else preflight.get("detail") or t("暂时无法确认程序占用情况。", "Could not verify which programs are using the installation.")
                    label, action = t("重新检查", "Check again"), "preflight"
        else:
            retry = data.get("phase") == "downloading" and latest
            title = t("下载未完成", "Download did not finish") if retry else t("检查更新失败", "Update check failed")
            details = data.get("message", "")
            label, action = (t("重新下载", "Retry download"), "download") if retry else (t("重新检查", "Check again"), "check")
        if self.error:
            details = self.error
        view = (self.preference.language, data["current"], title, details, label, action, key, percent)
        if view == self.last_drawn:
            return
        self.last_drawn = view
        self.action = (action, key)
        self.title.configure(text=t("软件更新", "Software updates"))
        self.version.configure(text=t("当前版本  ", "Installed version  ") + data["current"])
        self.head.configure(text=title)
        self.detail.configure(text=details)
        if label:
            self.button.configure(text=label)
            self.button.grid()
        else:
            self.button.grid_remove()
        if percent is None:
            self.progress.grid_remove()
        else:
            self.progress.configure(value=percent)
            self.progress.grid()

    def _activate(self):
        if not self.action:
            return
        action, key = self.action
        self.error = ""
        try:
            if action == "check":
                self.updater.check()
            elif action == "download":
                self.updater.prepare_package(key[1])
            elif action == "preflight":
                self.checked_install = None
            elif action == "install":
                data = self.updater.status()
                if key == (self.updater.launch.get("root"), data.get("latest")) and data["package_ready"]:
                    self.handoff(key[1])
            elif action == "monitor":
                self.handoff(None)
            elif action == "release":
                webbrowser.open(self.updater.status()["source"])
        except (ValueError, OSError) as exc:
            self.error = str(exc)
        self.refresh()
