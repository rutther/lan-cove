"""HTTP access to versioned production records."""
import json
from flask import Blueprint, Response, g, request, send_file, url_for

from . import __version__, production, team, snapshots
from .catalog_routes import object_body, mime, UI
from .library import SCHEMA_VERSION, Problem, lookup


def register(app, lib, shared):
    api = Blueprint("production", __name__, url_prefix="/api/v2")

    @api.before_request
    def access():
        from .handoff_routes import authorize
        authorize(lib,shared)
        requested = request.headers.get("X-Library-ID")
        if requested:
            with lib.connect() as db:
                if identity(db)["library_id"] != requested:
                    raise production.ProductionError("WRONG_LIBRARY","当前连接的资料库与工程记录不符，请重新选择。")

    def identity(db):
        return dict(db.execute("SELECT library_id,instance_id,name FROM library_identity").fetchone())

    def write(action, status=200):
        data = object_body()
        with lib.connect(write=True) as db:
            result = production.transaction(db,g.actor["id"],request.method+" "+request.path,
                                            request.headers.get("Idempotency-Key"),data,lambda:action(db,data))
        return result,status

    @api.get("/info")
    def info():
        with lib.connect() as db:
            return dict(identity(db),version=__version__,schema_version=SCHEMA_VERSION,ingest_guide="/llms.txt",
                        capabilities=["works","shots","snapshots","deliveries","managed_checkout",
                                      "resumable_import","storage_roots","maintenance","scoped_resolve","host_receipts"],local=not shared)

    @api.get("/works")
    def works():
        try:
            limit = max(1,min(100,int(request.args.get("limit",30))))
        except ValueError:
            raise Problem("分页数量必须为整数。") from None
        with lib.connect() as db:
            rows = [dict(r) for r in db.execute("""SELECT * FROM works WHERE id>?
                AND (?='' OR project_id=?) AND instr(lower(name),lower(?))>0 ORDER BY id LIMIT ?""",
                (request.args.get("cursor",""),request.args.get("project",""),request.args.get("project",""),
                 request.args.get("q",""),limit+1))]
            return {"items":rows[:limit],"next_cursor":rows[limit-1]["id"] if len(rows)>limit else None}

    @api.post("/works")
    def new_work():
        return write(production.create_work,201)

    @api.get("/works/<key>")
    def get_work(key):
        with lib.connect() as db:
            return production.work(db,key)

    @api.patch("/works/<key>")
    def edit_work(key):
        return write(lambda db,data:production.edit_work(db,key,data))

    @api.get("/works/<key>/shots")
    def shots(key):
        return {"items":get_work(key)["shots"]}

    @api.post("/works/<key>/shots")
    def new_shot(key):
        return write(lambda db,data:production.save_shot(db,key,data),201)

    @api.patch("/works/<key>/shots/<shot>")
    def edit_shot(key,shot):
        return write(lambda db,data:production.save_shot(db,key,data,shot))

    @api.post("/works/<key>/snapshots")
    def freeze(key):
        return write(lambda db,data:snapshots.freeze(lib,db,key,data,g.actor["id"]),201)

    @api.get("/works/<key>/snapshots")
    def versions(key):
        with lib.connect() as db:
            lookup(db,"works",key)
            return {"items":[dict(r) for r in db.execute("""SELECT s.id,s.seq,s.note,s.created,s.parent_id,
                    r.decision FROM work_versions s LEFT JOIN work_reviews r ON r.snapshot_id=s.id
                    WHERE s.work_id=? ORDER BY s.seq DESC""",(key,))]}

    @api.get("/snapshots/<sid>")
    def snapshot(sid):
        with lib.connect() as db:
            return snapshots.detail(lib,db,sid)

    @api.get("/snapshots/<sid>/manifest")
    def manifest(sid):
        with lib.connect() as db:
            snap=lookup(db,"work_versions",sid)
            res=Response(snap["manifest"],mimetype="application/json")
            res.set_etag(snap["digest"])
            return res

    @api.post("/snapshots/<sid>/reviews")
    def review(sid):
        return write(lambda db,data:snapshots.review(db,sid,data,g.actor["id"]),201)

    @api.post("/deliveries/preflight")
    def preflight():
        return write(lambda db,data:snapshots.preflight(lib,db,data,g.actor["id"]),201)

    @api.post("/deliveries")
    def deliver():
        return write(lambda db,data:snapshots.deliver(lib,db,data,g.actor["id"]),201)

    @api.get("/works/<key>/deliveries")
    def history(key):
        with lib.connect() as db:
            return {"items":snapshots.history(db,key,request.args.get("locale",""),request.args.get("channel",""),
                                             request.args.get("last_valid")=="true")}

    @api.post("/deliveries/<key>/withdraw")
    def withdraw(key):
        return write(lambda db,data:snapshots.withdraw(db,key,data,g.actor["id"]))

    @api.post("/checkouts")
    def checkout():
        if shared:
            raise Problem("团队客户端请下载固定清单和文件，在客户端恢复。",403)
        def apply(db,data):
            snap=lookup(db,"work_versions",data.get("snapshot_id"))
            if data.get("library_id")!=identity(db)["library_id"]:
                raise production.ProductionError("WRONG_LIBRARY","请连接工程记录的资料库。")
            if not isinstance(data.get("target"),str):
                raise Problem("请选择新的工作目录。")
            return snapshots.checkout(lib,json.loads(snap["manifest"]),data["target"],request.host_url.rstrip("/"))
        return write(apply,201)

    @api.get("/works/<key>/compare")
    def compare(key):
        with lib.connect() as db:
            manifests=[]
            for param in ("left","right"):
                snap=lookup(db,"work_versions",request.args.get(param))
                if snap["work_id"]!=key:
                    raise Problem("版本不属于此作品。",404)
                manifests.append(json.loads(snap["manifest"]))
            left,right=({i["mount"]:i for i in m["files"]} for m in manifests)
            return {"changes":[{"mount":p,"left":left.get(p),"right":right.get(p)}
                               for p in sorted(left.keys()|right.keys()) if left.get(p)!=right.get(p)],
                    "shots":[m["shots"] for m in manifests],"entries":[m["entry"] for m in manifests]}

    @api.get("/dependency-tree")
    def dependency_tree():
        """Read frozen file references without touching media bytes on disk."""
        with lib.connect() as db:
            rows = db.execute("""SELECT w.id AS work_id,w.name AS work_name,s.id AS snapshot_id,
                       s.seq,v.asset,v.id AS version_id,v.num,m.ordinal,m.mount,
                       CASE WHEN EXISTS(SELECT 1 FROM external_members e WHERE e.version_id=v.id)
                       THEN (SELECT json_extract(j.value,'$.part_key') FROM json_each(s.manifest,'$.files') j
                         WHERE json_extract(j.value,'$.mount')=m.mount AND json_extract(j.value,'$.source_kind')='referenced')
                       END AS external_part
                FROM snapshot_members m JOIN work_versions s ON s.id=m.snapshot_id
                JOIN works w ON w.id=s.work_id JOIN versions v ON v.id=m.version_id
                WHERE (s.id,m.mount)>(?,?) ORDER BY s.id,m.mount LIMIT 501""",
                (request.args.get("snapshot",""),request.args.get("mount",""))).fetchall()
            return {"items":[dict(r) for r in rows[:500]],
                    "next": [rows[499]["snapshot_id"],rows[499]["mount"]] if len(rows)>500 else None}

    @api.get("/impact")
    def impact():
        with lib.connect() as db:
            version=request.args.get("version_id","")
            rows=db.execute("""SELECT s.work_id,s.id,s.seq,w.name,s.manifest,m.mount,m.role FROM snapshot_members m
                JOIN work_versions s ON s.id=m.snapshot_id JOIN works w ON w.id=s.work_id WHERE m.version_id=?
                AND (?='' OR m.role=?)""",(version,request.args.get("role",""),request.args.get("role","")))
            result=[]
            for row in rows:
                shots=[shot for shot in json.loads(row["manifest"])["shots"] if row["mount"] in shot["mounts"]]
                for shot in shots or [{"shot_id":None,"name":"作品共用"}]:
                    result.append({"work_id":row["work_id"],"work_name":row["name"],"seq":row["seq"],
                                   "snapshot_id":row["id"],"shot_id":shot["shot_id"],"shot":shot["name"],
                                   "mount":row["mount"],"role":row["role"]})
            observed=[dict(r) for r in db.execute("""SELECT h.id AS receipt_id,h.work_id,h.shot_id,h.snapshot_id,h.evidence,h.coverage,
                i.member,i.role FROM host_receipts h JOIN receipt_items i ON i.receipt_id=h.id WHERE i.version_id=?
                AND (?='' OR i.role=?)""",(version,request.args.get("role",""),request.args.get("role","")))]
            return {"items":result,"receipts":observed,"coverage":"已冻结的声明与已登记的宿主证据；其余使用点未知。"}

    @app.get("/works/")
    def works_page():
        return send_file(UI/"works.html")

    @api.get("/view/<sid>/<path:mount>")
    def view(sid,mount):
        with lib.connect() as db:
            manifest=json.loads(lookup(db,"work_versions",sid)["manifest"])
            file=next((f for f in manifest["files"] if f["mount"]==mount),None)
            if not file:
                raise Problem("当前版本没有这份文件。",404)
            if shared and g.actor["role"]!="lead":
                from .handoff import member_allowed
                member_allowed(db,file["version_id"],g.actor)
                if "playback" not in file["required_for"]:raise Problem("此文件不属于观看件。",403)
            path=snapshots.member_path(lib,file)
            if not path.is_file():
                raise production.ProductionError("DEPENDENCY_MISSING","该版本文件离线或缺失。",404)
            if file["source_kind"]=="referenced":
                from .library import digest_stream
                with path.open("rb") as source:
                    if digest_stream(source)!=(file["sha256"],file["bytes"]):
                        raise production.ProductionError("SOURCE_CHANGED","原位置文件内容已变化。")
            response=send_file(path,mimetype=mime(mount),download_name=mount.split("/")[-1],
                               conditional=True,etag=file["sha256"])
        scope=request.host_url.rstrip("/")+url_for("production.view",sid=sid,mount="placeholder").rsplit("/",1)[0]+"/"
        response.headers["Content-Security-Policy"]=(
            "sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline' "+scope+
            "; style-src 'unsafe-inline' "+scope+"; media-src "+scope+"; img-src data: "+scope+
            "; connect-src "+scope+"; font-src "+scope+"; frame-ancestors 'self'; base-uri 'none'; form-action 'none'")
        if request.headers.get("Origin")=="null":
            response.headers["Access-Control-Allow-Origin"]="null"
            response.headers["Vary"]="Origin"
        return response

    from .storage_routes import register as register_storage
    register_storage(api,lib,shared,write)
    from .handoff_routes import register as register_handoff
    register_handoff(api,lib,shared,write)
    app.register_blueprint(api)

