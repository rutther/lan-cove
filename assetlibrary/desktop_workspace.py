"""Live data and storage operations for the Windows settings workbench."""

import logging
import threading
from pathlib import Path

from . import __version__, BUILD, REVISION, COMMIT, known_libraries, local_catalogs, maintenance, storage
from .library import Problem
from .desktop_service import NETWORK_NOTICE, PENDING_NOTICE

LOG = logging.getLogger(__name__)


class DesktopWorkspace:
    """Use the tray's selected library and its database as the source of truth."""

    def __init__(self, service, preference, interfaces, actions, notice):
        self.service = service
        self.preference = preference
        self.interfaces = interfaces
        self.actions = actions
        self.notice = notice
        self.preparing = {}
        self.model_task = None

    @property
    def home(self):
        return self.service.preferences.parent

    def require_library(self, request):
        if not self.service.running:
            raise Problem("请先打开存储库。", 409)
        identity = self.service.identity
        if not identity.get("instance_id") or request.get("instance_id") != identity["instance_id"]:
            raise Problem("当前存储库已改变。请刷新页面后再操作。", 409)
        return self.service.lib

    def snapshot(self, *, library_counts=False):
        service = self.service
        root = service.lib.root if service.running else None
        current = None
        if root is not None:
            with service.lib.connect() as db:
                write = storage.write_location(service.lib, db)
                locations = db.execute("SELECT COUNT(*) FROM storage_roots").fetchone()[0]
            current = dict(service.identity, name=known_libraries.display_name(service.identity.get("name"), root), root=str(root), drive=root.anchor,
                           free=storage.free_bytes(root), address=service.url,
                           shared=service.shared, bind=service.host, port=int(service.server.effective_port),
                           lan_browse=service.lan_browse, write=write, additional_locations=locations)
        records = []
        for saved in known_libraries.entries(self.home):
            path = Path(saved["root"]) if saved["root"] else None
            summary = local_catalogs.describe(saved) if path else {}
            record = {"name": known_libraries.display_name(saved["name"], path), "root": saved["root"], "library_id": saved["library_id"],
                      "key": local_catalogs.catalog_key(saved["root"]) if path else "",
                      "instance_id": saved["instance_id"], "available": "asset_count" in summary,
                      "current": path == root if root is not None else False}
            if library_counts:
                record.update(summary)
            records.append(record)
        notice = getattr(service, "startup_notice", "")
        if current is None:
            warning = self.notice()
        elif notice in (NETWORK_NOTICE, PENDING_NOTICE) or (notice and any(not item["available"] for item in records)):
            warning = self.preference.text(notice)
        else:
            warning = ""
        return {"version": __version__, "revision": REVISION, "build_number": str(BUILD), "build_commit": COMMIT, "language": self.preference.language, "current": current,
                "libraries": records, "interfaces": self.interfaces(),
                "warning": service.bookmark_error or warning}

    def storage(self, request):
        lib = self.require_library(request)
        with lib.connect() as db:
            return {"root": str(lib.root), "internal_path": str(lib.blobs), "free": storage.free_bytes(lib.blobs),
                    "write": storage.write_location(lib, db), "locations": storage.locations(db)}

    def storage_work(self, operation, request):
        lib = self.require_library(request)
        kind = request.get("kind")
        if kind not in ("backup", "migrate", "verify", "cleanup"):
            raise Problem("未知维护操作。")
        key = (lib.root, kind)
        prep = self.preparing.get(key)
        if operation == "storage-work-start":
            updater = self.service.updater
            if updater and updater.state in ("installing", "restarting"):
                raise Problem("请等软件更新完成，再修改存储位置。", 409)
            if prep and prep["state"] == "preparing":
                return prep
            current = maintenance.maintenance_status(lib, kind, "lead")
            if current and current["state"] not in ("committed", "cancelled"):
                raise Problem("请先处理已有作业。", 409)
            self.preparing[key] = {"state": "preparing"}
            options = {"type": kind, "target": request.get("target", "")}
            def prepare():
                try:
                    with lib.connect(write=True) as db:
                        maintenance.preflight(lib, db, options, "lead")
                except (OSError, ValueError, Problem) as exc:
                    self.preparing[key] = {"state": "prepare-failed", "message": str(exc)}
                except Exception:
                    LOG.exception("Could not prepare a storage operation")
                    self.preparing[key] = {"state": "prepare-failed", "message": "无法完成操作。"}
                else:
                    self.preparing.pop(key, None)
            threading.Thread(target=prepare, name="LAN-COVE storage checks", daemon=True).start()
            return {"state": "preparing"}
        if prep is not None and operation == "storage-work-status":
            return {"state": prep["state"], "message": self.preference.text(prep.get("message", ""))}
        if operation == "storage-work-act":
            updater = self.service.updater
            if updater and updater.state in ("installing", "restarting"):
                raise Problem("请等软件更新完成，再修改存储位置。", 409)
            job = maintenance.maintenance_status(lib, kind, "lead")
            if job is None or job["id"] != request.get("job"):
                raise Problem("作业状态已变化，请重新检查。", 409)
            self.preparing.pop(key, None)
            maintenance.change_job(lib, job["id"], "lead", request.get("action"), home=self.home)
        job = maintenance.maintenance_status(lib, kind, "lead")
        if job is None:
            return {}
        options, result = job["options"], job["result"]
        return {key: job[key] for key in ("id", "state", "stage")} | {
            "target": options.get("target", ""), "estimated": options.get("estimated_peak_bytes"),
            "reclaimable": options.get("reclaimable"), "processed": result.get("bytes_processed"),
            "objects": result.get("objects_verified"), "freed": result.get("freed"),
            "output": result.get("archive") or result.get("active_root") or "",
            "message": self.preference.text(result.get("message", "")),
        }

    def dispatch(self, operation, request):
        if operation in ("model-status", "model-change"):
            if self.model_task is None:
                from .modeling import ComponentTask
                self.model_task = ComponentTask(self.home)
            return self.model_task.request(operation, request)
        if operation == "snapshot":
            return self.snapshot(library_counts=request.get("library_counts") is True)
        if operation == "storage":
            return self.storage(request)
        if operation in ("storage-work-start", "storage-work-status", "storage-work-act"):
            return self.storage_work(operation, request)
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
