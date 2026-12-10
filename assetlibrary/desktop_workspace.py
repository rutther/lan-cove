"""Live data and storage operations for the Windows settings workbench."""

from pathlib import Path

from . import __version__, known_libraries, storage
from .library import Problem


class DesktopWorkspace:
    """Use the tray's selected library and its database as the source of truth."""

    def __init__(self, service, preference, interfaces, actions, notice):
        self.service = service
        self.preference = preference
        self.interfaces = interfaces
        self.actions = actions
        self.notice = notice

    @property
    def home(self):
        return self.service.preferences.parent

    def require_library(self, request):
        if not self.service.running:
            raise Problem("请先打开资料库。", 409)
        identity = self.service.identity
        if not identity.get("instance_id") or request.get("instance_id") != identity["instance_id"]:
            raise Problem("当前资料库已改变。请刷新页面后再操作。", 409)
        return self.service.lib

    def snapshot(self):
        service = self.service
        root = service.lib.root if service.running else None
        current = None
        if root is not None:
            with service.lib.connect() as db:
                write = storage.write_location(service.lib, db)
                locations = db.execute("SELECT COUNT(*) FROM storage_roots").fetchone()[0]
            current = dict(service.identity, root=str(root), drive=root.anchor,
                           free=storage.free_bytes(root), address=service.url,
                           shared=service.shared, bind=service.host, port=int(service.server.effective_port),
                           lan_browse=service.lan_browse, write=write, additional_locations=locations)
        records = []
        for saved in known_libraries.entries(self.home):
            path = Path(saved["root"]) if saved["root"] else None
            try:
                available = bool(path and (path / "library.sqlite3").is_file())
            except OSError:
                available = False
            records.append({"name": saved["name"], "root": saved["root"], "library_id": saved["library_id"],
                            "instance_id": saved["instance_id"], "available": available,
                            "current": path == root if root is not None else False})
        return {"version": __version__, "language": self.preference.language, "current": current,
                "libraries": records, "interfaces": self.interfaces(),
                "warning": service.bookmark_error or (self.notice() if current is None else "")}

    def storage(self, request):
        lib = self.require_library(request)
        with lib.connect() as db:
            return {"root": str(lib.root), "internal_path": str(lib.blobs), "free": storage.free_bytes(lib.blobs),
                    "write": storage.write_location(lib, db), "locations": storage.locations(db)}

    def dispatch(self, operation, request):
        if operation == "snapshot":
            return self.snapshot()
        if operation == "storage":
            return self.storage(request)
        if operation in ("storage-add", "storage-write"):
            lib = self.require_library(request)
            updater = self.service.updater
            if updater and updater.state in ("installing", "restarting"):
                raise Problem("请等软件更新完成，再修改存储位置。", 409)
            with lib.connect(write=True) as db:
                if operation == "storage-add":
                    if request.get("purpose") not in ("managed", "external"):
                        raise Problem("请选择保存库文件或读取外部原件。", 422)
                    storage.add_root(lib, db, request, activate=False)
                else:
                    if "root_id" not in request:
                        raise Problem("请选择写入位置。", 422)
                    storage.select_write_location(lib, db, request["root_id"])
            return self.storage(request)
        if operation not in self.actions:
            raise Problem("未知的桌面操作。", 400)
        return self.actions[operation](request)
