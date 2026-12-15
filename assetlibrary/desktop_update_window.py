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
INSTALL_INTENT_SECONDS = 60
LAUNCH_REQUEST = "LAN_COVE_UPDATE_WINDOW_REQUEST"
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
        and (not record.get("to_build") or record["to_build"] == getattr(updater, "build", None))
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


def _publish_show(path, config, version=None):
    request = {"id": uuid.uuid4().hex}
    for permit in path.parent.glob("install-*.json"):
        try:
            if time.time() - permit.stat().st_mtime > INSTALL_INTENT_SECONDS:
                permit.unlink(missing_ok=True)
        except OSError:
            pass
    if version:
        if not VERSION.fullmatch(version) or not all(config.get(k) for k in ("root", "instance", "url")):
            raise ValueError("Invalid installation request")
        request.update(version=version, digest=config.get("status", {}).get("latest_digest"), created=time.time(), root=config["root"],
                       instance=config["instance"], url=config["url"])
        # The helper removes this permit before the live preflight. Any replay finds it gone.
        atomic_json(path.with_name(f"install-{request['id']}.json"), request)
    atomic_json(path.with_name("show.json"), request)
    return request["id"]


def _intent_matches(request, config):
    created = request.get("created")
    return bool(
        isinstance(created, (int, float)) and 0 <= time.time() - created <= INSTALL_INTENT_SECONDS
        and TASK_ID.fullmatch(str(request.get("id", "")))
        and VERSION.fullmatch(str(request.get("version", "")))
        and all(config.get(k) and config[k] == request.get(k) for k in ("instance", "url", "root"))
    )


def _take_intent(path, request, config):
    if not TASK_ID.fullmatch(str(request.get("id", ""))) or "version" not in request:
        return None
    permit = path.with_name(f"install-{request['id']}.json")
    recorded = _read(permit)
    try:
        permit.unlink()
    except OSError:
        return None
    if recorded == request and _intent_matches(request, config):
        return request
    return None


