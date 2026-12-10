"""File locations and resumable imports. Each acknowledged offset refers to flushed bytes."""
import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

from . import catalog
from .library import Problem, choice, digest_stream, field, ident, lookup, now
from .production import ProductionError, canonical
from .snapshots import relative_name

CHUNK = 8*1024*1024
SCHEMA = """
CREATE TABLE IF NOT EXISTS storage_roots(id TEXT PRIMARY KEY, purpose TEXT NOT NULL, name TEXT NOT NULL,
 location TEXT, enabled INTEGER NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imports(id TEXT PRIMARY KEY, actor TEXT NOT NULL, mode TEXT NOT NULL,
 state TEXT NOT NULL, options BLOB NOT NULL, write_root TEXT, source_root TEXT, asset_id TEXT, version_id TEXT,
 created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS import_files(job TEXT NOT NULL REFERENCES imports(id), idx INTEGER NOT NULL,
 name TEXT NOT NULL, size INTEGER NOT NULL, digest TEXT NOT NULL, offset INTEGER NOT NULL,
 PRIMARY KEY(job,idx), UNIQUE(job,name));
CREATE TABLE IF NOT EXISTS external_members(version_id TEXT NOT NULL REFERENCES versions(id),
 part_key TEXT NOT NULL, root_id TEXT REFERENCES storage_roots(id), path TEXT, bytes INTEGER,
 sha256 TEXT, role TEXT NOT NULL, PRIMARY KEY(version_id,part_key));
"""
TABLES=("storage_roots","imports","import_files","external_members")
MARKER=".asset-team-storage-id"


def safe_path(root,name):
    name=relative_name(name)
    if name.casefold()==MARKER or name.split("/")[0].casefold()==MARKER:
        raise Problem("该名称由存储位置保留。",422)
    resolved=(root/name).resolve()
    if root not in resolved.parents:
        raise Problem("文件指向所选位置以外。",422)
    return resolved


def mounted(row):
    if not row["location"]:
        raise ProductionError("ROOT_OFFLINE","存储位置离线，请重新连接原目录。",503)
    root=Path(row["location"])
    try:
        same=(root/MARKER).read_text("ascii")==row["id"]
    except (OSError, UnicodeError):
        same=False
    if not same:
        raise ProductionError("ROOT_OFFLINE","存储位置离线或身份不符，请重连原目录。",503)
    return root


def add_root(lib,db,data, *, activate=True):
    purpose=choice(data,"purpose",("managed","external","cache","backup","workspace"))
    raw=field(data,"path",1600,required=True)
    if not Path(raw).is_absolute():
        raise Problem("请选择目录的完整路径。")
    root=Path(raw).resolve()
    if root==lib.root or root in lib.root.parents or lib.root in root.parents or not root.is_dir():
        raise Problem("请选择资料库以外的独立现有目录。",422)
    if purpose!="external" and any(root.iterdir()):
        raise Problem("此用途需要空文件夹。要读取已有素材，请选择「读取这里已有的素材」。",422)
    for row in db.execute("SELECT location FROM storage_roots WHERE location IS NOT NULL"):
        old=Path(row[0])
        if old==root or old in root.parents or root in old.parents:
            raise Problem("不同用途的位置不能重叠。",409)
    rid=ident()
    with (root/MARKER).open("x",encoding="ascii") as f:
        f.write(rid)
    if activate:
        db.execute("UPDATE storage_roots SET enabled=0 WHERE purpose=? AND ?!='external'",(purpose,purpose))
    db.execute("INSERT INTO storage_roots VALUES(?,?,?,?,?,?)",
               (rid,purpose,data.get("name") or root.name,str(root),int(activate or purpose=="external"),now()))
    return lookup(db,"storage_roots",rid)


def free_bytes(path):
    try:
        return shutil.disk_usage(path).free
    except OSError:
        return None


