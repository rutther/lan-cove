"""A local desktop update assistant that survives replacement of the installed executable."""

import hashlib
import http.client
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from .update_recovery import atomic_json

TASK_ID = re.compile(r"[0-9a-f]{32}")
VERSION = re.compile(r"\d{1,5}\.\d{1,5}\.\d{1,5}")
VERIFY_WAIT_SECONDS = 90
_launch_lock = threading.Lock()


def _read(path):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return value if isinstance(value, dict) else {}
    except (OSError, UnicodeError, ValueError):
        return {}


def _session_file(updater):
    install = Path(updater.base or Path(__file__).parent).resolve()
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(install)))).hexdigest()[:24]
    return updater.home / "update-assistant" / key / "session.json"


def _session_data(updater, service, preference):
    server = service.server if service.running else None
    return {
        "url": getattr(server, "admin_url", ""),
        "language": preference.language,
        "current": updater.current,
        "receipt": str(updater.receipt_path.resolve()),
        "root": str(service.lib.root) if server and service.lib else "",
        "name": service.identity.get("name", ""),
        "instance": service.identity.get("instance_id", ""),
        "status": updater.status(),
    }


def refresh_assistant_endpoint(updater, service, preference):
    path = _session_file(updater)
    if path.is_file():
        atomic_json(path, _session_data(updater, service, preference))


def consume_assistant_retry(updater):
    folder = _session_file(updater).parent
    request = folder / "retry.json"
    if not request.exists():
        return False
    data = _read(request)
    request.unlink(missing_ok=True)
    task = _read(folder / "task.json")
    record = _read(updater.receipt_path)
    return bool(
        TASK_ID.fullmatch(str(data.get("id", "")))
        and data["id"] == task.get("id") == record.get("task_id")
        and record.get("to") == updater.current
        and record.get("status") == "pending"
    )


@contextmanager
def _single_instance(folder):
    # The operating system releases this byte lock even when the assistant crashes.
    with (folder / "window.lock").open("a+b") as stream:
        if not stream.tell():
            stream.write(b"0")
            stream.flush()
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
        else:
            yield True


def _command(folder, source=None):
    if getattr(sys, "frozen", False) or source:
        # A frozen program must run outside the installation being replaced.
        source = Path(source or sys.executable)
        stat = source.stat()
        version_dir = folder / f"runtime-{stat.st_size:x}-{stat.st_mtime_ns:x}"
        version_dir.mkdir(exist_ok=True)
        helper = version_dir / ("UpdateAssistant" + source.suffix)
        if not helper.exists() or helper.stat().st_size != stat.st_size:
            with tempfile.NamedTemporaryFile(dir=version_dir, delete=False) as staging:
                tmp = Path(staging.name)
            try:
                shutil.copy2(source, tmp)
                os.replace(tmp, helper)
            finally:
                tmp.unlink(missing_ok=True)
        return [str(helper)]
    launcher = getattr(sys, "_lancove_launcher", None)
    if launcher:
        return [sys.executable, "-I", str(launcher)]
    return [sys.executable, "-m", "assetlibrary.cli"]


def show_update_window(win, updater, service, preference):
    """Launch or raise the same user's update window for this installation."""
    from tkinter import messagebox

    path = _session_file(updater)
    language = preference.language
    errors = queue.SimpleQueue()

    def notice(exc):
        title = "Software update" if language == "en" else "软件更新"
        messagebox.showerror(title, str(exc), parent=win)

    try:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        atomic_json(path, _session_data(updater, service, preference))
        atomic_json(path.parent / "show.json", {"id": uuid.uuid4().hex})
    except OSError as exc:
        notice(exc)
        return

    def launch():
        try:
            with _launch_lock:
                with _single_instance(path.parent) as available:
                    if not available:
                        return
                    command = _command(path.parent)
                subprocess.Popen(
                    [*command, "update-assistant", "--session", str(path.resolve())],
                    cwd=str(Path(__file__).resolve().parent.parent) if len(command) > 1 else str(path.parent),
                    close_fds=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"),
                )
        except OSError as exc:
            errors.put(exc)

    worker = threading.Thread(target=launch, name="Launch update assistant", daemon=True)
    worker.start()

    def finished():
        if worker.is_alive():
            win.after(120, finished)
        elif not errors.empty():
            notice(errors.get())

    win.after(120, finished)


