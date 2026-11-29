"""Scope automation to the project and to the exact published member."""
import json
import re
from flask import current_app, g, request, send_file, url_for

from . import __version__, catalog, handoff
from .catalog_routes import object_body, mime
from .library import Problem, digest_stream, field, lookup
from .production import ProductionError
from .snapshots import member_path


def authorize(lib,shared):
    name=(request.endpoint or "").rsplit(".",1)[-1]
    args=request.view_args or {}
    if g.grant:
        readable={"info","get_work","shots","versions","snapshot","manifest","history","compare","resolve","read_content","agent_assets"}
        if name not in readable and not (name=="submit_receipt" and g.grant["allow_receipts"]):
            raise Problem("不在本次项目授权范围内。",403)
        with lib.connect() as db:
            key=args.get("key") if name in ("get_work","shots","versions","history","compare") else None
            if name in ("snapshot","manifest"):key=lookup(db,"work_versions",args["sid"])["work_id"]
            if name=="submit_receipt":key=object_body().get("work_id")
            if key and lookup(db,"works",key)["project_id"]!=g.grant["project_id"]:
                raise Problem("找不到该项目记录。",404)
    elif shared and g.actor["role"]!="lead":
        if name not in ("info","works","get_work","shots","versions","snapshot","history","view","review","submit_receipt","freeze","read_content","resolve","members"):
            raise Problem("该操作需要资料库负责人权限。",403)
        if name in ("freeze","review","submit_receipt"):
            with lib.connect() as db:
                key=args.get("key") or (lookup(db,"work_versions",args["sid"])["work_id"] if "sid" in args else object_body().get("work_id"))
                column="reviewer" if name=="review" else "owner"
                project=lookup(db,"works",key)["project_id"]
                if not db.execute(f"SELECT 1 FROM jobs WHERE project=? AND {column}=?",(project,g.actor["id"])).fetchone():
                    raise Problem("该项目没有指派给你的对应任务。",403)


def authorize_version(db,vid):
    if g.grant and not db.execute("""SELECT 1 FROM snapshot_members m JOIN work_versions s ON s.id=m.snapshot_id
            JOIN works w ON w.id=s.work_id WHERE w.project_id=? AND m.version_id=?""",
            (g.grant["project_id"],vid)).fetchone():
        raise Problem("找不到该项目文件。",404)
    handoff.member_allowed(db,vid,g.actor)


def resolved(db,lib,vid,part):
    authorize_version(db,vid)
    row=db.execute("SELECT size,digest FROM files WHERE version=? AND name=?",(vid,part)).fetchone()
    ext=False
    if not row:
        row=db.execute("SELECT bytes,sha256 FROM external_members WHERE version_id=? AND part_key=?",(vid,part)).fetchone()
        ext=True
    if not row:raise Problem("找不到该版本文件。",404)
    f={"source_kind":"referenced" if ext else "managed","version_id":vid,"part_key":part,"bytes":row[0],"sha256":row[1]}
    path=member_path(lib,f)
    if not path.is_file():raise ProductionError("DEPENDENCY_MISSING","文件离线或缺失。",422)
    if ext:
        with path.open("rb") as stream:
            if digest_stream(stream)!=(f["sha256"],f["bytes"]):raise ProductionError("SOURCE_CHANGED","原件已变化。")
    return f,path


