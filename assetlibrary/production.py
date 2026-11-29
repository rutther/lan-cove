"""Production records share the existing catalog and transaction boundary."""
import json
from hashlib import sha256

from .library import Problem, field, ident, lookup, now

SCHEMA = """
CREATE TABLE IF NOT EXISTS library_identity(
 singleton INTEGER PRIMARY KEY CHECK(singleton=1), library_id TEXT NOT NULL UNIQUE,
 instance_id TEXT NOT NULL UNIQUE, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS schema_migrations(
 target INTEGER PRIMARY KEY, source INTEGER NOT NULL, applied TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS works(
 id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id),
 name TEXT NOT NULL, rev INTEGER NOT NULL DEFAULT 1, created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS works_project ON works(project_id,id);
CREATE TABLE IF NOT EXISTS shots(
 id TEXT PRIMARY KEY, work_id TEXT NOT NULL REFERENCES works(id),
 name TEXT NOT NULL, position INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS shots_work ON shots(work_id,position,id);
CREATE TABLE IF NOT EXISTS production_requests(
 actor TEXT NOT NULL, route TEXT NOT NULL, key TEXT NOT NULL, signature TEXT NOT NULL,
 result TEXT NOT NULL, PRIMARY KEY(actor,route,key));
CREATE TABLE IF NOT EXISTS production_audit(
 seq INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL, object_id TEXT NOT NULL,
 created TEXT NOT NULL);
"""
TABLES = ("library_identity","schema_migrations","works","shots","production_requests","production_audit")
INDEXES = ("works_project","shots_work")


def initialize(db, previous, name):
    db.execute("INSERT OR IGNORE INTO library_identity VALUES(1,?,?,?)",(ident(),ident(),name))
    db.execute("INSERT OR IGNORE INTO schema_migrations VALUES(3,?,?)",(previous,now()))


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


class ProductionError(Problem):
    def __init__(self, code, message, status=409, detail=None):
        super().__init__(message,status)
        self.code = code
        self.detail = detail or {}


def transaction(db, actor, route, key, data, action):
    if key and (len(key)>160 or any(ord(c)<32 for c in key)):
        raise Problem("重试标识无效。")
    signature = sha256(canonical(data)).hexdigest()
    if key:
        saved = db.execute("SELECT signature,result FROM production_requests WHERE actor=? AND route=? AND key=?",
                           (actor,route,key)).fetchone()
        if saved:
            if saved["signature"] != signature:
                raise ProductionError("KEY_REUSED","重试标识已用于其他内容，请为新请求更换标识。")
            return json.loads(saved["result"])
    result = action()
    if key:
        db.execute("INSERT INTO production_requests VALUES(?,?,?,?,?)",(actor,route,key,signature,canonical(result)))
    db.execute("INSERT INTO production_audit(actor,action,object_id,created) VALUES(?,?,?,?)",
               (actor,route,result.get("id",""),now()))
    return result


def work(db, key):
    result = lookup(db,"works",key)
    result["shots"] = [dict(r) for r in db.execute(
        "SELECT * FROM shots WHERE work_id=? ORDER BY position,id",(key,))]
    return result


def expect_revision(db, key, data):
    record = lookup(db,"works",key)
    if type(data.get("expected_rev")) is not int or data["expected_rev"] != record["rev"]:
        raise ProductionError("REV_CONFLICT","作品已更新。请刷新后核对改动再提交。",detail={"rev":record["rev"]})
    return record


def create_work(db, data):
    project = lookup(db,"projects",data.get("project_id"))
    name = field(data,"name",180,required=True)
    key = ident()
    db.execute("INSERT INTO works(id,project_id,name,created) VALUES(?,?,?,?)",(key,project["id"],name,now()))
    return work(db,key)


def edit_work(db, key, data):
    expect_revision(db,key,data)
    db.execute("UPDATE works SET name=?,rev=rev+1 WHERE id=?",(field(data,"name",180,required=True),key))
    return work(db,key)


def save_shot(db, key, data, shot_id=None):
    expect_revision(db,key,data)
    shots = work(db,key)["shots"]
    shot = next((s for s in shots if s["id"]==shot_id),None)
    if shot_id and shot is None:
        raise Problem("镜头不属于这部作品。",404)
    order = [s["id"] for s in shots if s["id"]!=shot_id]
    position = data.get("position",shot["position"] if shot else len(order))
    if type(position) is not int or not 0<=position<=len(order):
        raise Problem("镜头位置超出当前顺序。")
    name = field(data,"name",180,required=True) if "name" in data or not shot else shot["name"]
    if not shot:
        shot_id = ident()
        db.execute("INSERT INTO shots VALUES(?,?,?,?)",(shot_id,key,name,position))
    else:
        db.execute("UPDATE shots SET name=? WHERE id=?",(name,shot_id))
    order.insert(position,shot_id)
    db.executemany("UPDATE shots SET position=? WHERE id=?",enumerate(order))
    db.execute("UPDATE works SET rev=rev+1 WHERE id=?",(key,))
    return {"id":shot_id,"work":work(db,key)}

