"""Local disk picker and temporary, chunked input for a library backup."""
import hashlib
import os
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

from flask import request

from . import maintenance, storage
from .backup import restore
from .catalog_routes import object_body
from .library import Problem

CHUNK = 8 * 1024 * 1024
_upload_lock = threading.Lock()


def register(api, lib, local):
    @api.get("/storage/folders")
    def storage_folders():
        local()
        path = Path(request.args.get("path") or lib.root.parent)
        if not path.is_absolute():
            raise Problem("请输入文件夹的完整路径。")
        try:
            path = path.resolve()
            folders = sorted((p.name for p in path.iterdir() if p.is_dir() and not p.name.startswith(".")), key=str.casefold)
        except OSError:
            raise Problem("无法读取这个文件夹，请选择其他位置。") from None
        drives = os.listdrives() if sys.platform == "win32" and hasattr(os, "listdrives") else [path.anchor]
        return dict(path=str(path), parent=str(path.parent), drives=drives, folders=folders)

    # Separate browser transfers from managed assets and from other local libraries.
    scope = hashlib.sha256(os.fsencode(lib.root)).hexdigest()[:24]
    pool = Path(tempfile.gettempdir()) / ("lancove-restore-" + scope)

    @api.post("/storage/zip-input")
    def new_zip_input():
        local()
        data = object_body()
        size = data.get("size")
        if type(size) is not int or size <= 0:
            raise Problem("请选择一个有内容的 ZIP 文件。")
        with lib.connect() as db:
            maintenance.new_target(lib, db, data, "restore")
        pool.mkdir(exist_ok=True)
        with _upload_lock:
            for path in pool.glob("*.part"):
                if path.stat().st_mtime < time.time() - 86400:
                    path.unlink(missing_ok=True)
            storage.ensure_space(pool, size)
            key = uuid.uuid4()
            (pool / (key.hex + ".part")).touch(exist_ok=False)
        return {"id": str(key), "chunk": CHUNK}, 201

    @api.put("/storage/zip-input/<uuid:key>/<int:offset>")
    def add_zip_chunk(key, offset):
        local()
        if not request.content_length or request.content_length > CHUNK:
            raise Problem("文件传输失败，请重新选择 ZIP。")
        block = request.get_data()
        with _upload_lock:
            path = pool / (key.hex + ".part")
            if not path.exists() or path.stat().st_size != offset:
                raise Problem("文件传输中断，请重新选择 ZIP。", 409)
            with path.open("ab") as output:
                output.write(block)
        return {"offset": offset + len(block)}

    @api.delete("/storage/zip-input/<uuid:key>")
    def discard_zip(key):
        local()
        with _upload_lock:
            (pool / (key.hex + ".part")).unlink(missing_ok=True)
        return {}, 200

    @api.post("/storage/zip-input/<uuid:key>/restore")
    def restore_zip_input(key):
        local()
        data = object_body()
        with lib.connect() as db:
            target = maintenance.new_target(lib, db, data, "restore")
        part = pool / (key.hex + ".part")
        with _upload_lock:
            if not part.exists() or part.stat().st_size != data.get("size"):
                raise Problem("ZIP 还没有传完，请重新选择文件。")
            archive = part.with_suffix(".zip")
            part.rename(archive)
        try:
            storage.ensure_space(target.parent, maintenance.backup_size(archive))
            restore(archive, target)
            return {"target": str(target)}, 201
        finally:
            archive.unlink(missing_ok=True)

