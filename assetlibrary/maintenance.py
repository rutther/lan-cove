"""Local storage maintenance. Hold a durable write barrier while moving a library."""
import json
import os
import threading
import time
from pathlib import Path
import shutil
import zipfile

from . import known_libraries, storage
from .backup import backup_file,restore,read_snapshot
from .library import Library, Problem, digest_stream, ident, lookup, now
from .production import ProductionError,canonical

SCHEMA="""
CREATE TABLE IF NOT EXISTS maintenance_jobs(id TEXT PRIMARY KEY,kind TEXT NOT NULL,state TEXT NOT NULL,
 stage TEXT NOT NULL,options BLOB NOT NULL,result BLOB NOT NULL,actor TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS write_barrier(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
 operation_id TEXT NOT NULL,target TEXT NOT NULL,retired INTEGER NOT NULL);
"""
TABLES=("maintenance_jobs","write_barrier")
_threads={}
_guard=threading.Lock()


def usage(lib,db):
    referenced=db.execute("SELECT COALESCE(sum(size),0) FROM files").fetchone()[0]
    snapshot_bytes=sum(f["bytes"] for row in db.execute("SELECT manifest FROM work_versions")
                       for f in json.loads(row[0])["files"])
    trash=db.execute("""SELECT COALESCE(sum(f.size),0) FROM files f JOIN versions v ON v.id=f.version
        JOIN media m ON m.asset=v.asset WHERE m.deleted IS NOT NULL""").fetchone()[0]
    unique=[lib.blobs]
    result={"files_logical":referenced,"work_logical":snapshot_bytes,"trash_logical":trash,
            "managed_bytes":0,"cache_bytes":0,"backup_bytes":0,"workspace_bytes":0,
            "staged_bytes":0,"offline":[]}
    def size(root):
        return sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink() and p.name!=storage.MARKER)
    for row in db.execute("SELECT * FROM storage_roots"):
        try:root=storage.mounted(row)
        except Problem:
            result["offline"].append(row["name"]);continue
        if row["purpose"]=="managed":unique.append(root/"objects")
        elif row["purpose"] in ("cache","backup","workspace"):
            result[row["purpose"]+"_bytes"]+=size(root)
    for root in unique:
        if root.is_dir():
            result["managed_bytes"]+=sum(f.stat().st_size for p in root.iterdir() if p.is_dir() and len(p.name)==2
                                         for f in p.iterdir() if f.is_file() and len(f.name)==64)
            result["staged_bytes"]+=size(root/".transfers")
    return result


def describe(db,key):
    row=lookup(db,"maintenance_jobs",key)
    row["options"]=json.loads(row["options"]);row["result"]=json.loads(row["result"])
    return row


def maintenance_status(lib,kind,actor):
    with _guard, lib.connect() as db:
        row=db.execute("SELECT id FROM maintenance_jobs WHERE kind=? AND actor=? ORDER BY rowid DESC LIMIT 1",
                       (kind,actor)).fetchone()
        if row is None:return None
        job=describe(db,row["id"])
        if job["state"] in ("running","pausing") and (str(lib.root),job["id"]) not in _threads:
            job["state"]="interrupted"
        return job


def has_active_job(lib):
    with _guard:
        return any(root==str(lib.root) for root,_ in _threads)


def change_job(lib,key,actor,action, *, home=None):
    if action in ("execute","resume"):
        return start(lib,key,actor,home=home)
    if action not in ("pause","cancel"):
        raise Problem("未知操作。")
    with _guard, lib.connect(write=True,maintenance=True) as db:
        job=describe(db,key)
        if job["actor"]!=actor:raise Problem("无权执行本作业。",403)
        if action=="pause":
            if (job["kind"] not in ("backup","migrate") or job["stage"] not in ("prepared","copying")
                    or job["state"]!="running" or (str(lib.root),key) not in _threads):
                raise Problem("这个阶段须等待核验完毕。",409)
            db.execute("UPDATE maintenance_jobs SET state='pausing' WHERE id=?",(key,))
        else:
            if (str(lib.root),key) in _threads:raise Problem("作业正在执行，当前阶段不能取消。",409)
            if job["state"]=="committed" or job["stage"]=="switching":
                raise Problem("切换可能已经生效，请继续核验并保全新增资料。",409)
            db.execute("DELETE FROM write_barrier WHERE operation_id=? AND retired=0",(key,))
            db.execute("UPDATE maintenance_jobs SET state='cancelled' WHERE id=?",(key,))
        return describe(db,key)


