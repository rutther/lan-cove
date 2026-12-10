"""Freeze managed catalog members and register a delivery against their exact versions."""
import hashlib
import json
import os
import tempfile
import time
import unicodedata
from functools import lru_cache
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

from .library import Problem, choice, digest_stream, field, ident, lookup, now
from .production import ProductionError, canonical, expect_revision, work

SCHEMA = """
CREATE TABLE IF NOT EXISTS work_versions(
 id TEXT PRIMARY KEY, work_id TEXT NOT NULL REFERENCES works(id), seq INTEGER NOT NULL,
 parent_id TEXT REFERENCES work_versions(id), note TEXT NOT NULL, manifest BLOB NOT NULL, digest TEXT NOT NULL,
 actor TEXT NOT NULL, created TEXT NOT NULL, UNIQUE(work_id,seq));
CREATE TABLE IF NOT EXISTS snapshot_members(
 snapshot_id TEXT NOT NULL REFERENCES work_versions(id), mount TEXT NOT NULL,
 version_id TEXT NOT NULL REFERENCES versions(id), ordinal INTEGER NOT NULL,
 role TEXT NOT NULL, PRIMARY KEY(snapshot_id,mount), FOREIGN KEY(version_id,ordinal) REFERENCES files(version,ordinal));
CREATE INDEX IF NOT EXISTS snapshot_usage ON snapshot_members(version_id,ordinal,role);
CREATE TABLE IF NOT EXISTS work_reviews(
 seq INTEGER PRIMARY KEY, snapshot_id TEXT NOT NULL UNIQUE REFERENCES work_versions(id),
 decision TEXT NOT NULL, note TEXT NOT NULL, actor TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS delivery_checks(
 id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES work_versions(id), options TEXT NOT NULL,
 actor TEXT NOT NULL, rev INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS deliveries(
 seq INTEGER PRIMARY KEY,id TEXT NOT NULL UNIQUE,snapshot_id TEXT NOT NULL REFERENCES work_versions(id),
 locale TEXT NOT NULL,channel TEXT NOT NULL,recipient TEXT NOT NULL,scope TEXT NOT NULL,audience TEXT NOT NULL,
 delivered_at TEXT NOT NULL,recorded_at TEXT NOT NULL,actor TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS withdrawals(
 id TEXT PRIMARY KEY,delivery_id TEXT NOT NULL UNIQUE REFERENCES deliveries(id),
 reason TEXT NOT NULL,actor TEXT NOT NULL,created TEXT NOT NULL);
"""
TABLES = ("work_versions","snapshot_members","work_reviews","delivery_checks","deliveries","withdrawals")
INDEXES = ("snapshot_usage",)
READINESS = {"playback","editing","distribution"}


def relative_name(value):
    if not isinstance(value,str):
        raise Problem("需要相对文件路径。")
    value = unicodedata.normalize("NFC",value.replace("\\","/"))
    if value.split("/")[0].casefold() in {".asset-team.json",".asset-team-storage-id"}:
        raise Problem("文件名与资料库定位文件冲突。",422)
    for part in value.split("/"):
        if (not part or part in (".","..") or part.endswith((" ",".")) or PureWindowsPath(part).is_reserved()
                or len(part)>220 or any(ord(c)<32 or c in '<>:"|?*' for c in part)):
            raise Problem("包内路径含无效名称或越界。",422)
    return value


def member(db, item):
    version = lookup(db,"versions",item.get("version_id"))
    origin=db.execute("SELECT mode FROM imports WHERE version_id=? AND state='committed'",(version["id"],)).fetchone()
    if origin and origin["mode"]=="source_only":
        raise Problem("此版仅登记出处，请补入原件后再选入作品。",422)
    if version["asset"]!=item.get("asset_id"):
        raise Problem("素材和指定版本不匹配。",422)
    row = db.execute("SELECT * FROM files WHERE version=? AND name=?",(version["id"],item.get("part_key"))).fetchone()
    ext = db.execute("SELECT * FROM external_members WHERE version_id=? AND part_key=?",(version["id"],item.get("part_key"))).fetchone()
    if row is None and ext is None:
        raise Problem("缺少选定的版本文件。",422)
    required = item.get("required_for")
    if not isinstance(required,list) or not required or not all(isinstance(r,str) and r in READINESS for r in required):
        raise Problem("请指定文件用于观看、编辑或交付。",422)
    if ext:
        return dict(mount=relative_name(item.get("mount")),asset_id=version["asset"],version_id=version["id"],
                    part_key=ext["part_key"],role=field(item,"role",100,required=True),source_kind="referenced",
                    bytes=ext["bytes"],sha256=ext["sha256"],ordinal=0,required_for=sorted(set(required)))
    return dict(mount=relative_name(item.get("mount")),asset_id=version["asset"],version_id=version["id"],
                part_key=row["name"],role=field(item,"role",100,required=True),source_kind="managed",
                bytes=row["size"],sha256=row["digest"],ordinal=row["ordinal"],required_for=sorted(set(required)))


