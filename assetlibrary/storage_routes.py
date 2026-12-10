"""Storage actions used by native, browser and headless clients."""
import hashlib
import os
import shutil
from pathlib import Path
from flask import g, request, send_file

from . import storage
from .library import Problem, lookup, digest_stream
from .production import ProductionError


def register(api,lib,shared,write):
    def local():
        if shared:
            raise Problem("此操作需由本机库负责人执行。",403)

    from . import maintenance, storage_picker
    storage_picker.register(api, lib, local)

    @api.get("/storage/usage")
    def usage():
        local()
        with lib.connect() as db:return maintenance.usage(lib,db)

    @api.post("/operations")
    def prepare():
        local()
        return write(lambda db,data:maintenance.preflight(lib,db,data,g.actor["id"]),201)

    @api.get("/operations/<key>")
    def operation(key):
        local()
        with lib.connect() as db:return maintenance.describe(db,key)

    @api.post("/operations/<key>/actions")
    def operate(key):
        local()
        from .catalog_routes import object_body
        data=object_body()
        if data.get("action") in ("execute","resume"):
            return maintenance.start(lib,key,g.actor["id"]),202
        if data.get("action")=="pause":
            with lib.connect(write=True,maintenance=True) as db:
                job=maintenance.describe(db,key)
                if job["kind"] not in ("backup","migrate") or job["stage"] not in ("prepared","copying") or job["state"]!="running":
                    raise Problem("这个阶段须等待核验完毕。",409)
                db.execute("UPDATE maintenance_jobs SET state='pausing' WHERE id=?",(key,))
                return maintenance.describe(db,key)
        if data.get("action")=="cancel":
            with maintenance._guard:
                if (str(lib.root),key) in maintenance._threads:raise Problem("作业正在执行，当前阶段不能取消。",409)
                with lib.connect(write=True,maintenance=True) as db:
                    j=maintenance.describe(db,key)
                    if j["state"]=="committed" or j["stage"]=="switching":raise Problem("切换可能已经生效，请继续核验并保全新增资料。",409)
                    db.execute("DELETE FROM write_barrier WHERE operation_id=? AND retired=0",(key,))
                    db.execute("UPDATE maintenance_jobs SET state='cancelled' WHERE id=?",(key,))
                    return maintenance.describe(db,key)
        raise Problem("未知操作。")

    @api.get("/roots")
    def roots():
        local()
        with lib.connect() as db:
            return {"items":storage.locations(db),"library_root":str(lib.root),"free":shutil.disk_usage(lib.root).free}

    @api.post("/roots/<rid>/inventory")
    def scan(rid):
        local()
        from .catalog_routes import object_body
        data=object_body()
        with lib.connect() as db:
            row=lookup(db,"storage_roots",rid)
            if row["purpose"]!="external":raise Problem("请选择外部原件目录。")
            root=storage.mounted(row)
        selected=storage.safe_path(root,data["relative"]) if data.get("relative") else root
        if not selected.exists():raise Problem("指定文件或子目录不存在。",404)
        paths=selected.rglob("*") if selected.is_dir() else [selected]
        files=[]
        for path in paths:
            if not path.is_file() or path.name==storage.MARKER:continue
            name=path.relative_to(root).as_posix()
            file=storage.safe_path(root,name)
            with file.open("rb") as f:digest,size=digest_stream(f)
            files.append({"name":name,"size":size,"sha256":digest})
        return {"files":sorted(files,key=lambda f:f["name"]),"bytes":sum(f["size"] for f in files)}

    @api.post("/roots")
    def add_root():
        local()
        return write(lambda db,data:storage.add_root(lib,db,data),201)

    @api.get("/storage/write-location")
    def write_location():
        local()
        with lib.connect() as db:
            return storage.write_location(lib, db)

    @api.post("/storage/write-location")
    def select_write_location():
        local()
        def select(db, data):
            if "root_id" not in data:
                raise Problem("请选择写入位置。返回库内存储时请指定 root_id 为 null。", 422)
            return storage.select_write_location(lib, db, data["root_id"])
        return write(select)

    @api.post("/roots/<rid>/relink")
    def relink(rid):
        local()
        def action(db,data):
            row=lookup(db,"storage_roots",rid)
            path=Path(data.get("path",""))
            if not path.is_absolute():raise Problem("请选择原存储目录。")
            row["location"]=str(path.resolve())
            storage.mounted(row)
            db.execute("UPDATE storage_roots SET location=? WHERE id=?",(row["location"],rid))
            return {"id":rid,"location":row["location"]}
        return write(action)

    @api.post("/imports")
    def start():
        return write(lambda db,data:storage.create(lib,db,data,g.actor["id"],not shared),201)

    @api.get("/imports/<key>")
    def inspect(key):
        with lib.connect() as db:
            return storage.details(db,key,g.actor["id"])

    @api.put("/imports/<key>/files/<int:idx>/chunks/<int:offset>")
    def chunk(key,idx,offset):
        if request.content_length is None or request.content_length>storage.CHUNK:
            raise Problem("每块最多 8 MiB，请提供内容长度。",413)
        body=request.get_data(cache=False)
        with lib.connect(write=True) as db:
            return storage.chunk(lib,db,key,idx,offset,body,request.headers.get("X-Chunk-SHA256"),g.actor["id"])

    def clean_parts(db,job):
        if not job["files"] or job["source_root"]:return
        try:
            parent=storage.object_dir(lib,db,job)/".transfers"
        except Problem:return
        for part in job["files"]:
            file=parent/job["id"]/str(part["idx"])
            if parent.resolve() not in file.resolve().parents:raise Problem("暂存位置异常。",409)
            file.unlink(missing_ok=True)
        path=parent/job["id"]
        if path.is_dir() and not any(path.iterdir()):path.rmdir()

    @api.post("/imports/<key>/commit")
    def commit(key):
        result,status=write(lambda db,data:storage.commit(lib,db,key,g.actor["id"]))
        with lib.connect() as db:clean_parts(db,result)
        return result,status

    @api.delete("/imports/<key>")
    def cancel(key):
        def action(db,data):
            job=storage.details(db,key,g.actor["id"])
            if job["state"]=="committed":raise Problem("已提交版本不能取消。",409)
            db.execute("UPDATE imports SET state='cancelled' WHERE id=?",(key,))
            return storage.details(db,key,g.actor["id"])
        result,status=write(action)
        with lib.connect() as db:clean_parts(db,result)
        return result,status

    @api.get("/assets/<asset>/versions/<version>/members")
    def members(asset,version):
        with lib.connect() as db:
            v=lookup(db,"versions",version)
            if v["asset"]!=asset:raise Problem("找不到该版本。",404)
            files=[dict(r) for r in db.execute("SELECT name AS part_key,digest AS sha256,size AS bytes,ordinal FROM files WHERE version=? ORDER BY ordinal",(version,))]
            external=[dict(r) for r in db.execute("SELECT part_key,bytes,sha256,role FROM external_members WHERE version_id=?",(version,))]
            origin=db.execute("SELECT mode FROM imports WHERE version_id=? AND state='committed'",(version,)).fetchone()
            return {"members":files,"external":external,"source_mode":origin["mode"] if origin else "managed"}

    @api.get("/external/<version>/<path:part>")
    def external(version,part):
        with lib.connect() as db:
            row=db.execute("SELECT * FROM external_members WHERE version_id=? AND part_key=?",(version,part)).fetchone()
            if not row:raise Problem("找不到该版本文件。",404)
            root=storage.mounted(lookup(db,"storage_roots",row["root_id"]))
            path=storage.safe_path(root,row["path"])
            if not path.is_file():raise ProductionError("DEPENDENCY_MISSING","原件不在登记位置。",422)
            with path.open("rb") as f:
                if digest_stream(f)!=(row["sha256"],row["bytes"]):
                    raise ProductionError("SOURCE_CHANGED","原位置的内容已经不同。请找回对应版本。")
            return send_file(path,as_attachment=True,download_name=path.name,etag=row["sha256"],conditional=True)