def new_target(lib,db,data,kind):
    raw=data.get("target","")
    if not isinstance(raw,str) or not Path(raw).is_absolute():raise Problem("请输入这台电脑上的完整保存路径。")
    target=Path(raw).resolve()
    if target.exists() or not target.parent.is_dir() or target in lib.root.parents or lib.root in target.parents:
        raise Problem("请在已有文件夹下填写一个新名称，位置要在当前资料库以外。",409)
    for row in db.execute("SELECT * FROM storage_roots WHERE location IS NOT NULL"):
        loc=Path(row["location"]).resolve()
        if (target==loc or target in loc.parents or loc in target.parents) and not (row["purpose"]=="backup" and kind=="backup" and loc in target.parents):
            raise Problem("请换一个位置，避免与已经登记的素材文件夹重叠。",409)
    return target


def backup_size(path):
    try:
        with zipfile.ZipFile(path) as archive:
            if not {"library.sqlite3","manifest.json"}.issubset(archive.namelist()):
                raise Problem("这个 ZIP 不是览库整库备份。场景下载包可解压后打开里面的网页。")
            return sum(item.file_size for item in archive.infolist())
    except zipfile.BadZipFile:
        raise Problem("ZIP 文件损坏或格式无效，请重新选择。") from None


def preflight(lib,db,data,actor):
    kind=data.get("type")
    if kind not in ("inventory","verify","migrate","backup","restore","cleanup"):
        raise Problem("未知维护操作。")
    options={}
    if kind in ("migrate","restore","backup"):
        target=new_target(lib,db,data,kind)
        options["target"]=str(target)
        if kind=="restore":
            raw=data.get("archive","")
            if not isinstance(raw,str) or not Path(raw).is_absolute() or not Path(raw).is_file():raise Problem("找不到这个 ZIP，请填写本机已有文件的完整路径。")
            options["archive"]=str(Path(raw).resolve())
            options["restore_instance_id"]=ident()
            required=backup_size(raw)
        else:
            required=usage(lib,db)["managed_bytes"]+lib.database.stat().st_size
            if kind=="migrate":required*=2
        storage.ensure_space(target.parent,required)
        options["estimated_peak_bytes"]=required
    if kind=="cleanup":
        # Only service-owned generated cache files can be selected.
        root=storage.selected(db,"cache")
        candidates=[]
        if root:
            cache=storage.mounted(root)/"generated"
            for file in cache.glob("*.cache"):
                if file.is_file() and not file.is_symlink() and file.resolve().parent==cache.resolve():
                    candidates.append({"name":file.name,"size":file.stat().st_size,"mtime":file.stat().st_mtime_ns})
        options.update(root=root["id"] if root else None,files=candidates,reclaimable=sum(f["size"] for f in candidates))
    key=ident()
    db.execute("INSERT INTO maintenance_jobs VALUES(?,?,'preflight','prepared',?,?,?,?)",
               (key,kind,canonical(options),b"{}",actor,now()))
    return describe(db,key)


def set_stage(lib,key,state,stage,result=None):
    with lib.connect(write=True,maintenance=True) as db:
        if stage=="copying" and lookup(db,"maintenance_jobs",key)["state"]=="pausing":
            raise InterruptedError("已暂停。继续时从最近完成的阶段恢复。")
        db.execute("UPDATE maintenance_jobs SET state=?,stage=?,result=? WHERE id=?",
                   (state,stage,canonical(result or {}),key))