def checked_shots(db,key,bindings,paths):
    if not isinstance(bindings,list) or not all(isinstance(b,dict) for b in bindings):
        raise Problem("镜头绑定格式无效。")
    by_id = {b.get("shot_id"):b for b in bindings}
    shots = work(db,key)["shots"]
    if len(by_id)!=len(bindings) or set(by_id)-{s["id"] for s in shots}:
        raise Problem("镜头标识重复或来自另一作品。",422)
    result = []
    for s in shots:
        b = by_id.get(s["id"],{})
        mounts = b.get("mounts",[])
        if not isinstance(mounts,list) or not all(isinstance(m,str) and m in paths for m in mounts):
            raise Problem("镜头引用了清单中不存在的文件。",422)
        slot = dict(shot_id=s["id"],name=s["name"],order=s["position"],mounts=mounts)
        if "timebase" in b:
            base = b["timebase"]
            if (not isinstance(base,dict) or any(type(base.get(k)) is not int or base[k]<=0 for k in ("num","den"))
                    or any(type(b.get(k)) is not int for k in ("in_tick","out_tick"))
                    or not 0<=b["in_tick"]<b["out_tick"]):
                raise Problem("镜头时码范围无效。",422)
            slot.update(timebase=base,in_tick=b["in_tick"],out_tick=b["out_tick"])
        for prop in ("overrides","coverage","evidence"):
            if prop in b:
                slot[prop]=b[prop]
        result.append(slot)
    return result


def freeze(lib,db,key,data,actor):
    record = expect_revision(db,key,data)
    parent = data.get("parent_snapshot_id")
    if parent and lookup(db,"work_versions",parent)["work_id"]!=key:
        raise Problem("父版本属于另一作品。",422)
    source = data
    if parent and "files" not in data:
        source = json.loads(lookup(db,"work_versions",parent)["manifest"])
    raw = source.get("files")
    if not isinstance(raw,list) or not raw or not all(isinstance(i,dict) for i in raw):
        raise Problem("请添加本版的观看件和所需依赖。",422)
    entries = sorted((member(db,i) for i in raw),key=lambda i:i["mount"])
    paths = {i["mount"] for i in entries}
    names = {p.casefold() for p in paths}
    if len(names)!=len(entries) or any("/".join(p.split("/")[:j]) in names for p in names for j in range(1,len(p.split("/")))):
        raise Problem("包内路径重名或与目录冲突。",422)
    entry = relative_name(source.get("entry"))
    if not any(i["mount"]==entry and "playback" in i["required_for"] for i in entries):
        raise Problem("观看入口未列入播放所需文件。",422)
    sid = ident()
    number = db.execute("SELECT COALESCE(MAX(seq),0)+1 FROM work_versions WHERE work_id=?",(key,)).fetchone()[0]
    if source is not data:
        shots=source["shots"]
    else:
        shots=checked_shots(db,key,data.get("shots",[]),paths)
    manifest = dict(schema="asset-team.work/1",library_id=db.execute("SELECT library_id FROM library_identity").fetchone()[0],
                    work_id=key,snapshot_id=sid,label=data.get("label") or f"{record['name']} V{number:03d}",
                    entry=entry,files=entries,shots=shots)
    if parent:
        manifest["parent_snapshot_id"]=parent
    for prop in ("host","coverage","render_settings","source_rights_ref"):
        if prop in source:
            manifest[prop]=source[prop]
    raw_manifest=canonical(manifest)
    digest=hashlib.sha256(raw_manifest).hexdigest()
    db.execute("INSERT INTO work_versions VALUES(?,?,?,?,?,?,?,?,?)",
               (sid,key,number,parent,field(data,"note",1500),raw_manifest,digest,actor,now()))
    db.executemany("INSERT INTO snapshot_members VALUES(?,?,?,?,?)",
                   ((sid,i["mount"],i["version_id"],i["ordinal"],i["role"]) for i in entries))
    db.execute("UPDATE works SET rev=rev+1 WHERE id=?",(key,))
    return {"id":sid,"seq":number,"digest":digest,"rev":record["rev"]+1}


def member_path(lib,f):
    if f["source_kind"]=="managed":
        return lib.path(f["sha256"])
    from .storage import mounted,safe_path
    with lib.connect() as db:
        row=db.execute("SELECT * FROM external_members WHERE version_id=? AND part_key=?",(f["version_id"],f["part_key"])).fetchone()
        if not row:
            raise ProductionError("DEPENDENCY_MISSING","外部原件登记缺失。",422)
        return safe_path(mounted(lookup(db,"storage_roots",row["root_id"])),row["path"])


