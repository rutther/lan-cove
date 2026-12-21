"""Prepare a replacement listener and persist its identity before retiring the old one."""
import errno
import json
import logging
import os
import sqlite3
import threading
from contextlib import closing
from pathlib import Path
from tempfile import NamedTemporaryFile

from .cli import make_server
from . import known_libraries, local_catalogs, maintenance
from .library import Problem


PENDING_NOTICE = "已启用本机存储。更新前的目录仍待核对，原文件已保留。"
NETWORK_NOTICE = "原共享地址已离线；本次仅供本机访问。"


def read_identity(path):
    database = Path(path) / "library.sqlite3"
    if not database.is_file():
        raise ValueError("此目录没有存储库数据库。请选择包含 library.sqlite3 的目录。")
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"assets", "versions"} <= tables:
            raise ValueError("该数据库不属于制作资产库。")
        if "library_identity" in tables:
            row = db.execute("SELECT name,library_id,instance_id FROM library_identity").fetchone()
            if row is None:
                raise ValueError("存储库身份记录缺失。")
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
            raise ValueError("这个位置的存储库已更换。请重新选择要打开的库。")
    return identity


def startup_entries(home):
    """Try user locations before a local folder created while their drive was away."""
    home = Path(home)
    entries = known_libraries.entries(home)
    # Preserve the last explicit choice. An online registered folder can still
    # host the local homepage when every previously opened drive is unplugged.
    preferred = None
    prefs = home / "desktop.json"
    if prefs.is_file():
        try:
            record = json.loads(prefs.read_text(encoding="utf-8-sig"))
            if isinstance(record, dict) and isinstance(record.get("root"), str):
                preferred = Path(record["root"])
        except (OSError, ValueError):
            pass  # The durable directory registry also contains listener settings.
    def priority(row):
        path = Path(row["root"])
        return (row["source"] == "standby", not row["opened"], -row["last_used_ns"], path != preferred,
                path not in (home / "Library", home / "MediaLibrary"))
    return sorted(entries, key=priority)


