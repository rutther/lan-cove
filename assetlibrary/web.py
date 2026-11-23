import sqlite3
import tempfile
from pathlib import Path

from flask import Flask, g, jsonify, request, send_file
from werkzeug.exceptions import HTTPException

from . import __version__
from .backup import write_snapshot
from .library import CATEGORIES, Library, Problem, choice, digest_stream, field, lookup
from .sample import examples
from . import team

FILE_LIMIT = 256 * 1024 * 1024
PIC_LIMIT = 12 * 1024 * 1024
REQUEST_LIMIT = FILE_LIMIT + PIC_LIMIT + 2 * 1024 * 1024


def image_type(header):
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return None


def create_app(root, *, shared=False, host="127.0.0.1"):
    lib = Library(root)
    static = Path(__file__).parent / "static"
    app = Flask(__name__,static_folder=str(static),static_url_path="/static")
    app.config.update(MAX_CONTENT_LENGTH=REQUEST_LIMIT,MAX_FORM_MEMORY_SIZE=1024*1024,
                      TRUSTED_HOSTS=["127.0.0.1","localhost",host])
    app.json.ensure_ascii = False
    app.extensions["library"] = lib

    @app.before_request
    def local_editor():
        if request.method not in {"GET","HEAD","OPTIONS"}:
            if request.headers.get("X-Library-Request")!="1":
                raise Problem("写入请求需由本资料库发起。",403)
            origin=request.headers.get("Origin")
            if origin and origin != request.host_url.rstrip("/"):
                raise Problem("页面来源与当前资料库不一致。",403)
        if not request.path.startswith("/api/"):
            return
        with lib.connect() as db:
            g.actor = team.actor_from_session(db,request.cookies.get("asset_team_session")) if shared else lookup(db,"members","lead")
        if request.endpoint in {"info","exchange"}:
            return
        if g.actor is None:
            raise Problem("请使用组长发给你的邀请链接登录。",401)
        if request.endpoint=="backup" or (request.method not in {"GET","HEAD","OPTIONS"} and
                request.endpoint in {"edit","upload","review","add_use","switch","demo"}):
            team.allowed(g.actor)

    @app.after_request
    def local_headers(res):
        res.headers["X-Content-Type-Options"]="nosniff"
        res.headers["Referrer-Policy"]="no-referrer"
        res.headers["Content-Security-Policy"]="default-src 'self'; img-src 'self' blob:; style-src 'self'; script-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        if request.path.startswith("/api/") or request.path=="/":
            res.headers["Cache-Control"]="no-store"
        return res

    @app.errorhandler(Problem)
    def problem(err):
        return jsonify(error=str(err)),err.status

    @app.errorhandler(HTTPException)
    def http_error(err):
        message={413:"文件过大。资产文件上限为 256 MiB，预览图上限为 12 MiB。",
                 404:"找不到这个页面或文件。",400:"请求格式有误，请刷新后重试。"}.get(err.code,"无法完成该请求。")
        return jsonify(error=message),err.code

    @app.errorhandler(sqlite3.OperationalError)
    def db_error(err):
        app.logger.exception("Database operation failed")
        return jsonify(error="资料库写入或读取失败，请检查磁盘空间和目录权限后重试。"),503

    @app.errorhandler(OSError)
    def io_error(err):
        app.logger.exception("File operation failed")
        return jsonify(error="读写文件失败，请检查目录、磁盘和备份。"),500

    @app.get("/")
    def home():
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

    from .team_routes import register
    register(app,lib,shared,save_upload)
    return app