def _request(config, action=None, **fields):
    url = urlsplit(config.get("url") or "")
    if (
        url.scheme != "http"
        or url.hostname != "127.0.0.1"
        or not url.port
        or url.username
        or url.password
        or url.path not in ("", "/")
        or url.query
        or url.fragment
    ):
        raise ConnectionError("No local management address")
    conn = http.client.HTTPConnection("127.0.0.1", url.port, timeout=8 if action == "preflight" else 3)

    headers = {"Content-Type": "application/json", "Accept": "application/json", "X-Library-Request": "1"}
    if config.get("instance"):
        headers["X-Library-Instance"] = config["instance"]
    elif action:
        raise ValueError("Library identity is unavailable")

    def exchange(method, route, data=None):
        conn.request(
            method,
            route,
            json.dumps(data) if data else None,
            headers,
        )
        response = conn.getresponse()
        raw = response.read(2 * 1024**2 + 1)
        if len(raw) > 2 * 1024**2:
            raise ValueError("Unexpected update response size")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise http.client.HTTPException("Invalid update response")
        if response.status != 200:
            raise ValueError(str(result.get("error") or f"HTTP {response.status}"))
        return result

    try:
        return (
            exchange("POST", "/api/updates", {"action": action, **fields})
            if action
            else exchange("GET", "/api/updates")
        )
    finally:
        conn.close()


def _evidence(task):
    if not TASK_ID.fullmatch(str(task.get("id", ""))) or not task.get("receipt"):
        return {}, None, None
    receipt = Path(task["receipt"])
    record = _read(receipt)
    if (
        record.get("task_id") != task["id"]
        or record.get("to") != task.get("version")
        or record.get("root") != task.get("root")
    ):
        return {}, None, None
    folder = Path(record.get("checkpoint", ""))
    if folder.parent.resolve() != (receipt.parent / "updates").resolve():
        return {}, None, None
    try:
        with (folder / "installer-result.txt").open("rb") as stream:
            raw = stream.read(65)
            result_at = os.fstat(stream.fileno()).st_mtime
        if len(raw) > 64:
            raise ValueError
        encoding = (
            "utf-16"
            if raw.startswith((b"\xff\xfe", b"\xfe\xff"))
            else ("utf-16-le" if b"\x00" in raw else "ascii")
        )
        code = int(raw.decode(encoding).strip())
    except (OSError, UnicodeError, ValueError):
        code, result_at = None, None
    return record, code, result_at


def _view(status, preflight, task, record, code, online, now=None, *, result_at=None):
    state = status.get("state", "idle")
    if task:
        if record.get("status") == "verified":
            return "verified"
        if code == 3010:
            return "reboot"
        if code is not None and code != 0:
            return "failed"
        if online and status.get("recovery") and status.get("current") == task["version"]:
            return "partial"
        if code == 0:
            current_time = time.time() if now is None else now
            if result_at is not None and current_time - result_at >= VERIFY_WAIT_SECONDS:
                return "partial"
            return "verifying"
        if online and status.get("task_id") == task["id"] and state == "error":
            return "failed"
        if (now or time.time()) - task.get("started", 0) > 600 and (
            not online or state not in ("installing", "restarting")
        ):
            return "unconfirmed"
        return "progress"
    if not online:
        return "offline"
    if state == "available":
        if not status.get("installable"):
            return "manual"
        return {"ready": "ready", "blocked": "blocked", "unknown": "unknown"}.get(
            preflight.get("state"), "precheck"
        )
    if state in ("installing", "restarting"):
        return "progress"
    return {"checking": "checking", "current": "current", "error": "error"}.get(state, "idle")


