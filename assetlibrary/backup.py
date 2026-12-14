"""Create consistent library snapshots and restore into a new directory."""
import json
import os
import sqlite3
import tempfile
import time
import zipfile
from pathlib import Path

from .library import Library, Problem, SCHEMA_VERSION, digest_stream, now

FORMAT = "asset-team/1"
MAX_MANIFEST_BYTES = 64 * 1024 * 1024


def read_snapshot(path):
    db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version not in (1, 2, SCHEMA_VERSION):
            raise Problem("备份格式与当前版本不匹配。")
        if db.execute("PRAGMA quick_check").fetchone()[0]!="ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise Problem("备份资料表校验失败。")
        actual = dict(db.execute("SELECT name,type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))
        tables = ("assets","versions","uses","events","members","projects","jobs","job_log","sessions","invitations","workspace_state")
        expected = dict.fromkeys(tables,"table") | dict.fromkeys(("use_assets","use_events","job_project"),"index")
        if version >= 2:
            from .catalog import TABLES, INDEXES
            expected.update(dict.fromkeys(TABLES,"table"))
            expected.update(dict.fromkeys(INDEXES,"index"))
            # Opening older catalog backups adds these optional tables.
            for name in ("recycled_groups","quick_filters","folder_colors","imported_scene_models","imported_scene_versions","scene_model_files",
                         "imported_selection_assets","scene_origins","imported_selection_version","imported_model_version","scene_source_identity"):
                if name not in actual:
                    expected.pop(name)
        if version >= 3:
            from . import production, snapshots, storage, maintenance, handoff
            expected.update(dict.fromkeys(production.TABLES+snapshots.TABLES+storage.TABLES+maintenance.TABLES+handoff.TABLES,"table"))
            expected.update(dict.fromkeys(production.INDEXES+snapshots.INDEXES+handoff.INDEXES,"index"))
        if version>=3 and "access_keys" in actual:
            expected.update(dict.fromkeys(("access_settings","access_keys","access_branches","access_sessions","access_attempts","access_flags","owner_credentials","owner_sessions"),"table"))
            expected["access_session_key"]="index"
            if "access_issuer" in actual:
                expected["access_issuer"]="table"
        if actual!=expected:
            raise Problem("资料表结构与本软件不匹配。")
        digests = "SELECT digest FROM versions UNION SELECT preview FROM versions WHERE preview IS NOT NULL"
        if version >= 2:
            digests += " UNION SELECT digest FROM files"
        return {r[0] for r in db.execute(digests)}
    finally:
        db.close()


def write_snapshot(lib, target, progress=None):
    with tempfile.TemporaryDirectory() as temp:
        snap = Path(temp)/"library.sqlite3"
        dest = sqlite3.connect(snap)
        try:
            with lib.connect() as db:
                db.backup(dest)
            dest.execute("PRAGMA secure_delete=ON")
            dest.execute("DELETE FROM sessions")
            dest.execute("DELETE FROM invitations")
            if dest.execute("SELECT 1 FROM sqlite_master WHERE name='access_keys'").fetchone():
                if dest.execute("SELECT 1 FROM sqlite_master WHERE name='access_issuer'").fetchone():
                    dest.execute("DELETE FROM access_issuer")
                for table in ("owner_credentials","owner_sessions","access_sessions","access_attempts","access_flags","access_branches","access_keys"):
                    dest.execute("DELETE FROM "+table)
            if dest.execute("SELECT 1 FROM sqlite_master WHERE name='agent_grants'").fetchone():
                dest.execute("DELETE FROM agent_grants")
            dest.commit()
            dest.execute("PRAGMA journal_mode=DELETE")
        finally:
            dest.close()
        objects = sorted(read_snapshot(snap))
        with snap.open("rb") as db_file:
            db_digest, _ = digest_stream(db_file)
        with zipfile.ZipFile(target, "w", allowZip64=True) as archive:
            description={"format":FORMAT,"created":now(),"database_sha256":db_digest}
            with sqlite3.connect(snap) as inventory:
                if inventory.execute("PRAGMA user_version").fetchone()[0]>=3:
                    description["external_excluded"]=[dict(zip(("version_id","part_key","bytes","sha256"),r)) for r in
                        inventory.execute("SELECT version_id,part_key,bytes,sha256 FROM external_members")]
                    description["managed_objects"]=len(objects)
            inventory.close()
            manifest = json.dumps(description,ensure_ascii=False).encode("utf8")
            if len(manifest) > MAX_MANIFEST_BYTES:
                # The full external file inventory is also present in the SQLite snapshot.
                description["external_excluded_count"] = len(description.pop("external_excluded"))
                manifest = json.dumps(description,ensure_ascii=False).encode("utf8")
            archive.writestr("manifest.json", manifest)
            archive.write(snap,"library.sqlite3",compress_type=zipfile.ZIP_DEFLATED)
            for key in objects:
                try:
                    with lib.path(key).open("rb") as src, archive.open("objects/"+key,"w",force_zip64=True) as out:
                        if progress:
                            import hashlib
                            checker=hashlib.sha256()
                            while chunk:=src.read(8*1024**2):
                                out.write(chunk)
                                checker.update(chunk)
                                progress(len(chunk))
                            actual=checker.hexdigest()
                        else:
                            actual, _ = digest_stream(src,out)
                except FileNotFoundError as e:
                    raise Problem("库内有文件丢失，备份未完成。",409) from e
                if actual!=key:
                    raise Problem("库内文件与登记的摘要不符，备份未完成。",409)


def backup_file(lib, target, progress=None):
    target = Path(target).resolve()
    if target.exists():
        raise Problem("备份文件已经存在，请换一个文件名。")
    target.parent.mkdir(parents=True,exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd,"w+b") as out:
            write_snapshot(lib,out,progress)
            out.flush()
            os.fsync(out.fileno())
        if os.name=="nt":
            os.rename(temp,target)
        else:
            os.link(temp,target)
    finally:
        Path(temp).unlink(missing_ok=True)


def restore(archive_path, target, *, instance_id=None):
    target = Path(target).resolve()
    if target.exists():
        raise Problem("恢复到的新目录已经存在，请换一个目录名。")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent,prefix=".restore-") as temp:
        staged = Path(temp)/"library"
        staged.mkdir()
        dbfile = staged/"library.sqlite3"
        with zipfile.ZipFile(archive_path) as archive:
            names=archive.namelist()
            if len(set(names))!=len(names) or not {"manifest.json","library.sqlite3"}.issubset(names):
                raise Problem("请选择由资产组工作台导出的完整 ZIP 备份。")
            if archive.getinfo("manifest.json").file_size>MAX_MANIFEST_BYTES:
                raise Problem("备份说明格式无效。")
            manifest=json.loads(archive.read("manifest.json"))
            if not isinstance(manifest,dict) or manifest.get("format")!=FORMAT:
                raise Problem("备份格式不匹配。")
            with archive.open("library.sqlite3") as src, dbfile.open("wb") as dest:
                actual,_=digest_stream(src,dest)
            if actual!=manifest.get("database_sha256"):
                raise Problem("资料表摘要不符，恢复已中止。")
            keys=read_snapshot(dbfile)
            if set(names)!={"manifest.json","library.sqlite3",*("objects/"+key for key in keys)}:
                raise Problem("备份内的文件不齐全或包含额外条目。")
            lib=Library(staged,restoring=True)
            with lib.connect(write=True,maintenance=True) as db:
                db.execute("DELETE FROM write_barrier")
                db.execute("DELETE FROM agent_grants")
                db.execute("UPDATE storage_roots SET location=NULL,enabled=0")
                db.execute("UPDATE imports SET state='cancelled' WHERE state NOT IN ('committed','cancelled')")
            for key in keys:
                dest=lib.path(key)
                dest.parent.mkdir(exist_ok=True)
                with archive.open("objects/"+key) as src, dest.open("xb") as out:
                    actual,_=digest_stream(src,out)
                if actual!=key:
                    raise Problem("资产文件摘要不符，恢复已中止。")
            from .library import ident
            with lib.connect(write=True) as db:
                from .scenes import backfill_model_files
                backfill_model_files(lib, db)
                db.execute("DELETE FROM sessions")
                db.execute("DELETE FROM invitations")
                if db.execute("SELECT 1 FROM sqlite_master WHERE name='access_issuer'").fetchone():
                    db.execute("DELETE FROM access_issuer")
                for table in ("owner_credentials","owner_sessions","access_sessions","access_attempts","access_flags","access_branches","access_keys"):
                    db.execute("DELETE FROM "+table)
                db.execute("UPDATE library_identity SET instance_id=?,name=CASE WHEN name='library' THEN ? ELSE name END",
                           (instance_id or ident(),target.name))
        if target.exists():
            raise Problem("恢复目的地已经被使用。")
        for attempt in range(6):
            try:
                staged.rename(target)
                break
            except PermissionError as error:
                if getattr(error,"winerror",None) not in (5,32) or target.exists() or attempt == 5:
                    raise
                time.sleep(0.05 * (2 ** attempt))
    return target