def startup_library(home):
    """An unattended CLI server must never silently change the directory it serves."""
    home = Path(home)
    entries = startup_entries(home)
    prefs = home / "desktop.json"
    failure = ""
    for row in entries:
        if not row["root"]:
            continue
        path = Path(row["root"])
        try:
            check_remembered(path, row)
        except (ValueError, OSError, sqlite3.Error) as exc:
            if not failure:
                failure = f"{path} · {exc}"
            continue
        return path, row
    if entries or prefs.exists():
        raise ValueError("已登记的文件目录暂时不可用，请连接原磁盘。" + (" " + failure if failure else ""))
    path = home / "Library"
    if path.exists() and any(path.iterdir()):
        raise ValueError("默认目录缺少存储库数据库，请确认原目录。")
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
        self.startup_notice = ""
        self.local_views = {}
        self.view_lock = threading.Lock()
        self.closing = False

    def start_desktop(self, addresses):
        """Open a verified folder, or run locally without consuming the old choice."""
        home = self.preferences.parent
        rows = startup_entries(home)
        pending = self.updater.desktop_pending() if self.updater else None
        original = Path(pending["root"]).resolve() if pending else None
        if pending:
            rows.sort(key=lambda r: Path(r["root"]) != original)
        self.startup_notice = ""
        failed = bool(pending and not any(Path(r["root"]) == original for r in rows))
        for row in rows:
            if not row["root"]:
                failed = True
                continue
            path = Path(row["root"])
            try:
                check_remembered(path, row)
                settings = row
                if pending and path == original:
                    check_remembered(path, pending["identity"])
                    launch = pending["launch"]
                    settings = dict(launch, bind=launch["host"])
                # An automatic substitution must never publish a different
                # project on the missing folder's LAN address.
                shared = not failed and settings.get("shared") is True
                host = settings.get("bind") if shared else "127.0.0.1"
                offline = shared and host not in addresses
                if offline:
                    host, shared = "127.0.0.1", False
                port = settings.get("port", 8786)
                if type(port) != int or not 1 <= port <= 65535:
                    port = 8786
                standby = row["source"] == "standby"
                self.activate(path, shared, host, preferred_port=port, user_opened=False,
                              remember=not (offline or standby or failed), independent=True,
                              lan_browse=settings.get("lan_browse") is True)
                if self.updater and self.updater.recovery_error:
                    # Never serve a failed verification as a successful update.
                    self.close()
                    failed = True
                    continue
                if self.updater and self.updater.deferred_root:
                    self.startup_notice = PENDING_NOTICE
                elif offline:
                    self.startup_notice = NETWORK_NOTICE
                elif failed:
                    self.startup_notice = "原目录暂不可用，已打开其他目录。原目录恢复后会重新显示。"
                return path
            except (ValueError, OSError, sqlite3.Error, Problem) as exc:
                logging.getLogger(__name__).warning("Cannot open saved folder %s: %s", path, exc)
                failed = True

        # Do not write into a disconnected mount, a forgotten location, a
        # reparse point or a folder with an unknown database. Reserve atomically.
        prior = bool(rows or pending or self.preferences.exists())
        path = known_libraries.reserve_local(home, "本机文件" if prior else "Library")
        self.activate(path, False, "127.0.0.1", preferred_port=8786, lan_browse=False,
                      remember=False, user_opened=False, independent=True)
        if not prior:
            try:
                self.save_preferences(self.identity, path, False, self.host, self.server.effective_port, False)
            except OSError:
                logging.getLogger(__name__).warning("Could not save desktop preferences", exc_info=True)
        self.note_opened(opened=False, source="standby" if prior else "desktop")
        if self.updater and self.updater.deferred_root:
            self.startup_notice = PENDING_NOTICE
        elif prior:
            self.startup_notice = "已启用本机存储。旧目录恢复后会自动显示，原文件不会被覆盖。"
        return path

    def registered_directory(self, key):
        return local_catalogs.registered_directory(self.preferences.parent, key)

    def open_local_view(self, key):
        """Keep the shared listener and its saved startup preferences intact."""
        with self.view_lock:
            if self.closing:
                raise Problem("览库正在退出。", 409)
            saved = self.registered_directory(key)
            if not saved or not local_catalogs.describe(saved):
                raise Problem("库目录不可用或已更换，请在桌面设置中检查。", 409)
            path = Path(saved["root"])
            if self.updater and path == getattr(self.updater, "deferred_root", None) and key not in self.local_views:
                # Reconnected while the independent service is still in use.
                # Verify the original data before granting access, but leave
                # the restart receipt pending until its own listener is back.
                from . import update_recovery
                pending = self.updater.desktop_pending()
                if pending:
                    try:
                        check_remembered(path, pending["identity"])
                        update_recovery.verify(Path(pending["checkpoint"]), path)
                    except (ValueError, OSError, sqlite3.Error, KeyError, Problem) as exc:
                        raise Problem("原目录未通过更新核对，已保留原文件。", 409) from exc
            if self.running and self.lib.root == path:
                return self.server.admin_url
            if key not in self.local_views:
                server, lib, url = make_server(path, "127.0.0.1", 0, False, activity_tracker=self.updater)
                thread = threading.Thread(target=server.run, name="LAN-COVE local library", daemon=True)
                try:
                    identity = check_remembered(path, saved)
                    if not saved["instance_id"]:
                        known_libraries.remember(self.preferences.parent, path, identity, opened=False)
                    server.library_config["DESKTOP_CATALOGS"] = self
                    thread.start()
                except BaseException:
                    retire(server, thread)
                    raise
                self.local_views[key] = server, thread, lib
            return self.local_views[key][0].admin_url

    def forget_directory(self, key):
        with self.view_lock:
            saved = self.registered_directory(key)
            if not saved:
                raise Problem("文件目录未登记。", 404)
            if self.running and Path(saved["root"]) == self.lib.root:
                raise Problem("该目录正在提供服务。", 409)
            view = self.local_views.get(key)
            if view and (view[0].network_busy() or maintenance.has_active_job(view[2])):
                raise Problem("请等目录中的操作完成后再移除。", 409)
            known_libraries.forget(self.preferences.parent, saved["root"])
            if view:
                retire(view[0], view[1])
                self.local_views.pop(key)
        return {}

    def views_busy(self):
        with self.view_lock:
            return any(server.network_busy() or maintenance.has_active_job(lib)
                       for server, _, lib in self.local_views.values())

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

    def activate(self, path, shared, host, *, remember=True, preferred_port=8786, lan_browse=True, strict_port=False, user_opened=True, independent=False):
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
        # Explicit opens and CLI calls keep the strict update binding. A
        # desktop fallback may only defer verification of a different root.
        options = dict(lan_browse=lan_browse, updater=self.updater)
        if self.updater and (independent or getattr(self.updater, "deferred_root", None)):
            options["independent"] = True
        try:
            try:
                server, lib, url = make_server(path, host, preferred_port, shared, **options)
            except OSError as exc:
                occupied = exc.errno in (errno.EADDRINUSE, 10048, 10013) or getattr(exc, "winerror", 0) in (10048, 10013)
                if strict_port or not occupied:
                    raise
                server, lib, url = make_server(path, host, 0, shared, **options)
            # A temporary listener during update recovery must not replace the saved address.
            remember = remember and not (self.updater and self.updater.recovery_error)
            thread = threading.Thread(target=server.run, name="Asset Team HTTP", daemon=True)
            server.library_config["DESKTOP_CATALOGS"] = self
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
                self.updater.bind_library(self.lib.root, self.host, int(self.server.effective_port), self.shared, self.lan_browse, independent=options.get("independent", False))
                self.updater.network_busy = old_busy
                self.updater.recovery_error = old_recovery_error
            raise
        previous = self.server, self.thread
        self.server, self.thread, self.lib = server, thread, lib
        self.url, self.shared, self.host, self.identity = url, shared, host, identity
        self.lan_browse = lan_browse
        self.closing = False
        if previous[0]:
            retire(*previous)
        if remember:
            self.startup_notice = ""
            self.note_opened(opened=user_opened)

    def retry_update(self, record):
        root = self.lib.root
        check_remembered(root, record["identity"])
        if not root.samefile(record["root"]):
            raise ValueError("请选择更新前的存储库："+record["root"])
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

    def note_opened(self, *, opened=True, source="desktop"):
        if not self.running:
            return
        network = dict(shared=self.shared, bind=self.host, port=int(self.server.effective_port), lan_browse=self.lan_browse)
        try:
            known_libraries.remember(self.preferences.parent, self.lib.root, self.identity, opened=opened, network=network, source=source)
            self.bookmark_error = ""
        except (OSError, sqlite3.Error):
            self.bookmark_error = "当前库已打开，未能写入已知存储库列表。"

    def close_views(self):
        with self.view_lock:
            self.closing = True
            views, self.local_views = self.local_views, {}
        for server, thread, _ in views.values():
            retire(server, thread)

    def close(self):
        self.close_views()
        if self.server:
            retire(self.server, self.thread)
            self.server = self.thread = None
            self.url = ""
