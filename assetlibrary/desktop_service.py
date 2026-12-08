"""Prepare a replacement listener and persist its identity before retiring the old one."""
import errno
import json
import os
import sqlite3
import threading
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from .cli import make_server
from . import known_libraries


def read_identity(path):
    database = Path(path) / "library.sqlite3"
    if not database.is_file():
        raise ValueError("此目录没有资料库数据库。请选择包含 library.sqlite3 的目录。")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"assets", "versions"} <= tables:
            raise ValueError("该数据库不属于制作资产库。")
        if "library_identity" in tables:
            row = db.execute("SELECT name,library_id,instance_id FROM library_identity").fetchone()
            if row is None:
                raise ValueError("资料库身份记录缺失。")
            return dict(row)
    return {"name": Path(path).name}  # Earlier formats receive their identity during migration.


def check_remembered(path, saved):
    identity = read_identity(path)
    for key in ("library_id", "instance_id"):
        if saved.get(key) and identity.get(key) != saved[key]:
            raise ValueError("这个位置的资料库已更换。请重新选择要打开的库。")
    return identity


def startup_library(home):
    """Resolve the same default for the desktop and an unqualified serve command."""
    preferences = home / "desktop.json"
    if preferences.exists():
        record = json.loads(preferences.read_text(encoding="utf8"))
        if not isinstance(record, dict) or not isinstance(record.get("root"), str) or not record["root"]:
            raise ValueError("启动设置缺少资料库位置，请选择已有库。")
        path = Path(record["root"])
        check_remembered(path, record)
        return path, record
    if known_libraries.entries(home):
        raise ValueError("请选择曾打开的资料库。命令行可用 --data-dir 指定其目录。")
    for name in ("Library", "MediaLibrary"):
        if (home / name / "library.sqlite3").is_file():
            return home / name, {}
    return home / "Library", {}


def retire(server, thread):
    server.task_dispatcher.shutdown()
    def close_sockets():
        for channel in list(server.active_channels.values()):
            channel.close()
        if server.console:
            for channel in list(server.console.active_channels.values()):
                channel.close()
            server.console.close()
        server.close()
    if thread and thread.is_alive():
        server.trigger.pull_trigger(close_sockets)
        thread.join(timeout=3)
    else:
        close_sockets()


class DesktopService:
    def __init__(self, preferences, updater=None):
        self.updater = updater
        self.preferences = preferences
        self.server = self.thread = self.lib = None
        self.identity = {}
        self.url = ""
        self.host = "127.0.0.1"
        self.shared = False
        self.lan_browse = True
        self.bookmark_error = ""

    @property
    def running(self):
        return bool(self.thread and self.thread.is_alive())

    def save_preferences(self, identity, path, shared, host, port, lan_browse):
        record = dict(identity, root=str(path), shared=shared, bind=host, port=int(port), lan_browse=lan_browse)
        self.preferences.parent.mkdir(parents=True, exist_ok=True)
        tmp = None
        try:
            with NamedTemporaryFile("w", encoding="utf8", dir=self.preferences.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump(record, f, ensure_ascii=False)
            os.replace(tmp, self.preferences)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)

    def activate(self, path, shared, host, *, remember=True, preferred_port=8786, lan_browse=True, strict_port=False):
        path = Path(path).resolve()
        if (self.running and self.lib.root == path and (self.shared, self.host) == (shared, host)
                and (not strict_port or preferred_port == int(self.server.effective_port))):
            if self.lan_browse != lan_browse:
                if remember:
                    self.save_preferences(self.identity, path, shared, host, self.server.effective_port, lan_browse)
                self.server.library_config["LAN_BROWSE"] = lan_browse
                self.lan_browse = lan_browse
                if self.updater and self.updater.launch:
                    self.updater.launch["lan_browse"] = lan_browse
            return
        # Construct the replacement before retiring the current library. make_server updates
        # the updater binding, so restore its old listener as well if the handover fails.
        old_busy = self.updater.network_busy if self.running and self.updater else None
        try:
            try:
                server, lib, url = make_server(path, host, preferred_port, shared, lan_browse=lan_browse, updater=self.updater)
            except OSError as exc:
                occupied = exc.errno in (errno.EADDRINUSE, 10048, 10013) or getattr(exc, "winerror", 0) in (10048, 10013)
                if strict_port or not occupied:
                    raise
                server, lib, url = make_server(path, host, 0, shared, lan_browse=lan_browse, updater=self.updater)
            thread = threading.Thread(target=server.run, name="Asset Team HTTP", daemon=True)
            try:
                identity = read_identity(path)
                thread.start()
                if remember:
                    self.save_preferences(identity, path, shared, host, server.effective_port, lan_browse)
            except Exception:
                retire(server, thread)
                raise
        except Exception:
            if self.running and self.updater:
                self.updater.bind_library(self.lib.root, self.host, int(self.server.effective_port), self.shared, self.lan_browse)
                self.updater.network_busy = old_busy
            raise
        previous = self.server, self.thread
        self.server, self.thread, self.lib = server, thread, lib
        self.url, self.shared, self.host, self.identity = url, shared, host, identity
        self.lan_browse = lan_browse
        if previous[0]:
            retire(*previous)
        if remember:
            try:
                known_libraries.remember(self.preferences.parent, path, identity)
                self.bookmark_error = ""
            except OSError:
                self.bookmark_error = "当前库已打开，未能写入已知资料库列表。"

    def close(self):
        if self.server:
            retire(self.server, self.thread)
            self.server = self.thread = None
            self.url = ""