# Each row names the outcome and the next action available in that outcome.
VIEWS = {
    "idle": ("检查软件更新", "Check for updates", "检查更新", "Check for updates"),
    "checking": ("正在检查正式版本", "Checking for a release", "", ""),
    "current": ("已是最新正式版", "You're up to date", "重新检查", "Check again"),
    "precheck": ("正在检查安装条件", "Checking installation requirements", "", ""),
    "ready": (
        "新版已准备就绪",
        "An update is available",
        "更新并重启当前库",
        "Update and restart this library",
    ),
    "manual": ("发现新版", "An update is available", "重新检查", "Check again"),
    "blocked": ("另一个程序正在使用览库", "Another program is using LanCove", "重新检查", "Check again"),
    "unknown": (
        "暂时无法确认占用情况",
        "Could not check which apps are using LanCove",
        "重新检查",
        "Check again",
    ),
    "verifying": ("已安装，正在核对原资料库", "Installed. Verifying your original library.", "", ""),
    "progress": ("正在更新览库", "Updating LanCove", "", ""),
    "verified": ("更新完成，原资料库已就绪", "Update complete. Your library is ready.", "完成", "Done"),
    "partial": (
        "新版已安装，原资料库尚未就绪",
        "Installed. Your original library is not ready.",
        "重试打开资料库",
        "Retry opening library",
    ),
    "failed": ("本次更新未完成", "The update did not finish", "重新检查", "Check again"),
    "reboot": (
        "安装程序要求重新启动 Windows",
        "Restart Windows to finish installing",
        "重新检查结果",
        "Check result",
    ),
    "unconfirmed": (
        "尚未收到本次安装结果",
        "No result received for this installation",
        "重新检查结果",
        "Check result",
    ),
    "offline": ("当前资料库服务未连接", "Library service is offline", "检查正式版本", "Check releases"),
    "error": ("检查更新未完成", "Could not check for updates", "重新检查", "Check again"),
}


