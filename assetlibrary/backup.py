"""Create consistent library snapshots and restore into a new directory."""
import json
import os
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from .library import Library, Problem, SCHEMA_VERSION, digest_stream, now

FORMAT = "asset-team/1"


def read_snapshot(path):
    db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
            raise Problem("备份格式与当前版本不匹配。")
        if db.execute("PRAGMA quick_check").fetchone()[0]!="ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise Problem("备份资料表校验失败。")
        actual = dict(db.execute("SELECT name,type FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))
        tables = ("assets","versions","uses","events","members","projects","jobs","job_log","sessions","invitations","workspace_state")
        expected = dict.fromkeys(tables,"table") | dict.fromkeys(("use_assets","use_events","job_project"),"index")
        if actual!=expected:
            raise Problem("资料表结构与本软件不匹配。")
        return {r[0] for r in db.execute("SELECT digest FROM versions UNION SELECT preview FROM versions WHERE preview IS NOT NULL")}
    finally:
        db.close()


def write_snapshot(lib, target):
    with tempfile.TemporaryDirectory() as temp:
        snap = Path(temp)/"library.sqlite3"
        dest = sqlite3.connect(snap)
        try:
            with lib.connect() as db:
                db.backup(dest)
            dest.execute("PRAGMA secure_delete=ON")
            dest.execute("DELETE FROM sessions")
            dest.execute("DELETE FROM invitations")
            dest.commit()
            dest.execute("PRAGMA journal_mode=DELETE")
        finally:
            dest.close()
        objects = sorted(read_snapshot(snap))
        with snap.open("rb") as db_file:
            db_digest, _ = digest_stream(db_file)
        with zipfile.ZipFile(target, "w", allowZip64=True) as archive:
            archive.writestr("manifest.json", json.dumps({"format":FORMAT,"created":now(),"database_sha256":db_digest}))
            archive.write(snap,"library.sqlite3",compress_type=zipfile.ZIP_DEFLATED)
            for key in objects:
                try:
                    with lib.path(key).open("rb") as src, archive.open("objects/"+key,"w",force_zip64=True) as out:
                        actual, _ = digest_stream(src,out)
                except FileNotFoundError as e:
                    raise Problem("库内有文件丢失，备份未完成。",409) from e
                if actual!=key:
                    raise Problem("库内文件与登记的摘要不符，备份未完成。",409)


def backup_file(lib, target):
    target = Path(target).resolve()
    if target.exists():
        raise Problem("备份文件已经存在，请换一个文件名。")
    target.parent.mkdir(parents=True,exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=target.parent)
    try:
        with os.fdopen(fd,"w+b") as out:
            write_snapshot(lib,out)
            out.flush()
            os.fsync(out.fileno())
        if os.name=="nt":
            os.rename(temp,target)
        else:
            os.link(temp,target)
    finally:
        Path(temp).unlink(missing_ok=True)


def restore(archive_path, target):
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
            if archive.getinfo("manifest.json").file_size>32768:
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
            lib=Library(staged)
            for key in keys:
                dest=lib.path(key)
                dest.parent.mkdir(exist_ok=True)
                with archive.open("objects/"+key) as src, dest.open("xb") as out:
                    actual,_=digest_stream(src,out)
                if actual!=key:
                    raise Problem("资产文件摘要不符，恢复已中止。")
        if target.exists():
            raise Problem("恢复目的地已经被使用。")
        staged.rename(target)
    return target