@lru_cache(maxsize=2048)
def _observed_bytes(path, fingerprint):
    with path.open("rb") as stream:
        return digest_stream(stream)


def inspect_files(lib,manifest,fresh=False):
    failures=[]
    for f in manifest["files"]:
        try:
            path=member_path(lib,f)
            st=path.stat()
            fingerprint=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
            if fresh:
                with path.open("rb") as stream:
                    observed=digest_stream(stream)
            else:
                observed=_observed_bytes(path,fingerprint)
            valid=observed==(f["sha256"],f["bytes"])
        except (OSError,Problem):
            valid = False
        if not valid:
            failures.append({"mount":f["mount"],"required_for":f["required_for"]})
    def ready(role):
        return any(role in f["required_for"] for f in manifest["files"]) and not any(role in f["required_for"] for f in failures)
    return {"playable":ready("playback"),"editable":ready("editing"),"missing":failures,"verified_at":now()}


def detail(lib,db,sid,fresh=False):
    snap=lookup(db,"work_versions",sid)
    manifest=json.loads(snap.pop("manifest"))
    review=db.execute("SELECT * FROM work_reviews WHERE snapshot_id=?",(sid,)).fetchone()
    return dict(snap,manifest=manifest,review=dict(review) if review else None,availability=inspect_files(lib,manifest,fresh))


def review(db,sid,data,actor):
    snap=lookup(db,"work_versions",sid)
    expect_revision(db,snap["work_id"],data)
    decision=choice(data,"decision",("approve","return"))
    note=field(data,"note",1500,required=decision=="return")
    if db.execute("SELECT 1 FROM work_reviews WHERE snapshot_id=?",(sid,)).fetchone():
        raise ProductionError("REV_CONFLICT","该候选已有审看结论。请从原版创建新候选。")
    db.execute("INSERT INTO work_reviews(snapshot_id,decision,note,actor,created) VALUES(?,?,?,?,?)",
               (sid,decision,note,actor,now()))
    db.execute("UPDATE works SET rev=rev+1 WHERE id=?",(snap["work_id"],))
    return {"id":sid,"decision":decision}


def requirements(lib,db,sid,options):
    result=detail(lib,db,sid,fresh=True)
    if not result["review"] or result["review"]["decision"]!="approve":
        raise ProductionError("REVIEW_REQUIRED","请选择已通过审看的固定版本。",422)
    check=result["availability"]
    needed={"playback","distribution"}
    if options["scope"]=="editable":
        needed.add("editing")
    missing=[f["mount"] for f in check["missing"] if needed.intersection(f["required_for"])]
    if missing or not check["playable"] or ("editing" in needed and not check["editable"]):
        raise ProductionError("DEPENDENCY_MISSING","交付所需文件缺失或损坏，请恢复文件后重验。",422,{"missing":missing})
    if options["audience"]=="public":
        for f in result["manifest"]["files"]:
            from .handoff import rights
            if needed.intersection(f["required_for"]) and rights(db,f["version_id"])["audience"]!="public":
                raise ProductionError("RIGHTS_UNKNOWN","该文件没有公开分发许可。",422,{"mount":f["mount"]})
    return result


def preflight(lib,db,data,actor):
    opts={k:field(data,k,100,required=True) for k in ("locale","channel")}
    opts.update(scope=choice(data,"scope",("playable","editable")),audience=choice(data,"audience",("internal","public")))
    snap=requirements(lib,db,data.get("snapshot_id"),opts)
    rev=lookup(db,"works",snap["work_id"])["rev"]
    key=ident()
    db.execute("INSERT INTO delivery_checks VALUES(?,?,?,?,?,?)",(key,snap["id"],canonical(opts),actor,rev,int(time.time())+300))
    return {"id":key,"rev":rev,"availability":snap["availability"]}


def deliver(lib,db,data,actor):
    check=lookup(db,"delivery_checks",data.get("preflight_id"))
    if check["actor"]!=actor or check["expires"]<time.time():
        raise ProductionError("PREFLIGHT_EXPIRED","请重新核验本次交付。")
    opts=json.loads(check["options"])
    snap=requirements(lib,db,check["snapshot_id"],opts)
    record=expect_revision(db,snap["work_id"],data)
    if record["rev"]!=check["rev"]:
        raise ProductionError("REV_CONFLICT","自预检后作品已有更新，请重新核验。")
    try:
        date=datetime.fromisoformat(data["delivered_at"].replace("Z","+00:00"))
        if date.tzinfo is None:raise ValueError()
    except (KeyError,ValueError,AttributeError):
        raise Problem("实际交付时间需要包含时区。") from None
    key=ident()
    db.execute("""INSERT INTO deliveries(id,snapshot_id,locale,channel,recipient,scope,audience,
               delivered_at,recorded_at,actor) VALUES(?,?,?,?,?,?,?,?,?,?)""",
               (key,snap["id"],opts["locale"],opts["channel"],field(data,"recipient",180,required=True),opts["scope"],
                opts["audience"],date.astimezone(timezone.utc).isoformat(timespec="microseconds"),now(),actor))
    db.execute("UPDATE works SET rev=rev+1 WHERE id=?",(snap["work_id"],))
    return {"id":key,"snapshot_id":snap["id"],"rev":record["rev"]+1}