def show_update_window(win, updater, service, preference, *, install_version=None):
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
        config = _session_data(updater, service, preference)
        atomic_json(path, config)
        request_id = _publish_show(path, config, install_version)
    except (OSError, ValueError) as exc:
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
                    env={**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1", LAUNCH_REQUEST: request_id},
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
        or (task.get("digest") and record.get("package_digest") != task["digest"])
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
    if state == "downloading":
        return "downloading"
    if state == "error" and status.get("phase") == "downloading":
        return "download_error"
    if state == "available":
        if not status.get("installable"):
            return "manual"
        if not status.get("package_ready"):
            return "download"
        return {"ready": "ready", "blocked": "blocked", "unknown": "unknown"}.get(
            preflight.get("state"), "precheck"
        )
    if state in ("installing", "restarting"):
        return "progress"
    return {"checking": "checking", "current": "current", "error": "error"}.get(state, "idle")


# Each row names the outcome and the next action available in that outcome.
VIEWS = {
    "idle": ("检查软件更新", "Check for updates", "检查更新", "Check for updates"),
    "checking": ("正在检查更新…", "Checking for updates…", "", ""),
    "current": ("已是最新版本", "You're up to date", "重新检查", "Check again"),
    "precheck": ("正在检查安装条件", "Checking installation requirements", "", ""),
    "download": ("发现可用更新", "An update is available", "下载更新", "Download update"),
    "downloading": ("正在下载安装包", "Downloading the update", "", ""),
    "download_error": ("下载或校验未完成", "Download or verification failed", "重新下载", "Retry download"),
    "ready": ("安装包已校验，可以安装", "The verified update is ready to install",
              "安装并重新打开资料库", "Install and reopen library"),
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
    def __init__(self, win, path, *, launch_request=None):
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
        shown = _read(self.path.with_name("show.json"))
        self.show_id = shown.get("id")
        self.install_intent = _take_intent(self.path, shown, self.config) if launch_request == self.show_id else None
        self.error = self.offline_version = ""
        self.last_retry = None
        self.next_poll = self.next_config = 0
        self.key = None
        self.detail_open = False
        self.queued_initial_check = True
        self.view = ""
        self.expanded = None
        win.minsize(465, 220)
        win.configure(background="#f2f5f9")
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)
        artwork = Path(__file__).parent / "static"
        try:
            win.iconbitmap(default=str(artwork / "tray.ico"))
        except tk.TclError:
            pass
        bar = tk.Frame(win, background="#f2f5f9")
        bar.grid(row=0, column=0, sticky="ew", padx=22, pady=(14, 10))
        try:
            self.brand = tk.PhotoImage(file=str(artwork / "desktop-wordmark.png")).subsample(2)
            tk.Label(bar, image=self.brand, bg="#f2f5f9").pack(side="left")
        except tk.TclError:
            tk.Label(bar, text="LAN-COVE", font=("Segoe UI", 13, "bold"), bg="#f2f5f9", fg="#233751").pack(side="left")
        tk.Frame(bar, width=1, height=18, bg="#bdc8d5").pack(side="left", padx=12)
        self.caption = tk.Label(bar, bg="#f2f5f9", fg="#53647a")
        self.caption.pack(side="left")
        languages = tk.Frame(bar, bg="#d9e1ec", padx=1, pady=1)
        languages.pack(side="right")
        self.language_buttons = {}
        for code, label in (("zh-CN", "中文"), ("en", "English")):
            button = tk.Button(languages, text=label, bd=0, relief="flat", padx=8, pady=3,
                               command=lambda value=code: self.switch_language(value))
            button.pack(side="left")
            self.language_buttons[code] = button

        body = tk.Frame(win, bg="white", highlightthickness=1, highlightbackground="#ccd6e3")
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 18))
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(4, weight=1)
        track = self.track_frame = tk.Frame(body, bg="white")
        track.grid(row=0, column=0, sticky="ew", padx=22, pady=(15, 8))
        self.track = []
        for i in range(4):
            track.grid_columnconfigure(i, weight=1, uniform="step")
            segment = tk.Frame(track, bg="#e2e8ef", height=3)
            segment.grid(row=0, column=i, sticky="ew", padx=(0, 7))
            label = tk.Label(track, bg="white", fg="#53647a", anchor="w", padx=0, pady=3)
            label.grid(row=1, column=i, sticky="ew")
            self.track.append((segment, label))
        self.track_rule = tk.Frame(body, bg="#dae1e9", height=1)
        self.track_rule.grid(row=1, column=0, sticky="ew")
        identity = tk.Frame(body, bg="white")
        identity.grid(row=2, column=0, sticky="ew", padx=22, pady=(19, 3))
        self.symbol = tk.Label(identity, width=2, font=("Segoe UI Symbol", 12, "bold"))
        self.symbol.pack(side="left", padx=(0, 8))
        self.meta = tk.Label(identity, anchor="w", fg="#53647a", bg="white")
        self.meta.pack(side="left")
        self.head = tk.Label(body, anchor="w", justify="left", fg="#233751", bg="white",
                             takefocus=True, padx=0, pady=0)
        self.head.grid(row=3, column=0, sticky="ew", padx=22, pady=(8, 7))

        reading = self.reading = tk.Frame(body, bg="white")
        reading.grid(row=4, column=0, sticky="nsew", padx=22, pady=(0, 8))
        reading.columnconfigure(0, weight=1)
        reading.rowconfigure(0, weight=1)
        self.copy = tk.Text(reading, wrap="word", borderwidth=0, padx=1, pady=2,
                            cursor="arrow", foreground="#53647a", background="white",
                            highlightthickness=0, height=4, takefocus=True)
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
        self.copy.tag_configure("intro", spacing3=11)
        self.copy.tag_configure("field", foreground="#52647a", spacing1=7, spacing3=7)
        self.copy.tag_configure("shaded", background="#f4f7fa")
        self.copy.tag_configure("value", foreground="#243751", spacing1=4, spacing3=4)
        self.copy.tag_configure("detail", foreground="#52647a", spacing1=4, spacing3=2)
        self.progress = tk.Frame(body, height=5, bg="#dfe7f4")
        self.progress_fill = tk.Frame(self.progress, bg="#214fd2")
        self.progress_fill.place(x=0, y=0, relheight=1, relwidth=0)
        self.progress.grid(row=5, column=0, sticky="ew", padx=22, pady=(0, 10))
        self.progress.grid_remove()
        tk.Frame(body, bg="#dae1e9", height=1).grid(row=6, column=0, sticky="ew")
        self.footer = tk.Frame(body, bg="#fafbfd")
        self.footer.grid(row=7, column=0, ipadx=12, ipady=4, sticky="ew")
        self.more = tk.Button(self.footer, command=self.toggle_details, relief="flat", bd=0,
                              bg="#fafbfd", fg="#415b7b", padx=8, pady=5)
        self.primary = tk.Button(self.footer, bg="#214fd2", fg="white",
                                 activebackground="#193fa5", activeforeground="white", bd=0,
                                 padx=14, pady=6, command=self.primary_action)
        self.later = tk.Button(self.footer, command=self.close, bg="#fafbfd", fg="#415b7b",
                               activebackground="#edf2fb", bd=0, padx=8, pady=6)
        self.primary.pack(side="right", padx=(5, 12), pady=5)
        self.later.pack(side="right", pady=5)
        def resize(event):
            if event.widget == win:
                self.head.configure(wraplength=max(250, event.width - 94))
        win.bind("<Configure>", resize)
        win.protocol("WM_DELETE_WINDOW", self.close)
        self.draw()
        win.after(60, self.tick)

    def t(self, zh, en):
        return en if self.lang == "en" else zh

    def switch_language(self, language):
        self.lang = self.lang_override = language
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

    def submit(self, action=None, *, intent=None):
        if self.busy:
            return
        self.busy = True
        self.pending_action = action
        config = dict(self.config)
        if intent is not None:
            config["install_intent"] = intent
        pending_task = dict(self.task)
        original_instance = pending_task.get("instance") or (self.record.get("identity") or {}).get(
            "instance_id"
        )
        if original_instance:
            if original_instance != config.get("instance") and pending_task.get("url"):
                config["url"] = pending_task["url"]
            config["instance"] = original_instance
        self.error = ""
        target = self.status.get("latest")
        digest = self.status.get("latest_digest")
        source_version = self.status.get("current") or config.get("current", "")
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
                    if action in ("download", "install"):
                        if not target or not VERSION.fullmatch(target):
                            raise ValueError("Invalid release version")
                        extra["version"] = target
                        if digest:
                            extra["digest"] = digest
                    if action == "install":
                        task = {
                            "id": uuid.uuid4().hex,
                            "version": target, "digest": digest,
                            "target_label": self.status.get("latest_label"),
                            "root": config["root"],
                            "name": config.get("name", ""),
                            "url": config.get("url", ""),
                            "from": source_version,
                            "receipt": config["receipt"],
                            "instance": config.get("instance", ""),
                            "started": time.time(),
                        }
                        atomic_json(self.task_path, task)
                        extra.update(task_id=task["id"], require_prepared=True)
                    result = _request(config, "preflight" if action == "confirm_install" else action, **extra)
                self.inbox.put((action, result, task, None, config))
            except (OSError, ValueError, KeyError, http.client.HTTPException) as exc:
                self.inbox.put((action, {}, task, exc, config))

        threading.Thread(target=work, daemon=True, name="Desktop update request").start()

    def primary_action(self):
        if self.busy:
            if self.pending_action is None:
                self.deferred_click = self.view
            return
        if self.view == "verified":
            self.close()
            return
        if self.view in ("download", "download_error"):
            self.submit("download")
            return
        if self.view == "ready":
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
                    if not self.task:
                        self.status = current.get("status") or {}
                        self.online = bool(current.get("url"))
                    self.next_poll = 0
                self.config = current
                self.lang = self.lang_override or current.get("language")
            signal = _read(self.path.with_name("show.json"))
            if signal.get("id") != self.show_id:
                self.show_id = signal.get("id")
                self.install_intent = _take_intent(self.path, signal, self.config)
                self.wake()
            self.record, self.code, self.result_at = _evidence(self.task)
            self.next_config = now + 1
        if not self.inbox.empty():
            action, result, task, exc, request_config = self.inbox.get()
            self.busy = False
            changed_library = request_config.get("instance") != self.config.get("instance")
            if changed_library and not self.task and action != "install":
                self.deferred_click = None
                self.next_poll = 0
            elif exc:
                if action not in ("offline", "retry"):
                    self.online = isinstance(exc, ValueError) and self.online
                if action:
                    self.error = str(exc)
                if action in ("preflight", "confirm_install"):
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
                    release_changed = any(result.get(k) != self.status.get(k) for k in ("latest", "latest_digest"))
                    self.status = result
                    if action in ("check", "download") or release_changed or not result.get("package_ready"):
                        self.preflight = {}
                    if action in ("preflight", "confirm_install"):
                        self.preflight = result.get("preflight") or {"state": "unknown"}
                if action == "install":
                    self.task = task
                if action == "retry":
                    self.last_retry = now
                self.next_poll = now + 1.6
            if action == "confirm_install" and not exc and not changed_library and not self.task:
                intent = request_config["install_intent"]
                live_config = _read(self.path)
                if (result.get("state") == "available" and result.get("installable") is True
                        and result.get("package_ready") is True and result.get("latest") == intent["version"]
                        and result.get("latest_digest") == intent.get("digest")
                        and self.preflight.get("state") == "ready" and _intent_matches(intent, live_config)
                        and _read(self.path.with_name("show.json")).get("id") == intent["id"]):
                    self.deferred_click = None
                    self.config = live_config
                    self.submit("install")
            if action:
                self.head.focus_set()
        self.draw()
        if not self.busy and self.install_intent:
            intent, self.install_intent = self.install_intent, None
            if _intent_matches(intent, self.config):
                finished = self.record.get("status") == "verified" or self.code not in (None, 0, 3010)
                if self.task and finished and _read(self.task_path).get("id") == self.task.get("id"):
                    self.task_path.unlink(missing_ok=True)
                    self.task, self.record, self.code, self.result_at = {}, {}, None, None
                if not self.task:
                    self.deferred_click = None
                    self.submit("confirm_install", intent=intent)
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
        t = self.t
        status = self.status
        same_instance = not self.task or self.task.get("instance") == self.config.get("instance")
        current = status.get("current") if self.online else ""
        current = current or self.task.get("from") or self.record.get("from") or (self.config.get("current") if same_instance else "") or ""
        target = self.task.get("version") or status.get("latest")
        name = self.task.get("name") or (self.config.get("name") if same_instance else "")
        path = self.task.get("root") or self.config.get("root")
        phase = status.get("phase", "")
        if self.task and status.get("task_id") != self.task.get("id"):
            phase = ""
        if self.task and self.record and not self.online and self.code is None:
            phase = "installing"
        stage = 0 if view in ("downloading", "download_error") or phase == "downloading" else None
        downloaded_ok = bool(status.get("package_ready")) or phase in ("waiting", "checkpoint", "backup", "installing", "restarting") or bool(self.record)
        if view in ("ready", "precheck", "blocked", "unknown") or phase in ("preflight", "waiting", "backup", "checkpoint"):
            stage = 1
        if phase in ("installing", "restarting") or view in ("reboot", "unconfirmed") or self.code is not None:
            stage = 2
        if view in ("partial", "verifying", "verified"):
            stage = 3
        if view == "failed" and not phase and self.code is None:
            stage = None

        family = "Microsoft YaHei UI" if self.lang != "en" and os.name == "nt" else "Segoe UI"
        if getattr(self, "font_family", None) != family:
            self.font_family = family
            self.head.configure(font=(family, 18, "bold"))
            self.copy.configure(font=(family, 10), tabs=("98p",))
            self.copy.tag_configure("value", font=(family, 10, "bold"), lmargin2="98p")
            self.meta.configure(font=(family, 9))
            for item in (self.later, self.more, self.caption):
                item.configure(font=(family, 9))
            self.primary.configure(font=(family, 10, "bold"))
        for code, control in self.language_buttons.items():
            selected = code == ("en" if self.lang == "en" else "zh-CN")
            control.configure(bg="#214fd2" if selected else "#ffffff", fg="white" if selected else "#415b7b",
                              activebackground="#e2e9f3", activeforeground="#214577", font=(family, 9))
        self.caption.configure(text=t("软件更新", "Software update"))
        self.win.title(t("览库 · 软件更新", "LAN-COVE · Software update"))

        verified = view == "verified"
        if verified and self.record.get("to"):
            current = self.record["to"]
        live_label = t("当前版本", "Current version") if self.online or verified else t("上次确认", "Last confirmed")
        if verified and self.record.get("to_build"):
            current = current + " · #" + str(self.record["to_build"])
        elif self.online:
            current = status.get("current_label") or current
        target = self.task.get("target_label") or status.get("latest_label") or target
        meta = live_label + "   " + (current or "—")
        # A development build can be ahead of the published channel.
        # Only show a version transition when the update UI has a target.
        if target and target != current and view not in ("checking", "idle", "current", "error"):
            meta += "    →    " + target
        rows = []
        def fact(label, value):
            if value:
                rows.append((label, str(value)))
        original = t("原资料库", "Original library") if self.task else t("当前资料库", "Current library")
        facts = {
            "idle": t("检查 Windows 安装版的正式更新。", "Check for a stable release for this Windows installation."),
            "manual": t("此运行方式支持查询版本。请通过管理此安装的方式更新。",
                        "This installation can check releases. Update it through the method used to install it."),
            "precheck": t("正在检查哪些程序使用这份安装文件。", "Checking which processes use this installation."),
            "download": t("只下载安装包。下载期间可以继续使用资料库，安装时间由你决定。",
                          "Download the package while you work. Choose when to install it afterwards."),
            "downloading": t("当前资料库可以继续使用。下载完成后会核验安装包。", "Your library stays available. The package will be verified after download."),
            "download_error": t("资料库可以继续使用。查看详情，解决问题后可以重新下载。", "Your library stays available. Review the details and retry the download."),
            "ready": t("安装期间会短暂关闭下方资料库。更新助手会保留，安装后会重新打开并核对原库。",
                       "Installation will briefly close the library below. This window stays open to verify it after reopening."),
            "unknown": t("尚未取得完整占用信息。可以稍后更新，或重新检查。", "The file owner check was inconclusive. Check again or update later."),
            "offline": t("要安装更新，请先在本机设置中打开原资料库。", "Open the original library in desktop settings before installing."),
            "partial": t("请检查原目录、磁盘连接和访问权限，然后重试打开原库。",
                         "Check the original folder, drive connection and permissions, then retry opening the library."),
            "unconfirmed": t("还没有收到本次安装的结果。可以在此重新检查。", "The result of this installation has not arrived. You can check it again here."),
            "verifying": t("安装程序已成功退出。正在核对原库身份、访问地址、场景和文件。",
                           "Installation succeeded. Checking the original library identity, address, scenes and files."),
            "verified": t("原库身份、访问地址、场景和文件均已核对。", "The original library identity, address, scenes and files were verified."),
            "reboot": t("请保存工作，重启 Windows 后再检查原资料库。", "Save your work, restart Windows, then check the original library."),
            "error": t("请查看详情，再重新检查正式版本。", "Review the details, then check for a release again."),
        }
        explanation = facts.get(view, "")
        if view == "blocked":
            owners = [owner for owner in self.preflight.get("owners", []) if not owner.get("managed")]
            names = {service["library_name"] for owner in owners for service in owner.get("services", [])
                     if service.get("library_name")}
            if len(names) == 1:
                title = t("请先退出「{}」", "Close {} before updating").format(next(iter(names)))
            if owners or self.preflight.get("code") in (32, 33):
                explanation = t("请保存工作，从启动占用程序的窗口正常退出，再回来重新检查。",
                                "Save your work, exit the program from the window that started it, then check again.")
                for owner in owners:
                    services = owner.get("services") or []
                    for service in services:
                        address = f"{service['host']}:{service['port']}" if service.get("host") and service.get("port") else ""
                        fact(t("需要手动退出", "Close manually"), (service.get("library_name") or owner.get("name") or "") + "    " + address)
                    if not services:
                        fact(t("占用进程", "File owner"), f"{owner.get('name') or '—'}    PID {owner.get('pid')}")
            else:
                title = t("请等待当前操作完成", "Wait for the current operation")
                explanation = t("资料库操作结束后可以重新检查。", "Check again when the current library operation finishes.")
        if view == "progress":
            progress_copy = {
                "downloading": (t("正在下载安装包", "Downloading the update"), t("下载完成后会校验安装包。", "The package will be verified after downloading.")),
                "preflight": (t("正在检查安装条件", "Checking installation requirements"), t("正在核对当前安装的占用情况。", "Checking which processes use this installation.")),
                "waiting": (t("正在等待传输完成", "Waiting for transfers"), t("安装包已校验。当前传输结束后继续。", "The package is verified. Installation continues when active transfers finish.")),
                "checkpoint": (t("正在保存恢复点", "Saving a recovery point"), t("正在保留原程序、资料库索引和设置。", "Saving the previous program, library index and settings.")),
                "installing": (t("正在安装新版本", "Installing the update"), t("更新助手已接手。原服务恢复后会核对资料库。", "The updater has taken over. It will verify the library when the service returns.")),
            }
            title, explanation = progress_copy.get(phase, (title, t("正在等待本次更新的状态。", "Waiting for the status of this update.")))
        if view == "failed":
            if phase == "downloading" and self.code is None:
                title = t("下载或校验未完成", "Download or verification did not finish")
                explanation = t("可以重新检查版本并下载更新。", "Check the release again to restart the download.")
            elif self.code == 5:
                explanation = t("安装目录拒绝写入。请检查目录权限，再重新检查。",
                                "The installation folder denied write access. Check its permissions, then try again.")
            elif self.code == 112:
                explanation = t("安装磁盘空间不足。请释放空间，再重新检查。",
                                "The installation drive has insufficient space. Free space, then try again.")
            elif self.code == 1618:
                explanation = t("Windows 正在安装其他程序。请等待安装结束，再重新检查。",
                                "Another installation is in progress. Wait for it to finish, then try again.")
            elif self.code in (32, 33):
                explanation = t("安装文件仍被占用。请保存工作并退出独立程序，再重新检查。", "The installation is still in use. Save your work, close the independent process and check again.")
            else:
                explanation = t("请查看错误详情，解决原因后重新检查。", "Review the error details, resolve the cause, then check again.")
            if self.code is not None:
                fact(t("安装返回码", "Installer code"), str(self.code))
        if view == "partial" and self.last_retry is not None:
            if time.monotonic() - self.last_retry < 12:
                explanation = t("已请求重新打开原库，正在等待核验结果。", "Requested the original library. Waiting for verification.")
            else:
                explanation = t("暂未收到核验结果。请检查桌面端是否已启动，以及下方原库目录能否访问。",
                                "No verification result yet. Check that the app is running and the original folder below is accessible.")
        if view == "offline" and self.offline_version:
            fact(t("正式版本", "Stable release"), self.offline_version)
        if view == "downloading" or (view == "progress" and phase == "downloading"):
            count, total = status.get("downloaded_bytes") or 0, status.get("total_bytes") or 0
            size = f"{count / 1048576:.1f} MiB"
            if total:
                size += f"  /  {total / 1048576:.1f} MiB  ({min(count * 100 // total, 100)}%)"
            fact(t("已下载", "Downloaded"), size)
        if self.task or (stage is not None and view not in ("downloading", "download_error")):
            fact(original, name or path)
        if view in ("partial", "verified", "verifying", "unconfirmed") and path and path != name:
            fact(t("原库位置", "Original folder"), path)
        if view in ("ready", "progress", "verifying", "verified") and self.online and same_instance:
            fact(t("本机访问", "Local address"), self.config.get("url"))
        if view in ("blocked", "ready", "unknown"):
            managed = set()
            for owner in self.preflight.get("owners", []):
                if not owner.get("managed"):
                    continue
                for service in owner.get("services") or []:
                    if service.get("host") and service.get("port"):
                        managed.add((service.get("library_name") or owner.get("name") or "",
                                     f"{service['host']}:{service['port']}"))
            for library, address in sorted(managed):
                fact(t("程序托管", "Managed here"), f"{library}    {address}")
        details = []
        if view in ("failed", "download_error", "error", "partial", "unknown", "blocked"):
            if self.status.get("message"):
                details.append(str(self.status["message"]))
            if self.preflight.get("detail"):
                details.append(str(self.preflight["detail"]))
        if view == "blocked":
            for owner in self.preflight.get("owners", []):
                details.append(f"{owner.get('name', '')}  ·  PID {owner.get('pid', '')}")
            if self.preflight.get("code"):
                details.append(self.t("系统代码 ", "System code ") + str(self.preflight["code"]))
        if target and self.status.get("notes") and view not in ("idle", "checking"):
            details.append(self.status["notes"])
        if self.task:
            details.append(self.t("本次操作编号  ", "Update ID  ") + self.task["id"])
        if view == "download" and target:
            button = t("下载 ", "Download ") + target
        if self.error:
            details.append(self.error)
        total = self.status.get("total_bytes") or 0
        downloaded = self.status.get("downloaded_bytes") or 0
        key = (
            view,
            title,
            meta,
            explanation,
            tuple(rows),
            tuple(details) if self.detail_open else (),
            stage,
            downloaded_ok,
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
        if stage is None:
            self.track_frame.grid_remove()
            self.track_rule.grid_remove()
        else:
            self.track_frame.grid()
            self.track_rule.grid()
        expanded = stage is not None or self.detail_open or view in ("failed", "partial", "unconfirmed")
        if self.expanded != expanded:
            self.expanded = expanded
            self.win.minsize(465, 355 if expanded else 220)
            self.win.geometry("700x488" if expanded else "520x250")
        step_names = (t("下载", "Download"), t("安装前检查", "Preflight"),
                      t("安装", "Install"), t("打开原库", "Reopen library"))
        for i, ((segment, label), label_text) in enumerate(zip(self.track, step_names)):
            active = i == stage and not verified
            complete = verified or (stage is not None and i < stage and downloaded_ok)
            segment.configure(bg="#214fd2" if active else "#a2b8ed" if complete else "#e2e8ef")
            label.configure(text=label_text, fg="#1742b2" if active else "#53647a",
                            font=(family, 9, "bold" if active else "normal"))
        if view in ("blocked", "failed", "download_error", "partial", "unknown", "unconfirmed", "error", "reboot"):
            mark, ink, paper = "!", "#85521c", "#fbefdb"
        elif view in ("ready", "verified", "current"):
            mark, ink, paper = "✓", "#226754", "#e5f3ec"
        else:
            mark, ink, paper = ("↓" if stage == 0 else "i"), "#214fd2", "#edf2ff"
        self.symbol.configure(text=mark, fg=ink, bg=paper)
        if stage is None and view in ("checking", "idle"):
            self.symbol.pack_forget()
        elif not self.symbol.winfo_manager():
            self.symbol.pack(side="left", before=self.meta, padx=(0, 8))
        if explanation or rows or (self.detail_open and details):
            self.reading.grid()
        else:
            self.reading.grid_remove()
        self.head.configure(text=title)
        self.meta.configure(text=meta)
        scroll_position = self.copy.yview()[0]
        self.copy.configure(state="normal")
        self.copy.delete("1.0", "end")
        if explanation:
            self.copy.insert("end", explanation + "\n", "intro")
        for index, (label, value) in enumerate(rows):
            tint = ("shaded",) if index % 2 == 0 else ()
            self.copy.insert("end", "  " + label + "\t", ("field", *tint))
            self.copy.insert("end", value + "\n", ("value", *tint))
        if self.detail_open:
            for value in details:
                self.copy.insert("end", value + "\n", "detail")
        self.copy.configure(state="disabled")
        self.copy.yview_moveto(0 if changed else scroll_position)
        if total > 0 and (view == "downloading" or (view == "progress" and phase == "downloading")):
            self.progress_fill.place_configure(relwidth=max(0, min(1, downloaded / total)))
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
                self.more.pack(side="left", padx=(10, 0))
        else:
            self.more.pack_forget()
        self.later.configure(
            text=self.t("稍后更新", "Later")
            if view in ("download", "ready", "blocked", "unknown")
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
                self.primary.pack(side="right", padx=(5, 12), pady=5, **options)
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
    launch_request = os.environ.pop(LAUNCH_REQUEST, None)
    with _single_instance(path.parent) as available:
        if not available:
            # The desktop has already written its request for the running helper.
            if not launch_request:
                _publish_show(path, _read(path))
            return 0
        win = tk.Tk()
        Assistant(win, path, launch_request=launch_request)
        win.mainloop()
    return 0