def register(api,lib,shared,write):
    @api.get("/assets")
    def agent_assets():
        with lib.connect() as db:
            result=catalog.search(db,request.args,traits=True,project=g.grant["project_id"] if g.grant else None)
            for r in result["items"]:
                row=db.execute("SELECT * FROM asset_traits WHERE asset_id=?",(r["id"],)).fetchone()
                r["traits"]=dict(row) if row else {}
                if r["version"]:
                    policy=handoff.rights(db,r["version"])
                    r.update(audience=policy["audience"],source_download=policy["source_download"])
                if g.grant:r["preview"]=None
            return result

    @api.patch("/assets/<asset>/traits")
    def set_traits(asset):
        def change(db,data):
            catalog.require_live(db,asset,data.get("expected_rev"))
            vals=[field(data,k,500) for k in ("aliases","purpose","locale","role","availability")]
            db.execute("INSERT OR REPLACE INTO asset_traits VALUES(?,?,?,?,?,?)",(asset,*vals))
            db.execute("UPDATE media SET rev=rev+1 WHERE asset=?",(asset,));catalog.reindex(db,asset)
            return {"id":asset}
        return write(change)

    @api.post("/resolve")
    def resolve():
        data=object_body()
        with lib.connect() as db:
            if data.get("library_id")!=db.execute("SELECT library_id FROM library_identity").fetchone()[0]:
                raise ProductionError("WRONG_LIBRARY","请重新连接工程对应的资料库。")
            items=data.get("members")
            if not isinstance(items,list) or len(items)>2000:raise Problem("每批最多解析 2000 个文件。")
            result=[]
            for item in items:
                if not isinstance(item,dict):raise Problem("需要给出固定版本及文件名。")
                vid=item.get("version_id");part=item.get("part_key")
                f,_=resolved(db,lib,vid,part)
                result.append(dict(f,file_kind=catalog.kind_for(part),preview_mode=catalog.preview_mode(part),url=url_for("production.read_content",vid=vid,part=part)))
            return {"items":result}

    @api.get("/content/<vid>/<path:part>")
    def read_content(vid,part):
        with lib.connect() as db:
            f,path=resolved(db,lib,vid,part)
            response=send_file(path,as_attachment=True,download_name=part.split("/")[-1],conditional=True,etag=f["sha256"])
            response.headers["Content-Security-Policy"]="sandbox; default-src 'none'"
            return response

    @api.post("/agent-grants")
    def issue():
        data=object_body()
        with lib.connect(write=True) as db:return handoff.grant(db,data),201

    @api.delete("/agent-grants/<key>")
    def revoke(key):
        def action(db,data):
            lookup(db,"agent_grants",key);db.execute("UPDATE agent_grants SET revoked=1 WHERE id=?",(key,))
            return {"id":key}
        return write(action)

    @api.post("/receipts")
    def submit_receipt():
        def save(db,data):
            if g.grant:
                for f in data.get("members",[]):authorize_version(db,f["version_id"])
            return handoff.receipt(db,data,g.actor["id"])
        return write(save,201)

    @api.get("/uses")
    def uses():
        with lib.connect() as db:
            return {"items":[dict(r,payload=json.loads(r["payload"])) for r in db.execute("""SELECT * FROM host_receipts
                WHERE (?='' OR work_id=?) ORDER BY created DESC LIMIT 100""",(request.args.get("work_id",""),)*2)]}

    @api.get("/assets/<asset>/versions/<vid>/rights")
    def rights(asset,vid):
        with lib.connect() as db:
            if lookup(db,"versions",vid)["asset"]!=asset:raise Problem("版本不匹配。",404)
            return handoff.rights(db,vid)

    @api.post("/assets/<asset>/versions/<vid>/rights")
    def update_rights(asset,vid):
        def action(db,data):
            if lookup(db,"versions",vid)["asset"]!=asset:raise Problem("版本不匹配。",404)
            return handoff.add_rights(db,vid,data,g.actor["id"])
        return write(action,201)

    @api.get("/audit")
    def audit():
        with lib.connect() as db:
            return {"items":[dict(r) for r in db.execute("SELECT * FROM production_audit ORDER BY seq DESC LIMIT 100")]}

    @api.get("/openapi.json")
    def spec():
        paths={}
        for rule in current_app.url_map.iter_rules():
            if not rule.rule.startswith("/api/v2/"):continue
            path=re.sub(r"<(?:[^:>]+:)?(\w+)>",r"{\1}",rule.rule[7:])
            ops=paths.setdefault("/"+path.lstrip("/"),{})
            for method in rule.methods-{"HEAD","OPTIONS"}:
                op={"operationId":rule.endpoint.split(".")[-1],"parameters":[{"name":p,"in":"path","required":True,"schema":{"type":"string"}} for p in sorted(rule.arguments)],
                    "responses":{"2XX":{"description":"操作成功"},"default":{"description":"含原因和请求编号的错误"}}}
                if method in ("POST","PUT","PATCH","DELETE"):
                    op["parameters"].append({"name":"X-Library-Request","in":"header","required":True,"schema":{"type":"string","enum":["1"]}})
                ops[method.lower()]=op
        return {"openapi":"3.1.0","info":{"title":"Asset Team Production","version":__version__},"servers":[{"url":"/api/v2"}],"paths":paths}

