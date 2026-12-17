"""Versioned local catalog API used by both the browser and automation."""
import io
import json
import mimetypes
import ntpath
import os
import subprocess
import sys
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import parse_qsl, quote, urlencode

from werkzeug.local import LocalProxy
from flask import Blueprint, g, jsonify, redirect, request, send_file, send_from_directory

from . import __version__, BUILD, REVISION, COMMIT, DEVELOPMENT_CHECKOUT, catalog, team, access_keys, scenes, scene_import, local_catalogs
from . import recycle
from .agent_discovery import agent_discovery
from .library import Problem, digest_stream, field, ident, lookup, now

UI = Path(__file__).parent / "catalogui"
MAX_BYTES = 256 * 1024**2
MIME = {".glb":"model/gltf-binary",".svg":"image/svg+xml",".mjs":"text/javascript",".js":"text/javascript",
        ".css":"text/css",".html":"text/html",".htm":"text/html",".md":"text/plain",".wav":"audio/wav",".webm":"video/webm"}


def mime(name):
    return MIME.get(PurePosixPath(name).suffix.lower()) or mimetypes.guess_type(name)[0] or "application/octet-stream"


def legal_name(name):
    if not isinstance(name,str):
        raise Problem("文件名无效。")
    name = name.replace("\\","/")
    parts = name.split("/")
    if not name or len(name)>600 or any(p in ("",".","..") or len(p)>220 or ":" in p for p in parts) or any(ord(c)<32 for c in name):
        raise Problem("文件名或相对路径无效。")
    return name


def site_index(z):
    entries = {}
    total = 0
    if len(z.infolist())>2500:
        raise Problem("网站包最多包含 2500 项。")
    for member in z.infolist():
        if member.is_dir():
            continue
        name = legal_name(member.filename)
        if name!=member.filename or name in entries or member.flag_bits&1 or stat.S_ISLNK(member.external_attr>>16):
            raise Problem("网站包包含重名、链接、加密或无效的路径。")
        total += member.file_size
        if total>MAX_BYTES or member.file_size>64*1024**2:
            raise Problem("网站包解压后过大。")
        entries[name]=member
    possible = sorted((n for n in entries if n.lower().split("/")[-1] in ("index.html","index.htm")),key=lambda n:(n.count("/"),len(n),n))
    if not possible:
        raise Problem("网站包缺少 index.html 入口。")
    return entries,possible[0]


def site_entry(path):
    try:
        with zipfile.ZipFile(path) as archive:
            return site_index(archive)[1]
    except (zipfile.BadZipFile,NotImplementedError,RuntimeError):
        raise Problem("网站包无法读取，请使用含 index.html 的 ZIP。") from None


def object_body():
    data=request.get_json()
    if not isinstance(data,dict):
        raise Problem("需要 JSON 对象。")
    return data


def incoming(lib, local):
    uploads = request.files.getlist("files") if request.mimetype=="multipart/form-data" else []
    if request.mimetype=="multipart/form-data":
        try:
            data = json.loads(request.form.get("meta","{}"))
        except ValueError:
            raise Problem("meta 必须是 JSON 对象。") from None
        if not isinstance(data,dict):
            raise Problem("meta 必须是 JSON 对象。")
    else:
        data = object_body()
    paths = data.get("paths",[])
    if not isinstance(paths,list) or not all(isinstance(s,str) for s in paths) or len(uploads)+len(paths)>128:
        raise Problem("每版最多可包含 128 个文件。")
    if paths and not local:
        raise Problem("本机路径导入仅在单机模式提供。",403)
    rows = []
    seen = set()
    size = 0
    def store(name,stream,source=None):
        nonlocal size
        name = legal_name(name)
        if name.casefold() in seen:
            raise Problem("同一版本中不能有相同的文件路径。")
        if "catalog_temp" not in g:
            g.catalog_temp=tempfile.TemporaryDirectory(dir=lib.blobs,prefix=".upload-")
        staged=Path(g.catalog_temp.name)/str(len(rows))
        with staged.open("xb") as out:
            digest,count=digest_stream(stream,out)
            out.flush()
            os.fsync(out.fileno())
        size += count
        if size>MAX_BYTES:
            raise Problem("每个版本的文件总量最多 256 MiB。",413)
        rows.append({"name":name,"digest":digest,"size":count,"source":source,"staged":staged})
        seen.add(name.casefold())
    for entry in uploads:
        store(entry.filename,entry.stream)
    for value in paths:
        path = Path(value)
        if not path.is_absolute() or value.startswith(("\\\\","//")) or not path.is_file():
            raise Problem("请输入本机已有文件的绝对路径。")
        path = path.resolve(strict=True)
        if size+path.stat().st_size>MAX_BYTES:
            raise Problem("每个版本的文件总量最多 256 MiB。",413)
        with path.open("rb") as stream:
            store(path.name,stream,str(path))
    return data,rows