def locations(db):
    items = []
    for source in db.execute("SELECT * FROM storage_roots ORDER BY created, id"):
        item = dict(source)
        try:
            origin = mounted(source)
        except Problem:
            item.update(online=False, free=None)
        else:
            item.update(online=True, free=free_bytes(origin))
        items.append(item)
    return items


def selected(db,purpose):
    return db.execute("SELECT * FROM storage_roots WHERE purpose=? AND enabled=1 ORDER BY created DESC LIMIT 1",(purpose,)).fetchone()


def write_location(lib, db):
    row = selected(db, "managed")
    if row is None:
        return {"root_id": None, "path": str(lib.blobs), "online": lib.blobs.is_dir()}
    path = Path(row["location"]) / "objects" if row["location"] else None
    try:
        mounted(row)
    except ProductionError:
        online = False
    else:
        online = True
    return {"root_id": row["id"], "path": str(path) if path else None, "online": online}


def select_write_location(lib, db, root_id):
    """Change the destination for new writes. Existing files retain their paths."""
    if root_id is not None:
        if not isinstance(root_id, str) or not root_id:
            raise Problem("请选择已登记的文件存储位置。", 422)
        row = lookup(db, "storage_roots", root_id)
        if row["purpose"] != "managed":
            raise Problem("只有保存库文件的位置可以设为默认写入。", 422)
        mounted(row)
    db.execute("UPDATE storage_roots SET enabled=CASE WHEN id=? THEN 1 ELSE 0 END WHERE purpose='managed'",
               (root_id,))
    return write_location(lib, db)


def write_folder(lib,db,rid=None):
    row=lookup(db,"storage_roots",rid) if rid else None
    folder=mounted(row)/"objects" if row else lib.blobs
    folder.mkdir(exist_ok=True)
    return folder


def object_dir(lib,db,job):
    return write_folder(lib,db,job["write_root"])


def staging(lib,db,job,idx):
    folder=object_dir(lib,db,job)/".transfers"/job["id"]
    folder.mkdir(parents=True,exist_ok=True)
    return folder/str(idx)


def ensure_space(path,needed):
    free=shutil.disk_usage(path).free
    if free<needed:
        raise ProductionError("SPACE_INSUFFICIENT","剩余空间不足，请增加空间后继续。",507,{"required":needed,"free":free})


def details(db,key,actor):
    j=lookup(db,"imports",key)
    if j["actor"]!=actor:
        raise Problem("找不到这项作业。",404)
    j["options"]=json.loads(j["options"])
    j["files"]=[dict(r) for r in db.execute("SELECT idx,name,size,digest,offset FROM import_files WHERE job=? ORDER BY idx",(key,))]
    return j


def create(lib,db,data,actor,local):
    mode=choice(data,"source_mode",("managed","referenced","source_only"))
    root=None
    if data.get("root_id"):
        if not local:raise Problem("远端客户端不能指定主机文件。",403)
        root=lookup(db,"storage_roots",data["root_id"])
        if root["purpose"]!="external":raise Problem("请选择外部素材位置。",422)
        mounted(root)
    if mode=="referenced" and not root:raise Problem("请先登记外部位置。")
    if mode=="source_only" and not field(data,"source",1500,required=True):
        raise Problem("请填写出处。")
    files=data.get("files",[])
    if not isinstance(files,list) or not files and mode!="source_only":raise Problem("请添加文件。")
    key=ident()
    opts={k:data[k] for k in ("name","kind","folder","tags","description","note","source","asset_id","rev","role","locale","range") if k in data}
    if not opts.get("asset_id"):field(opts,"name",140,required=True)
    if opts.get("kind"):catalog.validate_kind(opts["kind"])
    write_root=selected(db,"managed")
    dest=write_folder(lib,db,write_root["id"] if write_root else None)
    rows=[];names=set()
    for idx,entry in enumerate(files):
        if not isinstance(entry,dict):raise Problem("文件条目无效。")
        name=relative_name(entry.get("name"))
        if name.casefold() in names:raise Problem("目录内有重名文件。",422)
        names.add(name.casefold())
        size=entry.get("size")
        digest=entry.get("sha256","")
        if type(size) is not int or size<0 or size>2**63-1:raise Problem("文件大小无效。")
        if not isinstance(digest,str) or len(digest)!=64 or any(c not in "0123456789abcdef" for c in digest):
            raise Problem("请提供文件的 SHA-256。")
        rows.append((key,idx,name,size,digest,0))
    if any("/".join(p.split("/")[:i]) in names for p in names for i in range(1,len(p.split("/")))):
        raise Problem("文件路径与目录名冲突。",422)
    if mode=="managed":
        reserved=db.execute("""SELECT COALESCE(sum(f.size-f.offset),0) FROM import_files f JOIN imports j
        ON j.id=f.job WHERE j.mode='managed' AND j.state IN ('running','paused') AND j.write_root IS ?""",
                            (write_root["id"] if write_root else None,)).fetchone()[0]
        ensure_space(dest,reserved+sum(r[3] for r in rows))
    db.execute("INSERT INTO imports VALUES(?,?,?,'running',?,?,?,NULL,NULL,?)",
               (key,actor,mode,canonical(opts),write_root["id"] if write_root else None,root["id"] if root else None,now()))
    db.executemany("INSERT INTO import_files VALUES(?,?,?,?,?,?)",rows)
    return details(db,key,actor)