class Assistant:
    def __init__(self, win, path):
        import tkinter as tk
        from tkinter import ttk

        self.win, self.path = win, Path(path)
        self.config = _read(path)
        self.lang = self.config.get("language")
        self.lang_override = None
        self.status = self.config.get("status") or {}
        self.task_path = self.path.with_name("task.json")
        self.task = _read(self.task_path)
        if not TASK_ID.fullmatch(str(self.task.get("id", ""))):
            self.task = {}
        self.preflight = {}
        self.record, self.code, self.result_at = {}, None, None
        self.online = bool(self.config.get("url"))
        self.busy = False
        self.pending_action = None
        self.deferred_click = None
        self.inbox = queue.SimpleQueue()
        self.show_id = _read(self.path.with_name("show.json")).get("id")
        self.error = self.offline_version = ""
        self.last_retry = None
        self.next_poll = self.next_config = 0
        self.key = None
        self.detail_open = False
        self.queued_initial_check = True
        self.view = ""
        win.geometry("646x460")
        win.minsize(530, 400)
        win.configure(background="#fafafa")
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)
        try:
            artwork = Path(__file__).parent / "static" / "tray.ico"
            if artwork.exists():
                win.iconbitmap(default=str(artwork))
        except tk.TclError:
            pass
        bar = tk.Frame(win, background="#fafafa")
        bar.grid(row=0, column=0, sticky="ew", padx=18, pady=9)
        art = Path(__file__).parent / "static" / "desktop-wordmark.png"
        self.brand = None
        if art.is_file():
            self.brand = tk.PhotoImage(file=str(art))
        self.header = tk.Label(
            bar,
            anchor="w",
            text="LAN-COVE",
            image=self.brand,
            font=("Segoe UI", 11, "bold"),
            fg="#224f85",
            bg="#fafafa",
        )
        self.header.pack(side="left")
        self.language_button = ttk.Button(bar, command=self.switch_language)
        self.language_button.pack(side="right")
        body = tk.Frame(win, bg="white", bd=0, highlightthickness=1, highlightbackground="#d5dbe2")
        body.grid(row=1, column=0, sticky="nsew", padx=18)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(2, weight=1)
        self.head = tk.Label(
            body,
            anchor="w",
            justify="left",
            font=("Segoe UI", 19, "bold"),
            fg="#192534",
            bg="white",
            takefocus=True,
        )
        self.head.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 4))
        self.meta = tk.Label(body, anchor="w", fg="#44556a", bg="white", font=("Segoe UI", 10))
        self.meta.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        reading = tk.Frame(body, bg="white")
        reading.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 14))
        reading.columnconfigure(0, weight=1)
        reading.rowconfigure(0, weight=1)
        self.copy = tk.Text(
            reading,
            wrap="word",
            borderwidth=0,
            padx=0,
            pady=4,
            cursor="arrow",
            font=("Segoe UI", 11),
            foreground="#24364b",
            background="white",
            highlightthickness=0,
            height=6,
            takefocus=True,
        )
        scroll = ttk.Scrollbar(reading, command=self.copy.yview)

        def set_scroll(first, last):
            scroll.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                scroll.grid_remove()
            elif not scroll.winfo_manager():
                scroll.grid()

        self.copy.configure(yscrollcommand=set_scroll)
        self.copy.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.copy.tag_configure("strong", font=("Segoe UI", 11, "bold"), spacing1=8, spacing3=2)
        self.copy.tag_configure(
            "notice",
            background="#fff2dc",
            foreground="#774300",
            lmargin1=8,
            lmargin2=8,
            spacing1=7,
            spacing3=7,
        )
        self.copy.tag_configure("detail", foreground="#465b70", spacing3=4)
        self.progress = ttk.Progressbar(body, maximum=100)
        self.progress.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 14))
        self.progress.grid_remove()
        self.footer = tk.Frame(win, bg="#fafafa")
        self.footer.grid(row=2, column=0, padx=18, pady=12, sticky="ew")
        self.more = ttk.Button(self.footer, command=self.toggle_details)
        self.more.pack(side="left")
        self.primary = tk.Button(
            self.footer,
            bg="#155ab2",
            fg="white",
            activebackground="#114a91",
            activeforeground="white",
            font=("Segoe UI", 10, "bold"),
            bd=0,
            padx=14,
            pady=5,
            command=self.primary_action,
        )
        self.later = tk.Button(
            self.footer,
            command=self.close,
            bg="#ffffff",
            fg="#294460",
            activebackground="#eef2f6",
            bd=1,
            relief="solid",
            padx=14,
            pady=4,
        )
        self.primary.pack(side="right", padx=(8, 0))
        self.later.pack(side="right")
        win.bind(
            "<Configure>",
            lambda e: self.head.configure(wraplength=max(320, e.width - 94)) if e.widget == win else None,
        )
        win.protocol("WM_DELETE_WINDOW", self.close)
        self.draw()
        win.after(60, self.tick)

    def t(self, zh, en):
        return en if self.lang == "en" else zh

    def switch_language(self):
        self.lang = self.lang_override = "zh-CN" if self.lang == "en" else "en"
        self.draw()

    def wake(self):
        self.win.deiconify()
        self.win.lift()
        self.head.focus_set()

    def close(self):
        if self.view == "verified" and _read(self.task_path).get("id") == self.task.get("id"):
            self.task_path.unlink(missing_ok=True)
        self.win.destroy()

    def toggle_details(self):
        self.detail_open = not self.detail_open
        self.draw()

    def submit(self, action=None):
        if self.busy:
            return
        self.busy = True
        self.pending_action = action
        config = dict(self.config)
        pending_task = dict(self.task)
        original_instance = pending_task.get("instance") or (self.record.get("identity") or {}).get(
            "instance_id"
        )
        if original_instance:
            config["instance"] = original_instance
        self.error = ""
        target = self.status.get("latest")
        self.draw()

        def work():
            task = pending_task
            try:
                extra = {}
                if action == "offline":
                    from .updates import release_info

                    result = {"release": release_info(sys.platform)["version"]}
                elif action == "retry":
                    if self.online and self.status.get("recovery"):
                        result = _request(config, "verify")
                    else:
                        atomic_json(self.path.with_name("retry.json"), {"id": task["id"]})
                        result = {}
                else:
                    if action == "install":
                        if not target or not VERSION.fullmatch(target):
                            raise ValueError("Invalid release version")
                        task = {
                            "id": uuid.uuid4().hex,
                            "version": target,
                            "root": config["root"],
                            "name": config.get("name", ""),
                            "receipt": config["receipt"],
                            "instance": config.get("instance", ""),
                            "started": time.time(),
                        }
                        atomic_json(self.task_path, task)
                        extra = {"version": target, "task_id": task["id"]}
                    result = _request(config, action, **extra)
                self.inbox.put((action, result, task, None))
            except (OSError, ValueError, KeyError, http.client.HTTPException) as exc:
                self.inbox.put((action, {}, task, exc))

        threading.Thread(target=work, daemon=True, name="Desktop update request").start()

    def primary_action(self):
        from tkinter import messagebox

        if self.busy:
            if self.pending_action is None:
                self.deferred_click = self.view
            return
        if self.view == "verified":
            self.close()
            return
        if self.view == "ready":
            question = self.t(
                "安装期间会暂时关闭「{}」。安装结束后将重新打开并核对原资料库。",
                "Installation will briefly stop {}. LanCove will reopen and verify the same library afterwards.",
            )
            if messagebox.askokcancel(
                self.win.title(),
                question.format(self.config.get("name") or self.config.get("root")),
                parent=self.win,
                default=messagebox.CANCEL,
            ):
                self.submit("install")
            return
        if self.view == "partial":
            self.submit("retry")
        elif self.view in ("unconfirmed", "reboot"):
            self.head.focus_set()
            self.submit()
        elif self.view == "offline":
            self.submit("offline")
        elif self.view in ("blocked", "unknown"):
            self.submit("preflight")
        else:
            if self.view == "failed":
                self.task_path.unlink(missing_ok=True)
                self.task = {}
                self.preflight = {}
            self.submit("check")

    def tick(self):
        now = time.monotonic()
        if now >= self.next_config:
            current = _read(self.path)
            if current:
                if current.get("url") != self.config.get("url") or current.get("instance") != self.config.get(
                    "instance"
                ):
                    self.preflight = {}
                    self.next_poll = 0
                self.config = current
                self.lang = self.lang_override or current.get("language")
            signal = _read(self.path.with_name("show.json")).get("id")
            if signal != self.show_id:
                self.show_id = signal
                self.wake()
            self.record, self.code, self.result_at = _evidence(self.task)
            self.next_config = now + 1
        if not self.inbox.empty():
            action, result, task, exc = self.inbox.get()
            self.busy = False
            if exc:
                if action not in ("offline", "retry"):
                    self.online = isinstance(exc, ValueError) and self.online
                if action:
                    self.error = str(exc)
                if action == "preflight":
                    self.preflight = {"state": "unknown"}
                if action == "install":
                    if isinstance(exc, ValueError):
                        self.task_path.unlink(missing_ok=True)
                        self.preflight = {"state": "unknown"}
                    else:
                        # The server may have accepted the request before disconnecting.
                        self.task = task
                self.next_poll = now + 3
            else:
                if action == "offline":
                    self.offline_version = result["release"]
                elif result:
                    self.online = True
                    self.status = result
                    if action == "check" or result.get("state") != "available":
                        self.preflight = {}
                    if action == "preflight":
                        self.preflight = result.get("preflight") or {"state": "unknown"}
                if action == "install":
                    self.task = task
                if action == "retry":
                    self.last_retry = now
                self.next_poll = now + 1.6
            if action:
                self.head.focus_set()
        self.draw()
        if self.deferred_click and not self.busy:
            previous, self.deferred_click = self.deferred_click, None
            if previous == self.view:
                self.primary_action()
        if not self.busy and now >= self.next_poll:
            if self.queued_initial_check and self.view in ("idle", "current") and self.config.get("url"):
                self.queued_initial_check = False
                self.submit("check")
            elif self.view == "precheck":
                self.submit("preflight")
            elif self.config.get("url"):
                self.submit()
            else:
                self.online = False
                self.next_poll = now + 2
        self.win.after(160, self.tick)

    def draw(self):
        view = _view(
            self.status,
            self.preflight,
            self.task,
            self.record,
            self.code,
            self.online,
            result_at=self.result_at,
        )
        lang = 1 if self.lang == "en" else 0
        title = VIEWS[view][lang]
        button = VIEWS[view][2 + lang]
        lines = []

        def line(text, tag=""):
            if text:
                lines.append((text, tag))

        current = self.status.get("current") or self.config.get("current", "")
        target = self.task.get("version") or self.status.get("latest")
        name = self.task.get("name") or self.config.get("name") or self.t("当前资料库", "Current library")
        path = self.task.get("root") or self.config.get("root", "")
        family = "Microsoft YaHei UI" if self.lang == "zh-CN" and os.name == "nt" else "Segoe UI"
        if getattr(self, "font_family", None) != family:
            self.font_family = family
            self.head.configure(font=(family, 17, "bold"))
            self.copy.configure(font=(family, 10))
            self.copy.tag_configure("strong", font=(family, 10, "bold"))
            self.meta.configure(font=(family, 9))
            self.primary.configure(font=(family, 10, "bold"))
            self.later.configure(font=(family, 10))
        self.language_button.configure(text=self.t("English", "简体中文"))
        self.win.title(self.t("览库 · 软件更新", "LanCove · Software update"))
        meta = (
            self.t("当前服务版本 ", "Service version ") + current
            if self.online
            else self.t("上次确认的版本 ", "Last confirmed version ") + current
        )
        if target and target != current:
            meta += "    →    " + target
        if view == "blocked":
            independent = [o for o in self.preflight.get("owners", []) if not o.get("managed")]
            names = [
                s.get("library_name")
                for o in independent
                for s in o.get("services", [])
                if s.get("library_name")
            ]
            if len(set(names)) == 1:
                title = self.t("请先退出「{}」", "Close {} before updating").format(names[0])
            if independent:
                line(
                    self.t(
                        "保存工作，在启动该服务的窗口退出，然后回来重新检查。",
                        "Save your work, exit the service from the window that started it, then check again.",
                    ),
                    "notice",
                )
            else:
                title = self.t("请等待当前操作完成", "Wait for the current operation")
                line(
                    self.t(
                        "资料库仍有操作在进行。完成后重新检查即可。",
                        "A library operation is in progress. Check again when it finishes.",
                    ),
                    "notice",
                )
        if view in ("blocked", "unknown", "ready"):
            for owner in self.preflight.get("owners", []):
                services = owner.get("services", [])
                label = (
                    self.t("当前程序托管", "Managed by this app")
                    if owner.get("managed")
                    else self.t("独立程序", "Independent program")
                )
                if services:
                    for service in services:
                        line(service.get("library_name") or owner.get("name", ""), "strong")
                        address = f"{service.get('host', '')}:{service.get('port', '')}"
                        line(label + "  ·  " + address, "detail")
                else:
                    line(owner.get("name", ""), "strong")
                    line(label + "  ·  PID " + str(owner.get("pid", "")), "detail")
        if view == "ready":
            line(name, "strong")
            line(
                self.t(
                    "即将下载并校验安装包，重启当前库并检查原来的场景和文件。",
                    "The package will be downloaded and verified. LanCove will restart this library and check its scenes and files.",
                )
            )
        elif view == "unknown":
            line(
                self.t(
                    "关闭其他正在使用览库的程序后再检查。如果仍无法确认，可以稍后更新。",
                    "Close other programs using LanCove, then check again. You can also update later.",
                )
            )
        elif view == "offline":
            line(
                self.t(
                    "可以在这里查询发布版本。要安装更新，请先在桌面设置里打开原资料库。",
                    "You can check the release here. Open the original library in desktop settings to install it.",
                )
            )
            if self.offline_version:
                line(self.t("最新正式版本  ", "Latest release  ") + self.offline_version, "strong")
        elif view == "verifying":
            line(name, "strong")
            line(
                self.t(
                    "安装程序已成功退出。正在等待原资料库服务启动并核对库身份、场景和文件。",
                    "Installation succeeded. Waiting for the original library service to start and verify its identity, scenes and files.",
                )
            )
        elif view == "partial":
            if self.last_retry is not None:
                if time.monotonic() - self.last_retry < 12:
                    line(
                        self.t(
                            "已请求重新打开原资料库，正在等待核验结果。",
                            "Requested the original library. Waiting for the verification result.",
                        ),
                        "detail",
                    )
                else:
                    line(
                        self.t(
                            "尚未核验成功。请确认桌面端正在运行，并检查原库路径。",
                            "Verification has not completed. Check that LanCove is running and the original path is accessible.",
                        ),
                        "notice",
                    )
            line(name, "strong")
            line(path, "detail")
            line(
                self.t(
                    "请检查原目录、磁盘连接和访问权限，然后重试。",
                    "Check the original folder, drive connection and access permissions, then retry.",
                )
            )
        elif view == "progress":
            phase = self.status.get("phase") if self.status.get("task_id") == self.task.get("id") else ""
            phases = {
                "downloading": ("下载并校验安装包", "Downloading and verifying the package"),
                "download": ("下载并校验安装包", "Downloading and verifying the package"),
                "waiting": ("等待传输结束", "Waiting for transfers to finish"),
                "backup": ("备份库索引和设置", "Backing up the library index and settings"),
                "checkpoint": ("备份库索引和设置", "Backing up the library index and settings"),
                "installing": ("安装程序正在处理", "Running the installer"),
                "restarting": (
                    "等待原资料库启动并核验",
                    "Waiting for the original library to restart and pass verification",
                ),
            }
            line(phases.get(phase, ("等待本次更新结果", "Waiting for this update's result"))[lang], "strong")
            line(name)
            if not self.online:
                line(
                    self.t(
                        "桌面助手仍在运行，正在读取本次安装记录。",
                        "This assistant remains open and is reading this installation's receipt.",
                    )
                )
        elif view == "failed":
            if self.code:
                line(
                    self.t("安装程序返回代码 {}。", "The installer returned code {}.").format(self.code),
                    "strong",
                )
            if self.online:
                line(
                    self.t(
                        "当前可连接的服务版本为 {}。", "The reachable service is running version {}."
                    ).format(current)
                )
        elif view == "verified":
            line(name, "strong")
            line(
                self.t(
                    "已核对原资料库、场景和文件。", "The original library, scenes and files were verified."
                )
            )
            line(path, "detail")
        elif view == "unconfirmed":
            line(
                self.t(
                    "尚无法确认程序版本和原库状态。可以稍后在此重新检查。",
                    "The installed version and library state are unconfirmed. You can check the result here again.",
                )
            )
        elif view == "manual":
            line(
                self.t(
                    "当前启动方式支持查询版本，请使用正式安装版进行更新。",
                    "This build can check releases. Use the installed application to update.",
                )
            )
        elif view == "reboot":
            line(
                self.t(
                    "保存其他工作，重新启动电脑后再检查原资料库。",
                    "Save your work, restart the computer, then check your original library.",
                )
            )
        elif view == "current":
            line(self.t("已查询正式发布渠道。", "The stable release channel was checked."))
        elif view == "checking":
            line(self.t("正在连接正式发布渠道。", "Contacting the stable release channel."))
        elif view == "precheck":
            line(self.t("检查正在使用安装文件的服务。", "Checking services using the installed executable."))
        if self.error:
            line(self.error, "detail")
        details = []
        if view in ("failed", "error", "partial", "unknown", "blocked"):
            if self.status.get("message"):
                details.append(str(self.status["message"]))
            if self.preflight.get("detail"):
                details.append(str(self.preflight["detail"]))
        if view == "blocked":
            for owner in self.preflight.get("owners", []):
                details.append(f"{owner.get('name', '')}  ·  PID {owner.get('pid', '')}")
            if self.preflight.get("code"):
                details.append(self.t("系统代码 ", "System code ") + str(self.preflight["code"]))
        if target and self.status.get("notes"):
            details.append(self.status["notes"])
        if view == "error" and details:
            line(details.pop(0), "detail")
        if self.task:
            details.append(self.t("本次操作编号  ", "Update ID  ") + self.task["id"])
        if self.detail_open:
            for text in details:
                line(text, "detail")
        total = self.status.get("total_bytes") or 0
        downloaded = self.status.get("downloaded_bytes") or 0
        key = (
            view,
            title,
            meta,
            tuple(lines),
            button,
            self.lang,
            self.detail_open,
            bool(details),
            bool(self.busy and self.pending_action),
            total,
            downloaded,
        )
        if self.key == key:
            return
        changed = self.view != view
        self.key, self.view = key, view
        self.head.configure(text=title)
        self.meta.configure(text=meta)
        scroll_position = self.copy.yview()[0]
        self.copy.configure(state="normal")
        self.copy.delete("1.0", "end")
        for text, tag in lines:
            self.copy.insert("end", text + "\n", tag)
        self.copy.configure(state="disabled")
        self.copy.yview_moveto(0 if changed else scroll_position)
        if view == "progress" and total > 0 and self.status.get("phase") == "downloading":
            self.progress.configure(value=min(100, downloaded / total * 100))
            self.progress.grid()
        else:
            self.progress.grid_remove()
        if details:
            self.more.configure(
                text=self.t("收起详情", "Hide details")
                if self.detail_open
                else self.t("查看详情", "View details")
            )
            if not self.more.winfo_manager():
                self.more.pack(side="left")
        else:
            self.more.pack_forget()
        self.later.configure(
            text=self.t("稍后更新", "Later")
            if view in ("ready", "blocked", "unknown")
            else self.t("关闭", "Close")
        )
        if view == "verified":
            self.later.pack_forget()
        elif not self.later.winfo_manager():
            self.later.pack(side="right")
        if button:
            self.primary.configure(
                text=button, state="disabled" if self.busy and self.pending_action else "normal"
            )
            if not self.primary.winfo_manager():
                options = {"before": self.later} if self.later.winfo_manager() else {}
                self.primary.pack(side="right", padx=(8, 0), **options)
        else:
            self.primary.pack_forget()
        if changed:
            self.head.focus_set()


def run_assistant(args):
    """Entry point for the copied updater executable (update-assistant --session ...)."""
    import tkinter as tk

    path = Path(args.session).resolve()
    if path.name != "session.json" or not _read(path):
        raise ValueError("Invalid update assistant session")
    with _single_instance(path.parent) as available:
        if not available:
            atomic_json(path.with_name("show.json"), {"id": uuid.uuid4().hex})
            return 0
        win = tk.Tk()
        Assistant(win, path)
        win.mainloop()
    return 0
