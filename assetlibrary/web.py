import ipaddress
import sqlite3
import tempfile
from pathlib import Path
from contextlib import ExitStack

from flask import Flask, g, jsonify, request, send_file
from werkzeug.exceptions import HTTPException

from . import __version__
from .error_messages import error_message
from .backup import write_snapshot
from .library import CATEGORIES, Library, Problem, choice, digest_stream, field, ident, lookup, now
from .sample import examples
from . import team, access_keys, local_catalogs

FILE_LIMIT = 256 * 1024 * 1024
PIC_LIMIT = 12 * 1024 * 1024
REQUEST_LIMIT = FILE_LIMIT + PIC_LIMIT + 2 * 1024 * 1024
LAN_NETWORKS = tuple(ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.0/8"))
GUEST_READS = {"catalog.shared_directories","catalog.scene_package","info","catalog.info","catalog.listing","catalog.item","catalog.cover",
               "catalog.download","catalog.open_site","catalog.site_resource"}


def lan_peer(address):
    try:
        peer = ipaddress.ip_address(address)
    except ValueError:
        return False
    return any(peer in network for network in LAN_NETWORKS)


def image_type(header):
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return None


def create_app(root, *, shared=False, host="127.0.0.1", lan_browse=False, updater=None):
    lib = Library(root)
    static = Path(__file__).parent / "static"
    app = Flask(__name__,static_folder=str(static),static_url_path="/static")
    app.config.update(LAN_BROWSE=lan_browse,MAX_CONTENT_LENGTH=REQUEST_LIMIT,MAX_FORM_MEMORY_SIZE=1024*1024,
                      TRUSTED_HOSTS=["127.0.0.1","localhost",host])
    app.json.ensure_ascii = False
    app.extensions["library"] = lib
    if updater:
        app.wsgi_app = updater.middleware(app.wsgi_app)

    @app.route("/api/updates", methods=["GET", "POST"])
    def software_updates():
        if not access_keys.local_owner_request() or g.actor["role"] != "lead" or (
            shared and request.environ.get("SERVER_PORT") != app.config.get("OWNER_PORT")
        ):
            raise Problem("请在服务电脑通过本机管理地址检查更新。", 403)
        if not updater:
            raise Problem("当前启动方式未启用更新服务。", 503)
        if request.method == "POST":
            data = request.get_json()
            if not isinstance(data, dict):
                raise Problem("更新操作无效。")
            if updater.recovery_error and data.get("action") not in ("recover","verify","open_window"):
                raise Problem("请先处理资料库恢复。",409)
            if data.get("action") == "verify" and updater.recovery_error and not updater.recovering:
                updater.verify_restart(lib.root,updater.launch["port"])
            elif data.get("action") == "recover":
                try: updater.recover()
                except ValueError as exc: raise Problem(str(exc),409) from exc
            elif data.get("action") == "check":
                updater.check()
            elif data.get("action") == "preflight":
                updater.preflight()
            elif data.get("action") == "download":
                try:
                    updater.prepare_package(data.get("version"), data.get("digest"))
                except ValueError as exc:
                    raise Problem(str(exc), 409) from exc
            elif data.get("action") == "open_window" and callable(getattr(updater, "open_update_window", None)):
                updater.open_update_window()
            elif data.get("action") == "auto" and type(data.get("enabled")) is bool:
                updater.set_auto(data["enabled"])
            elif data.get("action") == "install":
                try:
                    updater.install(data.get("version"), lib.root, data.get("task_id"), data.get("digest"))
                except ValueError as e:
                    raise Problem(str(e), 409) from e
            else:
                raise Problem("未知更新操作。")
        return jsonify(updater.status())

    @app.before_request
    def local_editor():
        if request.path.startswith("/api/"):
            g.request_id = ident()
        if not shared and (request.remote_addr not in ("127.0.0.1","::1") or request.host.split(":")[0] not in ("localhost","127.0.0.1")):
            raise Problem("本机管理入口只接受服务电脑的本地连接。",403)
        if request.method not in {"GET","HEAD","OPTIONS"}:
            if request.headers.get("X-Library-Request")!="1":
                raise Problem("写入请求需由本资料库发起。",403)
            origin=request.headers.get("Origin")
            if origin and origin != request.host_url.rstrip("/"):
                raise Problem("页面来源与当前资料库不一致。",403)
        if request.endpoint == "catalog.spec" and request.method in ("GET","HEAD"):
            return  # The API schema contains no records or session information.
        if not request.path.startswith("/api/") or request.endpoint in ("access_login","owner_login","access_logout"):
            return
        with lib.connect() as db:
            expected_instance = request.headers.get("X-Library-Instance")
            if expected_instance and db.execute("SELECT instance_id FROM library_identity").fetchone()[0] != expected_instance:
                raise Problem("资料库已切换，请刷新页面后再操作。",409)
            g.actor = team.actor_from_session(db,request.cookies.get("asset_team_session")) if shared else lookup(db,"members","lead")
            if shared:
                on_console=access_keys.local_owner_request() and app.config.get("OWNER_PORT")==request.environ.get("SERVER_PORT")
                if on_console or access_keys.remote_owner(db):
                    g.actor=lookup(db,"members","lead")
                elif g.actor and g.actor["role"]=="lead" and request.remote_addr!="127.0.0.1":
                    g.actor=None
            g.access=None
            if shared and not g.actor and request.cookies.get(access_keys.COOKIE) and request.endpoint!="exchange":
                g.access=access_keys.auth(db,request.cookies[access_keys.COOKIE])
                if g.access is None:
                    raise Problem("访问密钥已失效，请重新输入。",401)
                access_keys.authorize(db,g.access)
                g.actor={"id":g.access["id"],"role":"key","name":g.access["name"]}
            g.grant=None
            header=request.headers.get("Authorization","")
            if header:
                from .handoff import resolve_grant
                if not header.startswith("Bearer ") or not request.path.startswith("/api/v2/"):
                    raise Problem("代理凭据仅适用于制作接口。",403)
                g.grant=resolve_grant(db,header[7:])
                g.actor={"id":"agent-"+g.grant["id"],"role":"agent","name":"项目代理"}
            elif (shared and g.actor is None and app.config["LAN_BROWSE"] and not access_keys.mandatory(db) and lan_peer(request.remote_addr)
                  and request.endpoint != "exchange"):
                if request.method not in ("GET","HEAD") or request.endpoint not in GUEST_READS:
                    raise Problem("此操作需要成员邀请。",403)
                g.actor={"id":"lan-guest","role":"guest","name":"局域网访客"}
                args=request.view_args or {}
                if request.endpoint=="catalog.listing" and request.args.get("trash")=="1":
                    raise Problem("回收站需要成员权限。",403)
                field_name = "version" if "version" in args else "key"
                raw_id = args.get(field_name, "")
                if "~" in raw_id or request.endpoint in ("catalog.info", "catalog.shared_directories"):
                    instance = db.execute("SELECT instance_id FROM library_identity").fetchone()[0]
                    g.shared_rows = local_catalogs.sharing_scope(app.config.get("DESKTOP_CATALOGS"), instance)
                if "~" in raw_id:
                    source, identifier = raw_id.split("~", 1)
                    saved = next((row for row in g.shared_rows or [] if local_catalogs.shared_key(row)==source), None)
                    if not saved or not identifier:
                        raise Problem("找不到该共享目录。", 404)
                    g.shared_source = source
                    g.guest_library = local_catalogs.GuestLibrary(saved)
                    args[field_name] = identifier
                    # Check access and read the response against the same database snapshot.
                    g.guest_resources = ExitStack()
                    source_db = g.guest_resources.enter_context(g.guest_library.connect())
                else:
                    source_db = db
                if raw_id:
                    key = args.get("key")
                    if args.get("version"):
                        from .handoff import member_allowed
                        key = lookup(source_db,"versions",args["version"])["asset"]
                        member_allowed(source_db,args["version"],g.actor)
                    if not source_db.execute("SELECT 1 FROM media WHERE asset=? AND deleted IS NULL",(key,)).fetchone():
                        raise Problem("找不到该素材。",404)
            if shared and g.actor and g.actor["role"] not in ("lead","guest") and request.method in ("GET","HEAD"):
                from .handoff import member_allowed
                args=request.view_args or {}
                if request.endpoint=="download" or (request.endpoint or "").startswith("catalog.") and (
                        "/versions/" in request.path or "/view/" in request.path):
                    version=args.get("version") or args.get("key")
                    if version:member_allowed(db,version,g.actor)
        if request.endpoint in {"info","exchange"}:
            return
        if g.actor is None:
            raise Problem("请使用组长发给你的邀请链接登录。",401)
        if request.endpoint=="backup" or (request.method not in {"GET","HEAD","OPTIONS"} and
                request.endpoint in {"edit","upload","review","add_use","switch","demo"}):
            team.allowed(g.actor)

    @app.teardown_request
    def close_guest_index(error):
        resources = g.pop("guest_resources", None)
        if resources is not None:
            resources.close()

    @app.after_request
    def local_headers(res):
        if request.path in ("/","/library/","/agent.json","/llms.txt") or request.path.startswith("/api/"):
            res.headers["X-LAN-COVE-Version"] = __version__
            res.headers.add("Link", '</llms.txt>; rel="describedby"; type="text/plain", '
                            '</agent.json>; rel="describedby"; type="application/json", '
                            '</api/v1/openapi.json>; rel="service-desc"; type="application/json"')
        if getattr(g,"request_id",None):
            res.headers["X-Request-ID"] = g.request_id
            if res.status_code >= 400:
                # Route templates have no filenames, query strings, payloads or credentials.
                route = request.url_rule.rule if request.url_rule else "(unmatched)"
                app.logger.warning("request_id=%s method=%s route=%s status=%d",
                                   g.request_id,request.method,route,res.status_code)
        res.headers["X-Content-Type-Options"]="nosniff"
        res.headers["Referrer-Policy"]="no-referrer"
        res.headers.setdefault("Content-Security-Policy","default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self' blob: data:; object-src 'none'; frame-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        if request.path.startswith("/api/") or request.path=="/":
            res.headers["Cache-Control"]="no-store"
        return res

    def error_language():
        saved = request.cookies.get("lancove_language")
        return saved if saved in ("zh-CN", "en") else request.accept_languages.best_match(["zh-CN", "en"], default="zh-CN")

    @app.errorhandler(Problem)
    def problem(err):
        if request.path.startswith("/api/v2/"):
            request_id=g.request_id
            code=getattr(err,"code","REQUEST_REJECTED")
            actor=getattr(g,"actor",None)
            if actor and request.method in ("POST","PUT","PATCH","DELETE"):
                try:
                    with lib.connect(write=True) as db:
                        db.execute("INSERT INTO production_audit(actor,action,object_id,created) VALUES(?,?,?,?)",
                                   (actor["id"],f"{request.method} {request.path} · {code}",request_id,now()))
                except (Problem,sqlite3.Error,OSError):
                    pass  # A read-only or unavailable library must still return its original error.
            return jsonify(code=code,message=error_message(str(err), error_language()),
                           recoverable=True,detail=getattr(err,"detail",{}),request_id=request_id),err.status
        return api_error(str(err),err.status)

    def api_error(message,status):
        message = error_message(message, error_language())
        if not getattr(g,"request_id",None):
            return jsonify(error=message),status
        return jsonify(error=message,request_id=g.request_id),status

    @app.errorhandler(HTTPException)
    def http_error(err):
        message={413:"文件过大。资产文件上限为 256 MiB，预览图上限为 12 MiB。",
                 404:"找不到这个页面或文件。",400:"请求格式有误，请刷新后重试。"}.get(err.code,"无法完成该请求。")
        return api_error(message,err.code)

    @app.errorhandler(sqlite3.OperationalError)
    def db_error(err):
        app.logger.exception("Database operation failed")
        return api_error("资料库写入或读取失败，请检查磁盘空间和目录权限后重试。",503)

    @app.errorhandler(OSError)
    def io_error(err):
        app.logger.exception("File operation failed")
        return api_error("读写文件失败，请检查目录、磁盘和备份。",500)

    @app.get("/")
    def home():
        return send_file(Path(__file__).parent/"catalogui"/"index.html")

    @app.get("/team/")
    def previous_workspace():
        return send_file(static/"index.html")

    @app.get("/api/info")
    def info():
        return {"name":"Asset Team","version":__version__,"categories":CATEGORIES,"actor":g.actor,"shared":shared}

    def body():
        data=request.get_json()
        if not isinstance(data,dict):
            raise Problem("请求格式有误。")
        return data

    @app.get("/api/assets")
    def assets():
        with lib.connect() as db:
            return jsonify(lib.assets(db))

    @app.get("/api/assets/<key>")
    def asset(key):
        with lib.connect() as db:
            return lib.detail(db,key)

    @app.patch("/api/assets/<key>")
    def edit(key):
        values=body()
        with lib.connect(write=True) as db:
            a=lookup(db,"assets",key)
            old=values.get("previous")
            if old!={k:a[k] for k in ("name","category","owner","description")}:
                raise Problem("资料已被其他操作更改。请刷新后重试。",409)
            db.execute("UPDATE assets SET name=?,category=?,owner=?,description=? WHERE id=?",
                       (field(values,"name",140,required=True),choice(values,"category",CATEGORIES),
                        field(values,"owner",100),field(values,"description",1500),key))
            from .catalog import reindex
            db.execute("UPDATE media SET rev=rev+1 WHERE asset=?",(key,))
            reindex(db,key)
        return {"id":key}

    def file_input(name,limit,optional=False):
        item=request.files.get(name)
        if not item or not item.filename:
            if optional:
                return None
            raise Problem("请选择要登记的资产文件。")
        item.stream.seek(0,2)
        size=item.stream.tell()
        item.stream.seek(0)
        if size>limit or size==0:
            raise Problem("文件为空或超过大小上限。",413 if size else 400)
        return item

    @app.post("/api/assets")
    @app.post("/api/assets/<key>/versions")
    def upload(key=None):
        return save_upload(key)

    def save_upload(key=None, *, job=None, revision=None):
        data=request.form
        if key:
            with lib.connect() as db:
                lookup(db,"assets",key)
        else:
            field(data,"name",140,required=True)
            choice(data,"category",CATEGORIES)
        choice(data,"rights",("internal","public","unknown"))
        item=file_input("file",FILE_LIMIT)
        pic=file_input("preview",PIC_LIMIT,True)
        preview=None
        if pic:
            mime=image_type(pic.stream.read(12))
            pic.stream.seek(0)
            if not mime:
                raise Problem("预览图请使用 PNG 或 JPEG 格式。")
            preview=lib.store(pic.stream)[0]
        blob=lib.store(item.stream)
        if not preview and blob[1]<=PIC_LIMIT:
            item.stream.seek(0)
            if image_type(item.stream.read(12)):
                preview=blob[0]
        with lib.connect(write=True) as db:
            if job:
                j=team.active(db,job,revision)
                team.can_submit(j,g.actor)
            if key is None:
                key=lib.add_asset(db,data)
            if db.execute("SELECT 1 FROM media WHERE asset=? AND kind='scene'", (key,)).fetchone():
                raise Problem("请通过场景编辑器或素材版本接口更新场景。")
            version=lib.add_version(db,key,data,item.filename,blob,preview)
            if job:
                team.submit(db,j,version,g.actor)
        return {"id":key,"version":version},201

    @app.post("/api/versions/<key>/review")
    def review(key):
        with lib.connect(write=True) as db:
            if db.execute("SELECT 1 FROM jobs WHERE version=? AND status='review'",(key,)).fetchone():
                raise Problem("这个版本正在任务内审定，请从该任务提交意见。",409)
            lib.review(db,key,body())
        return {"id":key}

    @app.get("/api/versions/<key>/file")
    def download(key):
        with lib.connect() as db:
            version=lookup(db,"versions",key)
        path=lib.path(version["digest"])
        if not path.is_file():
            raise Problem("库内文件已丢失，请从备份恢复。",409)
        with path.open("rb") as f:
            if digest_stream(f)!=(version["digest"],version["size"]):
                raise Problem("这个版本的库内文件未通过内容校验，请从备份恢复。",409)
        return send_file(path,download_name=version["filename"],mimetype="application/octet-stream",
                         as_attachment=True,etag=version["digest"])

    @app.get("/api/images/<digest>")
    def image(digest):
        with lib.connect() as db:
            if not db.execute("SELECT 1 FROM versions WHERE preview=? LIMIT 1",(digest,)).fetchone():
                raise Problem("未登记这张预览图。",404)
        path=lib.path(digest)
        with path.open("rb") as f:
            mime=image_type(f.read(12))
        if not mime:
            raise Problem("预览文件无效。",409)
        return send_file(path,mimetype=mime,etag=digest)

    @app.get("/api/uses")
    def uses():
        with lib.connect() as db:
            return jsonify(lib.list_uses(db))

    @app.post("/api/uses")
    def add_use():
        with lib.connect(write=True) as db:
            key=lib.add_use(db,body())
        return {"id":key},201

    @app.post("/api/uses/<key>/version")
    def switch(key):
        with lib.connect(write=True) as db:
            lib.repin(db,key,body())
        return {"id":key}

    @app.get("/api/uses/<key>/history")
    def history(key):
        with lib.connect() as db:
            return jsonify(lib.events(db,key))

    @app.post("/api/uses/<key>/verify")
    def verify(key):
        item=file_input("file",FILE_LIMIT)
        try:
            generation=int(request.form["generation"])
        except (ValueError,KeyError):
            raise Problem("请刷新后重新核对。") from None
        digest,_=digest_stream(item.stream)
        with lib.connect(write=True) as db:
            match=lib.verify_use(db,key,generation,digest,item.filename)
        return {"match":match,"digest":digest}

    @app.post("/api/demo")
    def demo():
        examples(lib)
        return {"ready":True},201

    @app.get("/api/backup")
    def backup():
        from datetime import datetime
        out=tempfile.TemporaryFile()
        try:
            write_snapshot(lib,out)
            length=out.tell()
            out.seek(0)
            res=send_file(out,mimetype="application/zip",as_attachment=True,
                          download_name=f"资产组工作区-{datetime.now():%Y%m%d-%H%M%S}.zip",
                          conditional=False)
            res.content_length=length
            return res
        except BaseException:
            out.close()
            raise

    access_keys.register(app,lib,shared,host)
    from .team_routes import register
    register(app,lib,shared,save_upload)
    from .catalog_routes import register_catalog
    register_catalog(app,lib,shared,updater)
    from .production_routes import register as register_production
    register_production(app,lib,shared)
    return app