def acquire_barrier(lib,key,target):
    with lib.connect(write=True,maintenance=True) as db:
        row=db.execute("SELECT * FROM write_barrier").fetchone()
        if row and row["operation_id"]!=key:raise Problem("其他迁移正在停写。",409)
        db.execute("INSERT OR IGNORE INTO write_barrier VALUES(1,?,?,0)",(key,str(target)))


def directory_report(lib):
    with lib.connect() as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise Problem("库内记录校验失败。",409)
        expected=[r[0] for r in db.execute("SELECT digest FROM files UNION SELECT preview FROM versions WHERE preview IS NOT NULL UNION SELECT digest FROM versions")]
        external=db.execute("SELECT COUNT(*) FROM external_members").fetchone()[0]
        versions=db.execute("SELECT COUNT(*) FROM work_versions").fetchone()[0]
    for digest in expected:
        with lib.path(digest).open("rb") as f:
            if digest_stream(f)[0]!=digest:raise Problem("有文件的内容与入库记录不同。",409)
    return {"objects_verified":len(expected),"snapshots":versions,"external_members":external}


def execute(lib,key, *, home=None):
    try:
        with lib.connect() as db:job=describe(db,key)
        kind=job["kind"];opts=job["options"]
        stage=job["stage"];result={}
        copied=0
        next_update=0
        def progress(amount):
            nonlocal copied,next_update
            copied+=amount
            if time.monotonic()<next_update:return
            next_update=time.monotonic()+.4
            with lib.connect(write=True,maintenance=True) as db:
                state=lookup(db,"maintenance_jobs",key)["state"]
                if state=="pausing":raise InterruptedError("已暂停。继续时从最近完成的阶段恢复。")
                db.execute("UPDATE maintenance_jobs SET result=? WHERE id=?",(canonical({"bytes_processed":copied}),key))
        if kind in ("inventory","verify"):
            with lib.connect() as db:result=usage(lib,db) if kind=="inventory" else directory_report(lib)
        if kind=="cleanup":
            kept=[];freed=0
            if opts["root"]:
                with lib.connect(write=True) as db:
                    cache=storage.mounted(lookup(db,"storage_roots",opts["root"]))/"generated"
                    for f in opts["files"]:
                        file=cache/f["name"]
                        if file.is_symlink() or file.resolve().parent!=cache.resolve() or not file.is_file():continue
                        st=file.stat()
                        if st.st_size!=f["size"] or st.st_mtime_ns!=f["mtime"]:kept.append(f["name"]);continue
                        file.unlink();freed+=st.st_size
            result={"freed":freed,"changed":kept}
        if kind=="backup":
            backup_file(lib,opts["target"],progress);result={"archive":opts["target"]}
        if kind in ("restore", "migrate") and home is None:
            from .cli import app_home
            home = app_home()
        if kind == "restore":
            from .desktop_service import read_identity
            dest = Path(opts["target"])
            instance_id = opts.get("restore_instance_id")
            if dest.exists():
                # Only resume a copy produced by this job, never adopt an unrelated directory.
                if not instance_id or read_identity(dest).get("instance_id") != instance_id:
                    raise Problem("恢复目的地已被其他目录占用。", 409)
            else:
                restore(opts["archive"], dest, instance_id=instance_id)
            result = directory_report(Library(dest))
            known_libraries.remember(home, dest, read_identity(dest), opened=False, reinstate=True)
            result["active_root"] = str(dest)
        if kind=="migrate":
            dest=Path(opts["target"])
            archive=dest.parent/(".asset-move-"+key+".zip")
            staging=dest.parent/(".asset-library-"+key)
            acquire_barrier(lib,key,dest)
            if stage not in ("copied","restored","verified","switching"):
                set_stage(lib,key,"running","copying")
                if not archive.exists():backup_file(lib,archive,progress)
                stage="copied";set_stage(lib,key,"running",stage)
            if stage=="copied":
                if not staging.exists():restore(archive,staging)
                elif not (staging/"library.sqlite3").is_file():raise Problem("临时目标已被占用。",409)
                stage="restored";set_stage(lib,key,"running",stage)
            switched=stage=="switching" and dest.exists() and not staging.exists()
            if dest.exists() and not switched:raise Problem("目标已被占用。",409)
            copy=Library(dest if switched else staging)
            with lib.connect() as db:source_id=db.execute("SELECT library_id FROM library_identity").fetchone()[0]
            with copy.connect() as db:
                identity=db.execute("SELECT * FROM library_identity").fetchone()
                job_in_copy=db.execute("SELECT id FROM maintenance_jobs WHERE id=?",(key,)).fetchone()
                if identity["library_id"]!=source_id or not job_in_copy:raise Problem("迁移目标身份不符。",409)
            result=directory_report(copy)
            if not switched:
                with lib.connect() as db:
                    bindings=[dict(r) for r in db.execute("SELECT * FROM storage_roots WHERE purpose!='managed'")]
                with copy.connect(write=True,maintenance=True) as db:
                    for r in bindings:
                        try:storage.mounted(r)
                        except Problem:continue
                        db.execute("UPDATE storage_roots SET location=?,enabled=? WHERE id=?",(r["location"],r["enabled"],r["id"]))
                set_stage(lib,key,"running","switching",result)
                if dest.exists():raise Problem("切换目标发生变化。",409)
                staging.rename(dest)
                copy=Library(dest)
            with copy.connect(write=True,maintenance=True) as db:
                db.execute("DELETE FROM write_barrier WHERE operation_id=?",(key,))
                db.execute("UPDATE maintenance_jobs SET state='committed',stage='active' WHERE id=?",(key,))
            with lib.connect(write=True,maintenance=True) as db:
                db.execute("UPDATE write_barrier SET retired=1 WHERE operation_id=?",(key,))
            result.update(active_root=str(dest),old_read_only=True)
            pref=Path(home)/"desktop.json"
            updated = None
            if pref.is_file():
                saved=json.loads(pref.read_text("utf8"))
                if Path(saved.get("root","")).resolve()==lib.root and saved.get("library_id")==source_id:
                    updated=dict(saved,root=str(dest),instance_id=identity["instance_id"])
                    temporary=pref.with_suffix(".migration.tmp")
                    temporary.write_text(json.dumps(updated,ensure_ascii=False),encoding="utf8")
                    os.replace(temporary,pref)
            known_libraries.remember(home, dest, dict(identity), opened=updated is not None,
                                     network=updated, replaces=lib.root, reinstate=True)
        set_stage(lib,key,"committed","done",result)
    except Exception as err:
        with lib.connect(write=True,maintenance=True) as db:
            # A paused migration retains its known consistent checkpoint. The owner may cancel before switching.
            db.execute("UPDATE maintenance_jobs SET state=?,result=? WHERE id=?",
                       ("paused" if isinstance(err,InterruptedError) else "failed_recoverable",
                        canonical({"message":str(err),"recovery":"修复存储后继续；切换前可取消以恢复旧库写入。"}),key))
    finally:
        with _guard:_threads.pop((str(lib.root),key),None)


def start(lib,key,actor, *, home=None):
    with _guard:
        token=(str(lib.root),key)
        with lib.connect(write=True,maintenance=True) as db:
            j=describe(db,key)
            if j["actor"]!=actor:raise Problem("无权执行本作业。",403)
            if j["state"]=="cancelled":raise Problem("作业已取消。",409)
            if j["state"]=="committed" or token in _threads:return j
            if any(root==token[0] for root,_ in _threads):
                raise Problem("请等待当前存储作业完成。",409)
            barrier=db.execute("SELECT * FROM write_barrier").fetchone()
            if barrier and barrier["operation_id"]!=key:raise Problem("原库处于迁移保护状态。",409)
            db.execute("UPDATE maintenance_jobs SET state='running' WHERE id=?",(key,))
        thread=threading.Thread(target=execute,args=(lib,key),kwargs={"home":home},daemon=True)
        _threads[token]=thread;thread.start()
        return {"id":key,"state":"running"}