def chunk(lib,db,key,idx,offset,body,digest,actor):
    job=lookup(db,"imports",key)
    if job["actor"]!=actor:raise Problem("找不到这项作业。",404)
    row=db.execute("SELECT * FROM import_files WHERE job=? AND idx=?",(key,idx)).fetchone()
    if not row:raise Problem("找不到这个传输文件。",404)
    if job["state"]!="running" or job["mode"]!="managed":raise Problem("当前作业不接受文件块。",409)
    if not body or len(body)>CHUNK or offset+len(body)>row["size"]:raise Problem("文件块长度超出范围。",413)
    if hashlib.sha256(body).hexdigest()!=digest:raise ProductionError("SOURCE_CHANGED","文件块摘要不符，请重新读取。")
    path=staging(lib,db,job,idx)
    current=row["offset"]
    if offset<current and offset+len(body)<=current and path.exists():
        with path.open("rb") as f:
            f.seek(offset)
            if f.read(len(body))==body:return {"offset":current}
    if offset!=current:
        raise ProductionError("OFFSET_MISMATCH","请从已确认的位置继续。",detail={"expected_offset":current})
    ensure_space(path.parent,len(body))
    with path.open("r+b" if path.exists() else "w+b") as f:
        f.seek(0,2)
        if f.tell()<current:raise ProductionError("SOURCE_CHANGED","暂存内容缺失，请取消并新建传输。")
        f.seek(offset);f.write(body);f.truncate();f.flush();os.fsync(f.fileno())
    db.execute("UPDATE import_files SET offset=? WHERE job=? AND idx=?",(offset+len(body),key,idx))
    return {"offset":offset+len(body)}