def validate_site(lib,rows,kind):
    if kind=="site" and rows:
        if rows[0]["name"].lower().endswith(".zip"):
            site_entry(rows[0].get("staged") or lib.path(rows[0]["digest"]))
        elif not any(PurePosixPath(r["name"]).name.lower() in ("index.html","index.htm") for r in rows):
            raise Problem("网站素材需要含 index.html 的 ZIP 或一组带入口的文件。")


def register_catalog(app,lib,shared,updater=None):
    primary = lib
    lib = LocalProxy(lambda: getattr(g, "owner_directory", getattr(g, "guest_library", primary)))
    api=Blueprint("catalog",__name__,url_prefix="/api/v1")
    local=not shared

    def modeling_info():
        # Discovery only. Browsers and LAN clients cannot submit scripts or start processes.
        data = {"guide": "/library-ui/manual/modeling/SKILL.md",
                "submit": "/api/v1/scene-import", "local_runner": None}
        if (not g.access and g.actor["role"] == "lead" and access_keys.local_owner_request()
                and (local or request.environ.get("SERVER_PORT") == app.config.get("OWNER_PORT"))
                and getattr(updater, "home", None) and sys.platform == "win32"):
            from .modeling import perform
            state = perform(updater.home, "status")
            prefix = [sys.executable]
            cwd = Path(sys.executable).parent
            if not getattr(sys, "frozen", False):
                cwd = Path(__file__).resolve().parents[1]
                prefix += ["-m", "assetlibrary.cli"]
            data["local_runner"] = dict(installed=state["installed"], version=state["version"],
                cwd=str(cwd), argv=prefix + ["model", "--component-home", str(updater.home)])
        return data

    def desktop_settings_available():
        return (callable(getattr(updater,"open_settings",None)) and g.actor["role"]=="lead"
                and access_keys.local_owner_request() and (local or request.environ.get("SERVER_PORT")==app.config.get("OWNER_PORT")))

    def desktop_catalogs():
        if (g.actor["role"] == "lead" and access_keys.local_owner_request()
                and (local or request.environ.get("SERVER_PORT") == app.config.get("OWNER_PORT"))):
            return app.config.get("DESKTOP_CATALOGS")

    @api.get("/shared-directories")
    def shared_directories():
        rows = getattr(g, "shared_rows", None)
        if rows is None:
            raise Problem("当前没有开放跨目录浏览。", 403)
        items = request.args.get("items")
        if items not in (None, "assets", "scenes"):
            raise Problem("请选择资产或场景。", 400)
        return {"directories":local_catalogs.directories(None, lib.root, items=items, shared_rows=rows)}

    @api.get("/desktop/directories")
    def desktop_directories():
        desktop = desktop_catalogs()
        if desktop is None:
            raise Problem("请在服务电脑上查看本机各库。", 403)
        items = request.args.get("items")
        if items not in (None, "assets", "scenes"):
            raise Problem("请选择资产或场景。", 400)
        return {"directories": local_catalogs.directories(desktop.preferences.parent, lib.root, items=items)}

    @api.post("/desktop/directories/<key>/open")
    def open_local_scene_library(key):
        desktop = desktop_catalogs()
        if desktop is None:
            raise Problem("请在服务电脑上查看本机各库。", 403)
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict) or ("asset" in data and not isinstance(data["asset"], str)):
            raise Problem("请选择要浏览的资产。", 400)
        cursor = data.get("dependencies")
        if "dependencies" in data and (not isinstance(cursor, list) or len(cursor) != 2 or
                                       not all(isinstance(value, str) for value in cursor)):
            raise Problem("作品依赖分页参数无效。", 400)
        if "binding" in data:
            target = local_catalogs.RegisteredLibrary(desktop.registered_directory(key), data["binding"])
            with target.connect() as db:
                if "work" in data:
                    lookup(db, "works", data["work"])
        result = {"url": desktop.open_local_view(key)}
        saved = desktop.registered_directory(key)
        if not saved:
            raise Problem("文件目录未登记。", 404)
        if "asset" in data:
            result["asset"] = local_catalogs.versions(saved, data["asset"])
        if cursor is not None:
            from .snapshots import dependency_page
            with local_catalogs.saved_index(saved) as db:
                result["dependencies"] = dependency_page(db, *cursor)
        return result

    @api.get("/desktop/directories/<key>/covers/<version>")
    def local_directory_cover(key, version):
        desktop = desktop_catalogs()
        if desktop is None:
            raise Problem("请在服务电脑上查看本机各目录。", 403)
        saved = desktop.registered_directory(key)
        if not saved:
            raise Problem("文件目录未登记。", 404)
        return send_cover(local_catalogs.cover_path(saved, version))

    @api.post("/desktop/settings")
    def open_desktop_settings():
        if not desktop_settings_available():
            raise Problem("请在服务电脑上打开桌面设置。",403)
        updater.open_settings()
        return {"opened":True}

    @api.route("/desktop/language", methods=["GET", "POST"])
    def desktop_language():
        preference = getattr(updater, "language_preferences", None)
        available = preference is not None and desktop_settings_available()
        if request.method == "GET":
            return {"language": preference.language if available else None}
        if not available:
            raise Problem("请在服务电脑上打开桌面设置。", 403)
        data = request.get_json(silent=True)
        language = data.get("language") if isinstance(data, dict) else None
        if language not in ("en", "zh-CN"):
            raise Problem("请选择简体中文或英文。")
        preference.set(language)
        return {"language": preference.language}

    @app.teardown_request
    def remove_staging(error):
        staged=g.pop("catalog_temp",None)
        if staged:staged.cleanup()

    @app.get("/library/")
    def library_home():
        return send_file(UI/"index.html")

    @app.get("/llms.txt")
    def ingest_guide():
        return send_file(UI/"manual"/"llms.txt",mimetype="text/plain")

    app.add_url_rule("/agent.json",view_func=agent_discovery)

    @app.get("/library-ui/<path:name>")
    def library_static(name):
        response=send_from_directory(UI,name)
        if name=="migrate.html" and local:
            response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors http://127.0.0.1:8765 http://localhost:8765; base-uri 'none'; form-action 'none'"
        return response

    @api.before_request
    def write_permission():
        if "directory" in request.args:
            desktop = desktop_catalogs()
            allowed = {"item", "move", "trash_preview", "trash_batch", "trash", "scene_package",
                       "download", "info", "tag_modify", "listing", "trash_folders", "restore_folder", "purge"}
            if desktop is None or request.endpoint.split(".")[-1] not in allowed or g.access:
                raise Problem("此操作需要服务电脑上的目录管理权限。", 403)
            saved = desktop.registered_directory(request.args["directory"])
            g.owner_directory = local_catalogs.RegisteredLibrary(saved, request.args.get("binding"))
            if request.method in ("GET", "HEAD") and request.endpoint in {"catalog.download", "catalog.scene_package"}:
                with lib.connect() as db:
                    if not db.execute("SELECT 1 FROM versions v JOIN media m ON m.asset=v.asset "
                                      "WHERE v.id=? AND m.deleted IS NULL", (request.view_args["version"],)).fetchone():
                        raise Problem("版本已不可用。", 404)
        if request.method not in ("GET","HEAD","OPTIONS"):
            if not (g.access and request.endpoint in access_keys.WRITE_FLAGS and g.access[access_keys.WRITE_FLAGS[request.endpoint]]):
                team.allowed(g.actor)

    @api.get("/info")
    def info():
        with lib.connect() as db:
            instance_id=db.execute("SELECT instance_id FROM library_identity").fetchone()[0]
            library_name=db.execute("SELECT name FROM library_identity").fetchone()[0] if g.actor["role"]=="lead" else None
            folders=[dict(r) for r in db.execute("SELECT f.*,f.rowid AS color_order,c.color FROM folders f LEFT JOIN folder_colors c ON c.folder=f.id ORDER BY f.name COLLATE NOCASE")]
            tags=[dict(r) for r in db.execute("SELECT t.id,t.name,count(m.asset) AS count FROM tags t LEFT JOIN labels l ON l.tag=t.id LEFT JOIN media m ON m.asset=l.asset AND m.deleted IS NULL GROUP BY t.id ORDER BY t.normalized")]
            counts=dict(db.execute("SELECT kind,count(*) FROM media WHERE deleted IS NULL GROUP BY kind"))
            unassigned=db.execute("SELECT count(*) FROM media WHERE folder IS NULL AND deleted IS NULL").fetchone()[0]
            trash=db.execute("SELECT count(*) FROM media WHERE deleted IS NOT NULL").fetchone()[0]
            saved=[dict(r) for r in db.execute("SELECT * FROM quick_filters ORDER BY name COLLATE NOCASE")]
            empty = set(catalog.empty_branches(db))
            if g.actor["role"] != "lead":
                trash = 0
            if g.access:
                counts,unassigned,tags=access_keys.scoped_info(db,g.access)
                trash=0
                saved=[]
                if not g.access["all_folders"]:
                    ids={r[0] for r in db.execute(access_keys.FOLDERS,(g.access["id"],))}
                    folders=[f for f in folders if f["id"] in ids]
                    for f in folders:
                        if f["parent"] not in ids:
                            f["parent"]=None
            scene_folders = dict(db.execute(
                "SELECT folder,count(*) FROM media WHERE kind='scene' AND deleted IS NULL GROUP BY folder"))
            visible_ids = {f["id"] for f in folders}
            scene_counts = {folder or "unassigned": n for folder,n in scene_folders.items()
                            if folder in visible_ids or (folder is None and (not g.access or g.access["all_folders"]))}
            # A key's paths start at the visible roots, after permission filtering.
            by_id={f["id"]:f for f in folders}
            for folder in folders:
                parts=[]
                seen=set()
                current=folder
                while current and current["id"] not in seen:
                    seen.add(current["id"])
                    parts.append(current["name"])
                    current=by_id.get(current["parent"])
                folder["path"]=parts[::-1]
                folder["automatic_color"]=catalog.automatic_folder_color(folder["color_order"])
        return {"modeling":modeling_info(), "ingest_guide":"/llms.txt","ingest_summary":"系列归入资产组，每个可独立复用的条目建一件素材，运行依赖随版本保存。",
                "access_key":bool(g.access),"restricted_folders":bool(g.access and not g.access["all_folders"]),
                "can_download":not g.access or bool(g.access["can_download"]),
                "can_create":g.actor["role"]=="lead" or bool(g.access and g.access["can_create"]),
                "can_group":g.actor["role"]=="lead" or bool(g.access and g.access["can_group"]),
                "can_upload":g.actor["role"]=="lead" or bool(g.access and g.access["can_upload"]),
                "version":__version__,"revision":REVISION,"build_number":BUILD,"build_commit":COMMIT,"development_checkout":DEVELOPMENT_CHECKOUT,"library_name":library_name,"instance_id":instance_id,
                "desktop_settings":desktop_settings_available(),"local_directories":desktop_catalogs() is not None,
                "empty_folders":sorted(empty & visible_ids),"folders":folders,"tags":tags,"types":{k:v[0] for k,v in catalog.MEDIA.items()},
                "scene_limit":scenes.MAX_INSTANCES,"scene_counts":scene_counts,"counts":counts,"trash":trash,"saved":saved,"root":str(lib.root) if local else None,"local":local,
                "can_manage":g.actor["role"]=="lead","member_name":g.actor["name"],"guest":g.actor["role"]=="guest",
                "unassigned":unassigned,"features":["folder_scopes","batch_move","folder_colors","batch_trash"]+
                (["dependency_tree"] if local or g.actor["role"]=="lead" else [])+
                (["shared_directories"] if getattr(g,"shared_rows",None) is not None else [])}

    def write(data,rows,action,status=200):
        with lib.connect(write=True) as db:
            scope="local" if local else "shared"
            if g.access:
                active=access_keys.auth(db,request.cookies.get(access_keys.COOKIE))
                if not active or not active[access_keys.WRITE_FLAGS[request.endpoint]]:
                    raise Problem("此密钥的上传权限已失效。",403)
                scope="key-"+active["id"]
                if request.endpoint=="catalog.folder_create":
                    access_keys.allowed_folder(db,active,data.get("parent"))
                elif request.endpoint=="catalog.create":
                    access_keys.allowed_folder(db,active,data.get("folder"))
                    if rows and not active["can_upload"]:
                        raise Problem("此密钥不能上传文件。",403)
                else:
                    access_keys.allowed_asset(db,active,request.view_args["key"])
            def apply():
                value=action(db)
                for row in rows:
                    lib.publish_file(row["staged"],row["digest"],row["size"])
                return value
            if hasattr(g, "owner_directory") and request.endpoint in {"catalog.move", "catalog.trash_batch"}:
                if not isinstance(data.get("items"), list) or "folder" in data and request.endpoint=="catalog.trash_batch":
                    raise Problem("需要逐项确认来源和版本。")
                for entry in data["items"]:
                    if not isinstance(entry,dict) or "version" not in entry:
                        raise Problem("请刷新后重新选择版本。",409)
                    latest = db.execute("SELECT id FROM versions WHERE asset=? ORDER BY num DESC LIMIT 1",
                                        (entry.get("id"),)).fetchone()
                    if (latest[0] if latest else None) != entry["version"]:
                        raise Problem("资产版本已变化，请重新选择。",409)
            result=catalog.once(db,request.headers.get("Idempotency-Key"),scope+" "+request.method+" "+request.path,data,rows,apply)
            if local:
                for version in result.get("versions",[]):
                    for entry in version["files"]:
                        entry["path"]=str(lib.path(entry["digest"]))
        if request.endpoint in ("catalog.create","catalog.version_add"):
            notes=[]
            if result.get("folder") is None:
                notes.append("素材位于「未分组」。系列条目请归入对应资产组，并向使用者提供组入口。")
            if sum(row["name"].lower().endswith((".html",".htm")) for row in rows)>1:
                notes.append("本版含多个网页入口。若其中有可独立复用的镜头或组件，请分别建成素材；共同组成一个工具的页面可保存在同一版。")
            if notes:
                result["ingest_notes"]=notes
        return jsonify(result),status

    @api.post("/folders")
    def folder_create():
        data=object_body()
        return write(data,[],lambda db:catalog.create_folder(db,data),201)

    @api.post("/scene-import/matches")
    def scene_import_matches():
        team.allowed(g.actor)
        request.max_content_length=8*1024**2
        with lib.connect() as db:
            return scene_import.matches(db,object_body().get("models"))

    @api.post("/scene-import")
    def scene_import_commit():
        team.allowed(g.actor)
        request.max_content_length=scene_import.REQUEST_LIMIT
        upload=request.files.get("file")
        if not upload or not upload.filename:
            raise Problem("请选择场景 ZIP。")
        try:
            plan=json.loads(request.form.get("plan",""))
            if not isinstance(plan,dict):
                raise Problem("缺少导入选项。")
            with tempfile.TemporaryDirectory(dir=lib.blobs,prefix=".scene-import-") as temp:
                batch=scene_import.Batch(temp,plan)
                batch.read(upload.stream,upload.filename)
                upload.stream.seek(0)
                digest,_=digest_stream(upload.stream)
                with lib.connect(write=True) as db:
                    operation="scene-import "+g.actor["id"]
                    result=catalog.once(db,request.headers.get("Idempotency-Key"),operation,
                                        {"plan":plan,"digest":digest,"name":upload.filename},[],lambda:batch.commit(lib,db,digest))
                return jsonify(result),201
        except (zipfile.BadZipFile,NotImplementedError,UnicodeError,ValueError,RecursionError,EOFError):
            raise Problem("无法读取 ZIP 或场景清单，请重新选择览库场景包。") from None

    @api.post("/filters")
    def filter_save():
        data=object_body()
        def save(db):
            name=field(data,"name",80,required=True)
            raw=field(data,"query",3000,required=True)
            parts=parse_qsl(raw)
            if not parts or any(k not in {"folder","q","kind","extension","tag","sort","trash","include_children"} for k,v in parts):
                raise Problem("此查询包含无法保存的筛选条件。")
            if any(k=="include_children" and v not in ("0","1") for k,v in parts):
                raise Problem("include_children 只接受 0 或 1。")
            if db.execute("SELECT 1 FROM quick_filters WHERE name=?",(name,)).fetchone():
                raise Problem("已有同名的常用筛选。",409)
            key=ident()
            db.execute("INSERT INTO quick_filters VALUES(?,?,?)",(key,name,urlencode(parts)))
            return {"id":key}
        return write(data,[],save,201)

    @api.delete("/filters/<key>")
    def filter_delete(key):
        def remove(db):
            lookup(db,"quick_filters",key)
            db.execute("DELETE FROM quick_filters WHERE id=?",(key,))
            return {"id":key}
        return write({},[],remove)

    @api.delete("/folders/<key>")
    def folder_remove(key):
        def remove(db):
            lookup(db,"folders",key)
            if db.execute("SELECT 1 FROM folders WHERE parent=? UNION ALL SELECT 1 FROM media WHERE folder=? LIMIT 1",(key,key)).fetchone():
                raise Problem("请先移出素材（含回收站）和子组，再删除空组。",409)
            db.execute("DELETE FROM folders WHERE id=?",(key,))
            return {"id":key}
        return write({},[],remove)

    @api.patch("/folders/<key>")
    def folder_edit(key):
        data=object_body()
        return write(data,[],lambda db:catalog.edit_folder(db,key,data))

    @api.route("/tags/<key>",methods=["PATCH","DELETE"])
    def tag_modify(key):
        data=object_body() if request.method=="PATCH" else {}
        def change(db):
            current_tag=lookup(db,"tags",key)
            affected=[r[0] for r in db.execute("SELECT asset FROM labels WHERE tag=?",(key,))]
            if request.method=="DELETE":
                db.execute("DELETE FROM labels WHERE tag=?",(key,))
                db.execute("DELETE FROM tags WHERE id=?",(key,))
            else:
                name=field(data,"name",60,required=True)
                if db.execute("SELECT 1 FROM tags WHERE normalized=? AND id<>?",(catalog.normalize(name),key)).fetchone():
                    raise Problem("已有同名标签。",409)
                db.execute("UPDATE tags SET name=?,normalized=? WHERE id=?",(name,catalog.normalize(name),key))
                for saved in db.execute("SELECT id,query FROM quick_filters").fetchall():
                    parts = parse_qsl(saved["query"])
                    updated = [(k, name if k=="tag" and catalog.normalize(v)==current_tag["normalized"] else v)
                               for k,v in parts]
                    if updated != parts:
                        db.execute("UPDATE quick_filters SET query=? WHERE id=?", (urlencode(updated),saved["id"]))
            for asset in affected:
                db.execute("UPDATE media SET rev=rev+1,modified=? WHERE asset=?",(now(),asset))
                catalog.reindex(db,asset)
            return {"id":key}
        return write(data,[],change)

    @api.get("/assets")
    def listing():
        with lib.connect() as db:
            result=catalog.search(db,request.args,branch_key=g.access["id"] if g.access and not g.access["all_folders"] else None,
                                  live_models_only=bool(g.access) or g.actor["role"]!="lead")
            if g.access and not g.access["can_download"]:
                for item in result["items"]:
                    if access_keys.original_cover(db,item["preview"]):
                        item["preview"]=None
            return result

    @api.get("/assets/<key>")
    def item(key):
        with lib.connect() as db:
            item=catalog.detail(lib,db,key,local)
            if hasattr(g, "shared_source"):
                local_catalogs.qualify_item(g.shared_source, item)
            if g.access and not g.access["can_download"] and access_keys.original_cover(db,item["preview"]):
                item["preview"]=None
            return item

    @api.post("/trash/preview")
    def trash_preview():
        with lib.connect() as db:
            return recycle.preview(lib, db, object_body())[0]

    @api.post("/trash")
    def trash_batch():
        data = object_body()
        return write(data, [], lambda db: recycle.apply(lib, db, data))

    @api.get("/trash/folders")
    def trash_folders():
        if g.actor["role"] != "lead":
            raise Problem("仅管理员可查看已删除的资产组。", 403)
        with lib.connect() as db:
            return {"items": recycle.groups(db)}

    @api.post("/trash/folders/<key>/restore")
    def restore_folder(key):
        return write({}, [], lambda db: recycle.restore(db, key))

    @api.post("/trash/purge")
    def purge():
        data = object_body()
        garbage = set()
        response = write(data, [], lambda db: recycle.purge(lib, db, data, garbage))
        # Only reclaim bytes after a successful commit, never on rollback or replay.
        if garbage:
            recycle.reclaim(lib, garbage)
        return response

    @api.post("/assets/move")
    def move():
        data=object_body()
        return write(data,[],lambda db:catalog.move_assets(db,data))

    @api.post("/assets")
    def create():
        data,rows=incoming(lib,local)
        if rows and not data.get("kind") and rows[0]["name"].lower().endswith(".zip"):
            try:
                site_entry(rows[0]["staged"])
                data["kind"]="site"
            except Problem:
                data["kind"]="other"
        validate_site(lib,rows,data.get("kind"))
        def apply(db):
            key=catalog.create(lib,db,data,rows)
            return catalog.detail(lib,db,key,local)
        return write(data,rows,apply,201)

    @api.patch("/assets/<key>")
    def edit(key):
        data=object_body()
        def apply(db):
            catalog.change_meta(db,key,data)
            return catalog.detail(lib,db,key,local)
        return write(data,[],apply)

    @api.post("/assets/<key>/versions")
    def version_add(key):
        data,rows=incoming(lib,local)
        def apply(db):
            meta=catalog.require_live(db,key,data.get("rev"))
            validate_site(lib,rows,meta["kind"])
            version_rows = rows
            if "scene_base" in data:
                from .scenes import inherit_attachments
                if meta["kind"] != "scene":
                    raise Problem("只有场景可沿用版本附件。")
                version_rows = inherit_attachments(db, key, rows, data)
            catalog.make_version(lib,db,key,version_rows,field(data,"note",1500))
            return catalog.detail(lib,db,key,local)
        return write(data,rows,apply,201)

    @api.post("/assets/<key>/versions/<version>/restore")
    def version_restore(key,version):
        data=object_body()
        def apply(db):
            catalog.restore_version(lib,db,key,version,data.get("rev"))
            return catalog.detail(lib,db,key,local)
        return write(data,[],apply,201)

    @api.get("/assets/<key>/scene-usage")
    def scene_usage(key):
        from .scenes import scene_usage
        team.allowed(g.actor)
        with lib.connect() as db:
            lookup(db,"assets",key)
            return scene_usage(lib, db, key)

    @api.get("/versions/<version>/scene-package")
    def scene_package(version):
        from .scene_package import plan, archive
        with lib.connect() as db:
            package = plan(lib, db, version, g.actor, g.access)
        if request.args.get("check") == "1":
            return {"models":len(package["models"])}
        bundle = archive(package, UI)
        return send_file(bundle, mimetype="application/zip", download_name=package["name"]+".zip",
                         as_attachment=True,conditional=False)

    @api.delete("/assets/<key>")
    @api.post("/assets/<key>/restore")
    def trash(key):
        data=object_body()
        restoring=request.method=="POST"
        def apply(db):
            catalog.require_live(db,key,data.get("rev"),trash=restoring)
            db.execute("UPDATE media SET deleted=?,modified=?,rev=rev+1 WHERE asset=?",(None if restoring else now(),now(),key))
            return catalog.detail(lib,db,key,local)
        return write(data,[],apply)

    def file_record(version,ordinal):
        with lib.connect() as db:
            row=db.execute("SELECT * FROM files WHERE version=? AND ordinal=?",(version,ordinal)).fetchone()
            if row is None:
                raise Problem("找不到这个版本文件。",404)
            return dict(row)

    def reply(path,name,attachment):
        return send_file(path,mimetype=mime(name),download_name=PurePosixPath(name).name,as_attachment=attachment,conditional=True)

    @api.get("/versions/<version>/files/<int:ordinal>")
    def download(version,ordinal):
        if request.args.get("original")=="1":
            from . import storage
            from .handoff import member_allowed
            with lib.connect() as db:
                member_allowed(db,version,g.actor)
                files=catalog.external_files(db,version)
                if ordinal>=len(files):
                    raise Problem("找不到这个登记原件。",404)
                member=files[ordinal]
                root=storage.mounted(lookup(db,"storage_roots",member["root_id"]))
                path=storage.safe_path(root,member["path"])
            bundle=tempfile.TemporaryFile()
            try:
                if not path.is_file():
                    raise Problem("原件不在登记位置。",422)
                with path.open("rb") as original:
                    if digest_stream(original,bundle)!=(member["sha256"],member["bytes"]):
                        raise Problem("原件内容已变化，请找回对应版本。",409)
                bundle.seek(0)
                res=reply(bundle,member["part_key"],True)
                res.headers["Content-Security-Policy"]="sandbox; default-src 'none'"
                return res
            except BaseException:
                bundle.close()
                raise
        row=file_record(version,ordinal)
        inline=request.args.get("inline")=="1"
        if catalog.kind_for(row["name"]) in ("html","other") or mime(row["name"]) in ("text/javascript","text/css"):
            inline=False
        res=reply(lib.path(row["digest"]),row["name"],not inline)
        res.headers["Content-Security-Policy"]="sandbox; default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'self'"
        return res

    @api.post("/versions/<version>/files/<int:ordinal>/export")
    def named_copy(version,ordinal):
        if not local:raise Problem("本机文件副本仅在单机模式提供。",403)
        data=object_body()
        row=file_record(version,ordinal)
        with lib.connect() as db:
            v=lookup(db,"versions",version)
        name=PurePosixPath(row["name"]).name
        reserved=ntpath.isreserved(name) if hasattr(ntpath,"isreserved") else PureWindowsPath(name).is_reserved()
        if any(c in name for c in '<>:"|?*') or name.endswith(("."," ")) or reserved:
            raise Problem("此文件名不适用于本机文件夹，可使用下载功能另存。")
        root=lib.root/"exports"
        base=root/v["asset"]/("V"+str(v["num"]))/str(ordinal)
        dest=(base/name).resolve()
        if not dest.is_relative_to(lib.root) or not dest.is_relative_to(root):
            raise Problem("副本路径超出存储库目录。")
        base.mkdir(parents=True,exist_ok=True)
        def verify():
            with dest.open("rb") as stream:
                if digest_stream(stream)!=(row["digest"],row["size"]):
                    raise Problem("这份工作副本已在外部修改。可用下载另存原文件，或将改动上传为新版本。",409)
        if dest.exists():
            verify()
        else:
            fd,tmp=tempfile.mkstemp(dir=base,prefix=".export-")
            try:
                with os.fdopen(fd,"wb") as out,lib.path(row["digest"]).open("rb") as src:
                    if digest_stream(src,out)!=(row["digest"],row["size"]):
                        raise Problem("库内原件校验失败。",409)
                    out.flush();os.fsync(out.fileno())
                try:
                    if os.name=="nt":os.rename(tmp,dest)
                    else:os.link(tmp,dest)
                except FileExistsError:verify()
            finally:
                Path(tmp).unlink(missing_ok=True)
        if data.get("reveal") is True and os.name=="nt":
            explorer=Path(os.environ["SystemRoot"])/"explorer.exe"
            subprocess.Popen([str(explorer),"/select,"+str(dest)])
        return {"path":str(dest),"digest":row["digest"]}

    @api.get("/versions/<version>/cover")
    def cover(version):
        with lib.connect() as db:
            v=lookup(db,"versions",version)
            if g.access and not g.access["can_download"] and access_keys.original_cover(db,v["preview"]):
                raise Problem("此封面使用了原文件，此密钥无原件读取权限。",403)
        if not v["preview"]:
            raise Problem("此版本没有封面。",404)
        return send_cover(lib.path(v["preview"]))

    def send_cover(path):
        from .web import image_type
        try:
            with path.open("rb") as stream:
                typ=image_type(stream.read(12))
        except OSError:
            raise Problem("此版本的封面不可用。", 404) from None
        if not typ: raise Problem("封面格式无效。",415)
        return send_file(path,mimetype=typ)

    def view_url(version,ordinal,name):
        if hasattr(g, "shared_source"):
            version = g.shared_source + "~" + version
        return f"/api/v1/view/{version}/{ordinal}/"+quote(name,safe="/")

    @api.get("/versions/<version>/open/<int:ordinal>")
    def open_site(version,ordinal):
        row=file_record(version,ordinal)
        name=row["name"]
        if name.lower().endswith(".zip"):
            name=site_entry(lib.path(row["digest"]))
        return redirect(view_url(version,ordinal,name))

    @api.get("/view/<version>/<int:ordinal>/<path:relative>")
    def site_resource(version,ordinal,relative):
        row=file_record(version,ordinal)
        name=legal_name(relative)
        if row["name"].lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(lib.path(row["digest"])) as archive:
                    entries,_=site_index(archive)
                    if name not in entries: raise Problem("网站包内没有这个文件。",404)
                    res=reply(io.BytesIO(archive.read(entries[name])),name,False)
            except (zipfile.BadZipFile,NotImplementedError,RuntimeError):
                raise Problem("网站包无法读取。") from None
        else:
            with lib.connect() as db:
                file=db.execute("SELECT digest FROM files WHERE version=? AND name=?",(version,name)).fetchone()
            if file is None: raise Problem("网页依赖文件不存在。",404)
            res=reply(lib.path(file["digest"]),name,False)
        scope=request.host_url.rstrip("/")+view_url(version,ordinal,"")
        # A preview may load its own static resources, but has an opaque origin.
        res.headers["Content-Security-Policy"]=("sandbox allow-scripts; default-src 'none'; script-src 'unsafe-inline' "+scope+
            "; style-src 'unsafe-inline' "+scope+"; img-src data: "+scope+"; font-src "+scope+"; media-src "+scope+
            "; connect-src 'none'; frame-ancestors 'self'; form-action 'none'; base-uri 'none'")
        if request.headers.get("Origin")=="null":
            res.headers["Access-Control-Allow-Origin"]="null"
            res.headers["Vary"]="Origin"
        return res

    @api.get("/openapi.json")
    def spec():
        from .contract import contract
        return jsonify(contract())

    app.register_blueprint(api)
