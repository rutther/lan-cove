"""Agent handoff, catalog facets, host observations and version-scoped rights."""
import hashlib
import json
import secrets
import time

from .library import Problem, lookup, now, ident, field, choice
from .production import ProductionError, canonical

SCHEMA="""
CREATE TABLE IF NOT EXISTS asset_traits(asset_id TEXT PRIMARY KEY REFERENCES assets(id),
 aliases TEXT NOT NULL, purpose TEXT NOT NULL, locale TEXT NOT NULL, role TEXT NOT NULL, availability TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS host_receipts(id TEXT PRIMARY KEY,work_id TEXT NOT NULL REFERENCES works(id),
 shot_id TEXT REFERENCES shots(id),snapshot_id TEXT REFERENCES work_versions(id),revision INTEGER NOT NULL,
 evidence TEXT NOT NULL,coverage TEXT NOT NULL,actor TEXT NOT NULL,created TEXT NOT NULL,payload BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS receipt_items(receipt_id TEXT NOT NULL REFERENCES host_receipts(id),
 version_id TEXT NOT NULL REFERENCES versions(id),member TEXT NOT NULL,role TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS receipt_version ON receipt_items(version_id,member,role);
CREATE TABLE IF NOT EXISTS rights_history(seq INTEGER PRIMARY KEY,version_id TEXT NOT NULL REFERENCES versions(id),
 audience TEXT NOT NULL,source_download TEXT NOT NULL,basis TEXT NOT NULL,actor TEXT NOT NULL,created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS agent_grants(id TEXT PRIMARY KEY,hash TEXT NOT NULL UNIQUE,project_id TEXT NOT NULL REFERENCES projects(id),
 allow_receipts INTEGER NOT NULL,expires INTEGER NOT NULL,revoked INTEGER NOT NULL DEFAULT 0);
"""
TABLES=("asset_traits","host_receipts","receipt_items","rights_history","agent_grants")
INDEXES=("receipt_version",)


def grant(db,data):
    project=lookup(db,"projects",data.get("project_id"))
    seconds=data.get("seconds",3600)
    if type(seconds) is not int or not 0<seconds<=86400:raise Problem("凭据有效期为 1 秒至 24 小时。")
    key=ident();secret=secrets.token_urlsafe(40)
    db.execute("INSERT INTO agent_grants VALUES(?,?,?,?,?,0)",(key,hashlib.sha256(secret.encode()).hexdigest(),project["id"],
               int(data.get("allow_receipts") is True),int(time.time())+seconds))
    return {"id":key,"token":secret,"expires_in":seconds}


def resolve_grant(db,secret):
    row=db.execute("SELECT * FROM agent_grants WHERE hash=? AND revoked=0 AND expires>?",
                   (hashlib.sha256(secret.encode()).hexdigest(),int(time.time()))).fetchone()
    if not row:raise Problem("代理凭据已失效。",401)
    return dict(row)


def receipt(db,data,actor):
    w=lookup(db,"works",data.get("work_id"))
    sid=data.get("snapshot_id")
    if sid and lookup(db,"work_versions",sid)["work_id"]!=w["id"]:raise Problem("版本不属于作品。",422)
    shot=lookup(db,"shots",data.get("shot_id"))
    if shot["work_id"]!=w["id"]:raise Problem("镜头不属于作品。",422)
    if not sid and data.get("expected_rev")!=w["rev"]:raise ProductionError("REV_CONFLICT","工作修订已变化。")
    evidence=choice(data,"evidence",("planned","declared","observed"))
    coverage=field(data,"coverage",1500,required=True)
    members=data.get("members")
    if not isinstance(members,list) or not members:raise Problem("请提供有依据的使用项。")
    key=ident()
    db.execute("INSERT INTO host_receipts VALUES(?,?,?,?,?,?,?,?,?,?)",
               (key,w["id"],shot["id"],sid,w["rev"],evidence,coverage,actor,now(),canonical(data)))
    for item in members:
        if not isinstance(item,dict):raise Problem("成员格式错误。")
        vid=item.get("version_id");name=field(item,"part_key",600,required=True)
        f=db.execute("SELECT digest FROM files WHERE version=? AND name=? UNION SELECT sha256 FROM external_members WHERE version_id=? AND part_key=?",
                     (vid,name,vid,name)).fetchone()
        if not f or (evidence=="observed" and item.get("sha256")!=f[0]):
            raise ProductionError("SOURCE_CHANGED","观察到的文件与所填版本不相符。")
        db.execute("INSERT INTO receipt_items VALUES(?,?,?,?)",(key,vid,name,field(item,"role",100,required=True)))
    return {"id":key,"work_id":w["id"],"coverage":coverage}


def rights(db,vid):
    v=lookup(db,"versions",vid)
    row=db.execute("SELECT * FROM rights_history WHERE version_id=? ORDER BY seq DESC LIMIT 1",(vid,)).fetchone()
    return dict(row) if row else {"version_id":vid,"audience":v["rights"],"source_download":"team","basis":""}


def add_rights(db,vid,data,actor):
    lookup(db,"versions",vid)
    audience=choice(data,"audience",("public","internal","unknown"))
    download=choice(data,"source_download",("team","owner"))
    db.execute("INSERT INTO rights_history(version_id,audience,source_download,basis,actor,created) VALUES(?,?,?,?,?,?)",
               (vid,audience,download,field(data,"basis",1500,required=True),actor,now()))
    return dict(rights(db,vid),id=vid)


def member_allowed(db,vid,actor):
    if actor["role"]!="lead" and rights(db,vid)["source_download"]=="owner":
        raise Problem("该账号没有源文件取件权限。",403)