def commit(lib,db,key,actor):
    job=details(db,key,actor)
    if job["state"]=="committed":return job
    if job["state"]!="running":raise Problem("请先恢复作业。",409)
    opts=job["options"]
    if opts.get("asset_id"):catalog.require_live(db,opts["asset_id"],opts.get("rev"))
    root=mounted(lookup(db,"storage_roots",job["source_root"])) if job["source_root"] else None
    dest=object_dir(lib,db,job)
    rows=[];external=[]
    for f in job["files"]:
        if root:
            src=safe_path(root,f["name"])
        else:
            if f["offset"]!=f["size"]:raise Problem("文件尚未传输完毕。",409)
            src=staging(lib,db,job,f["idx"])
            if f["size"]==0:src.touch(exist_ok=True)
        try:
            with src.open("rb") as stream:
                if job["mode"]=="managed":
                    final=dest/f["digest"][:2]/f["digest"]
                    final.parent.mkdir(exist_ok=True)
                    # Keep uploaded parts intact until the transaction commits, so retries remain possible.
                    if not final.exists():
                        if root:
                            with tempfile.NamedTemporaryFile(dir=dest,delete=False) as out:
                                tmp=Path(out.name)
                                try:
                                    value=digest_stream(stream,out)
                                    out.flush();os.fsync(out.fileno())
                                except BaseException:
                                    out.close();tmp.unlink(missing_ok=True);raise
                            try:
                                if value!=(f["digest"],f["size"]):raise ProductionError("SOURCE_CHANGED","原件已变化，请重建清单。")
                                os.replace(tmp,final)
                            finally:tmp.unlink(missing_ok=True)
                        else:
                            if digest_stream(stream)!=(f["digest"],f["size"]):raise ProductionError("SOURCE_CHANGED","暂存文件摘要不符。")
                            try:os.link(src,final)
                            except OSError:
                                with tempfile.NamedTemporaryFile(dir=final.parent,delete=False) as handle:
                                    temporary=Path(handle.name)
                                try:
                                    shutil.copyfile(src,temporary)
                                    with temporary.open("rb") as copied:
                                        if digest_stream(copied)!=(f["digest"],f["size"]):
                                            raise ProductionError("SOURCE_CHANGED","写入目标盘后摘要不符。")
                                    os.replace(temporary,final)
                                finally:
                                    temporary.unlink(missing_ok=True)
                    with final.open("rb") as saved:
                        verified=digest_stream(saved)
                    if root:
                        stream.seek(0)
                        if digest_stream(stream)!=verified:raise ProductionError("SOURCE_CHANGED","原件已变化，请重建清单。")
                else:verified=digest_stream(stream)
        except FileNotFoundError:
            raise ProductionError("DEPENDENCY_MISSING","文件缺失，检查原位置后继续。",422,{"name":f["name"]}) from None
        if verified!=(f["digest"],f["size"]):raise ProductionError("SOURCE_CHANGED","文件校验失败，请重新核对。")
        if job["mode"]=="managed":
            rows.append(dict(name=f["name"],digest=f["digest"],size=f["size"],source=str(src) if root else None))
        else:
            external.append(f)
    if job["mode"]!="managed":
        import io
        descriptor=canonical({"source_mode":job["mode"],"source":opts.get("source",""),
                              "members":[{"name":f["name"],"sha256":f["digest"],"bytes":f["size"]} for f in external]})
        digest,size=lib.store(io.BytesIO(descriptor))
        rows=[dict(name="原件位置说明.json",digest=digest,size=size,source=None)]
    if external and not opts.get("kind"):
        opts["kind"]=catalog.kind_for(external[0]["name"])
    if opts.get("asset_id"):
        asset=opts["asset_id"]
        version=catalog.make_version(lib,db,asset,rows,opts.get("note",""))
    else:
        asset=catalog.create(lib,db,opts,rows)
        version=db.execute("SELECT id FROM versions WHERE asset=? ORDER BY num DESC LIMIT 1",(asset,)).fetchone()[0]
    for f in external:
        db.execute("INSERT INTO external_members VALUES(?,?,?,?,?,?,?)",
                   (version,f["name"],job["source_root"],f["name"],f["size"],f["digest"],opts.get("role","original")))
    db.execute("""INSERT INTO asset_traits(asset_id,aliases,purpose,locale,role,availability)
               VALUES(?,?,?,?,?,?) ON CONFLICT(asset_id) DO UPDATE SET
               availability=excluded.availability,
               role=CASE WHEN excluded.role='' THEN asset_traits.role ELSE excluded.role END,
               locale=CASE WHEN excluded.locale='' THEN asset_traits.locale ELSE excluded.locale END""",
               (asset,"","",opts.get("locale",""),opts.get("role",""),job["mode"]))
    db.execute("UPDATE imports SET state='committed',asset_id=?,version_id=? WHERE id=?",(asset,version,key))
    db.execute("UPDATE import_files SET offset=size WHERE job=?",(key,))
    catalog.reindex(db,asset)
    return details(db,key,actor)