def history(db,work_id,locale="",channel="",last=False):
    lookup(db,"works",work_id)
    return [dict(row) for row in db.execute("""SELECT d.*,s.seq AS version_number,x.reason AS withdrawn
        FROM deliveries d JOIN work_versions s ON s.id=d.snapshot_id LEFT JOIN withdrawals x ON x.delivery_id=d.id
        WHERE s.work_id=? AND (?='' OR d.locale=?) AND (?='' OR d.channel=?) AND (?=0 OR x.id IS NULL)
        ORDER BY d.delivered_at DESC,d.seq DESC LIMIT ?""",(work_id,locale,locale,channel,channel,int(last),1 if last else -1))]


def withdraw(db,key,data,actor):
    delivery=lookup(db,"deliveries",key)
    work_id=lookup(db,"work_versions",delivery["snapshot_id"])["work_id"]
    record=expect_revision(db,work_id,data)
    if db.execute("SELECT 1 FROM withdrawals WHERE delivery_id=?",(key,)).fetchone():
        raise ProductionError("REV_CONFLICT","该交付已撤回。")
    db.execute("INSERT INTO withdrawals VALUES(?,?,?,?,?)",(ident(),key,field(data,"reason",600,required=True),actor,now()))
    db.execute("UPDATE works SET rev=rev+1 WHERE id=?",(work_id,))
    return {"id":key,"rev":record["rev"]+1}


def checkout(lib,manifest,target,server=None):
    target=Path(target)
    if not target.is_absolute() or target.exists() or not target.parent.is_dir():
        raise Problem("请选择已存在父目录中的新工作目录。",409)
    root=target.resolve()
    if root==lib.root or lib.root in root.parents:
        raise Problem("请把工作副本放在资料库目录外。",422)
    with tempfile.TemporaryDirectory(dir=root.parent,prefix=".asset-checkout-") as temp:
        staged=Path(temp)/"work"
        staged.mkdir()
        for f in manifest["files"]:
            out=staged/relative_name(f["mount"])
            out.parent.mkdir(parents=True,exist_ok=True)
            try:
                with member_path(lib,f).open("rb") as src,out.open("xb") as dest:
                    actual=digest_stream(src,dest)
            except (FileNotFoundError,Problem):
                actual=None
            if actual!=(f["sha256"],f["bytes"]):
                raise ProductionError("DEPENDENCY_MISSING","无法恢复完整工作副本。",422,{"mount":f["mount"]})
        locator={k:manifest[k] for k in ("library_id","work_id","snapshot_id")}
        if server:
            locator["server"]=server
        with (staged/".asset-team.json").open("x",encoding="utf8") as file:
            json.dump(locator,file)
        if root.exists():
            raise Problem("恢复目标已被占用。",409)
        os.rename(staged,root)
    return {"id":manifest["snapshot_id"],"entry":str(root/manifest["entry"])}


def dependency_page(db, snapshot, mount):
    rows = db.execute("""SELECT w.id AS work_id,w.name AS work_name,s.id AS snapshot_id,
               s.seq,v.asset,v.id AS version_id,v.num,m.ordinal,m.mount,
               CASE WHEN EXISTS(SELECT 1 FROM external_members e WHERE e.version_id=v.id)
               THEN (SELECT json_extract(j.value,'$.part_key') FROM json_each(s.manifest,'$.files') j
                 WHERE json_extract(j.value,'$.mount')=m.mount AND json_extract(j.value,'$.source_kind')='referenced')
               END AS external_part
        FROM snapshot_members m JOIN work_versions s ON s.id=m.snapshot_id
        JOIN works w ON w.id=s.work_id JOIN versions v ON v.id=m.version_id
        WHERE (s.id,m.mount)>(?,?) ORDER BY s.id,m.mount LIMIT 501""",
        (snapshot, mount)).fetchall()
    return {"items":[dict(r) for r in rows[:500]],
            "next": [rows[499]["snapshot_id"],rows[499]["mount"]] if len(rows)>500 else None}
