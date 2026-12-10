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
        asset_fields = {row["name"] for row in db.execute("PRAGMA table_info(assets)")}
        version_fields = {row["name"] for row in db.execute("PRAGMA table_info(versions)")}
        if not {"id", "name"} <= asset_fields or not {"id", "asset", "filename", "digest", "size"} <= version_fields:
            raise ValueError("该数据库不属于制作资产库。")
    return {"name": Path(path).name}  # Earlier formats receive their identity during migration.


def check_remembered(path, saved):
    identity = read_identity(path)
    for key in ("library_id", "instance_id"):
        if saved.get(key) and identity.get(key) != saved[key]:
            raise ValueError("这个位置的资料库已更换。请重新选择要打开的库。")
    return identity


def startup_library(home):
    """Resolve the same default for the desktop and an unqualified serve command."""
    home = Path(home)
    entries = known_libraries.entries(home)
    failure = ""
    for record in entries:
        if not record["opened"] or not record["root"]:
            continue
        path = Path(record["root"])
        try:
            check_remembered(path, record)
        except (ValueError, OSError, sqlite3.Error) as exc:
            if not failure:
                failure = f"{path} · {exc}"
            continue
        return path, record
    prefs = home / "desktop.json"
    if prefs.exists():
        record = json.loads(prefs.read_text(encoding="utf-8-sig"))
        if not isinstance(record, dict) or (not isinstance(record.get("root"), str) or not Path(record["root"]).is_absolute()):
            raise ValueError("启动设置缺少资料库位置，请选择已有库。")
        path = Path(record["root"])
        match = next((row for row in entries if row["root"] and Path(row["root"]) == path), None)
        if not match or not match["opened"]:
            check_remembered(path, match or record)
            return path, match or record
    if any(row["opened"] for row in entries):
        raise ValueError("曾打开的资料库尚未就绪，请连接原磁盘或选择已有库。" + (" " + failure if failure else ""))
    for name in ("Library", "MediaLibrary"):
        path = home / name
        if (path / "library.sqlite3").is_file():
            return path, read_identity(path)
    if entries:
        raise ValueError("请选择要打开的已有资料库。")
    path = home / "Library"
    if path.exists() and any(path.iterdir()):
        raise ValueError("默认目录缺少资料库数据库，请确认原目录。")
    return path, {}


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

    def activate(self, path, shared, host, *, remember=True, preferred_port=8786, lan_browse=True, strict_port=False, user_opened=True):
        path = Path(path).resolve()
        previous_record = known_libraries.at_path(self.preferences.parent, path)
        if previous_record:
            check_remembered(path, previous_record)
        if (self.running and self.lib.root == path and (self.shared, self.host) == (shared, host)
                and (not strict_port or preferred_port == int(self.server.effective_port))):
            if self.lan_browse != lan_browse:
                if remember:
                    self.save_preferences(self.identity, path, shared, host, self.server.effective_port, lan_browse)
                self.server.library_config["LAN_BROWSE"] = lan_browse
                self.lan_browse = lan_browse
                if self.updater and self.updater.launch:
                    self.updater.launch["lan_browse"] = lan_browse
                if remember:
                    self.note_opened(opened=user_opened)
            elif remember and user_opened:
                self.note_opened()
            return
        # Construct the replacement before retiring the current library. make_server updates
        # the updater binding, so restore its old listener as well if the handover fails.
        old_busy = self.updater.network_busy if self.running and self.updater else None
        old_recovery_error = self.updater.recovery_error if old_busy else ""
        try:
            try:
                server, lib, url = make_server(path, host, preferred_port, shared, lan_browse=lan_browse, updater=self.updater)
            except OSError as exc:
                occupied = exc.errno in (errno.EADDRINUSE, 10048, 10013) or getattr(exc, "winerror", 0) in (10048, 10013)
                if strict_port or not occupied:
                    raise
                server, lib, url = make_server(path, host, 0, shared, lan_browse=lan_browse, updater=self.updater)
            # A temporary listener during update recovery must not replace the saved address.
            remember = remember and not (self.updater and self.updater.recovery_error)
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
                self.updater.recovery_error = old_recovery_error
            raise
        previous = self.server, self.thread
        self.server, self.thread, self.lib = server, thread, lib
        self.url, self.shared, self.host, self.identity = url, shared, host, identity
        self.lan_browse = lan_browse
        if previous[0]:
            retire(*previous)
        if remember:
            self.note_opened(opened=user_opened)

    def retry_update(self, record):
        root = self.lib.root
        check_remembered(root, record["identity"])
        if not root.samefile(record["root"]):
            raise ValueError("请选择更新前的资料库："+record["root"])
        launch = record["launch"]
        port = int(self.server.effective_port)
        if (self.host, port, self.shared) == (launch["host"], launch["port"], launch["shared"]):
            self.updater.verify_restart(root, port)
        else:
            # Binding the replacement refreshes recovery state. Keep the provisional listener
            # closed to library requests until the new address is verified or the old state is restored.
            with self.updater.activity:
                self.updater.draining = True
            try:
                self.activate(root, launch["shared"], launch["host"], preferred_port=launch["port"],
                              lan_browse=launch["lan_browse"], strict_port=True, remember=False)
            finally:
                with self.updater.activity:
                    self.updater.draining = False
        if not self.updater.recovery_error:
            self.save_preferences(self.identity, root, self.shared, self.host, self.server.effective_port, self.lan_browse)
            self.note_opened(opened=False)

    def note_opened(self, *, opened=True):
        if not self.running:
            return
        network = dict(shared=self.shared, bind=self.host, port=int(self.server.effective_port), lan_browse=self.lan_browse)
        try:
            known_libraries.remember(self.preferences.parent, self.lib.root, self.identity, opened=opened, network=network)
            self.bookmark_error = ""
        except (OSError, sqlite3.Error):
            self.bookmark_error = "当前库已打开，未能写入已知资料库列表。"

    def close(self):
        if self.server:
            retire(self.server, self.thread)
            self.server = self.thread = None
            self.url = ""
