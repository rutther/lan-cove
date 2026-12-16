"""Disk-backed media catalog. Asset versions are immutable sets of named files."""
import colorsys
import hashlib
import json
import re
import sqlite3
import unicodedata
from pathlib import PurePosixPath

from .library import Problem, field, ident, lookup, now

MEDIA = {
    "scene": ("三维场景", ""),
    "model": ("3D 模型", "glb gltf blend fbx obj stl usdz usd usda usdc abc dae 3ds ply"),
    "drawing": ("2D 设计", "svg ai psd psb eps fig kra ora afdesign"),
    "image": ("图片", "png jpg jpeg gif webp avif bmp tif tiff exr"),
    "video": ("视频", "mp4 webm mov mkv avi m4v ogv"),
    "audio": ("音频", "wav mp3 flac aac m4a ogg opus"),
    "html": ("HTML 网页", "html htm"),
    "site": ("网站包", ""),
    "component": ("Web 组件", "vue svelte jsx tsx"),
    "cad": ("CAD 图纸", "dwg dxf step stp iges igs fcstd sldprt sldasm"),
    "animation": ("动画工程", "aep aet fla anim bvh lottie riv"),
    "document": ("文档与笔记", "pdf doc docx odt rtf xournal xopp note goodnotes"),
    "text": ("文本", "txt md csv json yaml yml srt vtt xml py js mjs cjs ts css scss glsl wgsl vert frag mdx"),
    "other": ("其他文件", ""),
}
LEGACY = {"component":"文档","cad":"模型","animation":"动画","document":"文档","model":"模型","drawing":"图像","image":"图像","video":"动画","audio":"其他","html":"文档","site":"其他","text":"文档","other":"其他"}
LEGACY["scene"] = "模型"
CATALOG_SCHEMA = """
CREATE TABLE IF NOT EXISTS recycled_groups(
 id TEXT PRIMARY KEY,name TEXT NOT NULL,deleted TEXT NOT NULL,contents TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS folders(id TEXT PRIMARY KEY,parent TEXT REFERENCES folders(id),name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS folder_colors(folder TEXT PRIMARY KEY REFERENCES folders(id) ON DELETE CASCADE,color TEXT NOT NULL);
CREATE UNIQUE INDEX IF NOT EXISTS folder_names ON folders(COALESCE(parent,''),name COLLATE NOCASE);
CREATE TABLE IF NOT EXISTS media(asset TEXT PRIMARY KEY REFERENCES assets(id),folder TEXT REFERENCES folders(id),
 kind TEXT NOT NULL,rev INTEGER NOT NULL,deleted TEXT,modified TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS media_folder ON media(folder,deleted,kind);
CREATE TABLE IF NOT EXISTS files(version TEXT NOT NULL REFERENCES versions(id),ordinal INTEGER NOT NULL,
 name TEXT NOT NULL,digest TEXT NOT NULL,size INTEGER NOT NULL,source TEXT,PRIMARY KEY(version,ordinal),UNIQUE(version,name));
CREATE TABLE IF NOT EXISTS scene_model_files(scene_version TEXT NOT NULL REFERENCES versions(id),
 model_version TEXT NOT NULL,ordinal INTEGER NOT NULL,PRIMARY KEY(scene_version,model_version,ordinal),
 FOREIGN KEY(model_version,ordinal) REFERENCES files(version,ordinal)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS tags(id TEXT PRIMARY KEY,name TEXT NOT NULL,normalized TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS labels(asset TEXT NOT NULL REFERENCES assets(id),tag TEXT NOT NULL REFERENCES tags(id),PRIMARY KEY(asset,tag));
CREATE INDEX IF NOT EXISTS label_tag ON labels(tag,asset);
CREATE TABLE IF NOT EXISTS search_docs(asset TEXT PRIMARY KEY REFERENCES assets(id),body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS search_terms(term TEXT NOT NULL,asset TEXT NOT NULL REFERENCES assets(id),PRIMARY KEY(term,asset)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS term_asset ON search_terms(asset);
CREATE TABLE IF NOT EXISTS catalog_requests(key TEXT PRIMARY KEY,signature TEXT NOT NULL,result TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS imported_scene_models(source_ref TEXT NOT NULL,digest TEXT NOT NULL,version TEXT NOT NULL REFERENCES versions(id) ON DELETE CASCADE,PRIMARY KEY(source_ref,digest));
CREATE TABLE IF NOT EXISTS imported_selection_assets(source_ref TEXT NOT NULL,signature TEXT NOT NULL,version TEXT NOT NULL REFERENCES versions(id) ON DELETE CASCADE,PRIMARY KEY(source_ref,signature));
CREATE TABLE IF NOT EXISTS scene_origins(version TEXT PRIMARY KEY REFERENCES versions(id) ON DELETE CASCADE,source_asset TEXT NOT NULL,source_version TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scene_source_identity ON scene_origins(source_asset,source_version);
CREATE INDEX IF NOT EXISTS imported_selection_version ON imported_selection_assets(version);
CREATE INDEX IF NOT EXISTS imported_model_version ON imported_scene_models(version,digest);
CREATE TABLE IF NOT EXISTS imported_scene_versions(archive TEXT NOT NULL,idx INTEGER NOT NULL,version TEXT NOT NULL REFERENCES versions(id) ON DELETE CASCADE,PRIMARY KEY(archive,idx,version));
CREATE TABLE IF NOT EXISTS quick_filters(id TEXT PRIMARY KEY,name TEXT NOT NULL UNIQUE COLLATE NOCASE,query TEXT NOT NULL);
"""
TABLES = "recycled_groups folders folder_colors media files scene_model_files tags labels search_docs search_terms catalog_requests quick_filters imported_scene_models imported_scene_versions imported_selection_assets scene_origins".split()
INDEXES = "folder_names media_folder label_tag term_asset imported_selection_version imported_model_version scene_source_identity".split()


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold().strip()


def kind_for(name):
    ext = PurePosixPath(name).suffix.lower().lstrip(".")
    return next((k for k, (_, exts) in MEDIA.items() if ext in exts.split()), "other")


def preview_mode(name, asset_kind=None):
    ext = PurePosixPath(name).suffix.lower()
    if ext == ".glb":
        return "model"
    if ext in (".html", ".htm") or (ext == ".zip" and asset_kind == "site"):
        return "web"
    if ext in (".png", ".jpg", ".jpeg", ".svg", ".gif", ".webp", ".avif", ".bmp"):
        return "image"
    if ext in (".mp4", ".webm", ".m4v", ".ogv"):
        return "video"
    if ext in (".wav", ".mp3", ".m4a", ".ogg", ".opus", ".flac", ".aac"):
        return "audio"
    if kind_for(name) in ("text", "component"):
        return "text"
    return "original"


def web_entry(files):
    pages = [f for f in files if PurePosixPath(f["name"]).suffix.lower() in (".htm", ".html")]
    indexes = [f for f in pages if PurePosixPath(f["name"]).stem.lower() == "index"]
    if indexes:
        return min(indexes, key=lambda f: (f["name"].count("/"), f["name"]))
    return pages[0] if len(pages) == 1 else None


def terms(text, size):
    return {text[i:i+size] for i in range(len(text)-size+1) if not any(c.isspace() for c in text[i:i+size])}


def reindex(db, asset):
    a = lookup(db, "assets", asset)
    labels = [r[0] for r in db.execute("SELECT t.name FROM tags t JOIN labels l ON l.tag=t.id WHERE l.asset=?", (asset,))]
    file_names = [r[0] for r in db.execute("SELECT f.name FROM files f JOIN versions v ON v.id=f.version WHERE v.asset=? AND v.num=(SELECT MAX(num) FROM versions WHERE asset=?)",(asset,asset))]
    traits=[]
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='asset_traits'").fetchone():
        traits=db.execute("SELECT aliases,purpose,locale,role,availability FROM asset_traits WHERE asset_id=?",(asset,)).fetchone() or []
    sources=[]
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='imports'").fetchone():
        for row in db.execute("SELECT options FROM imports WHERE asset_id=? AND state='committed'",(asset,)):
            options=json.loads(row[0])
            sources.extend([str(options.get("source","")),str(options.get("range",""))])
    body = "\n".join(map(normalize, [a["name"],a["description"],*labels,*file_names,*traits,*sources]))
    db.execute("INSERT OR REPLACE INTO search_docs VALUES(?,?)",(asset,body))
    db.execute("DELETE FROM search_terms WHERE asset=?",(asset,))
    tokens = terms(body,1) | terms(body,2) | terms(body,3)
    db.executemany("INSERT INTO search_terms VALUES(?,?)",((term,asset) for term in tokens))


def legacy_asset(db, key, category):
    kind = {"模型":"model","图像":"image","动画":"video","文档":"text"}.get(category,"other")
    db.execute("INSERT OR IGNORE INTO media VALUES(?,NULL,?,1,NULL,?)",(key,kind,now()))
    reindex(db,key)


def legacy_version(db, asset, version, name, blob):
    db.execute("INSERT OR IGNORE INTO files VALUES(?,0,?,?,?,NULL)",(version,name,*blob))
    db.execute("UPDATE media SET rev=rev+1,modified=? WHERE asset=?",(now(),asset))
    # Browser uploads attach managed originals. Storage imports set their exact mode after commit.
    db.execute("UPDATE asset_traits SET availability='managed' WHERE asset_id=? AND availability IN ('source_only','referenced')",(asset,))
    reindex(db,asset)


def migrate(db):
    for a in db.execute("SELECT * FROM assets WHERE id NOT IN (SELECT asset FROM media)").fetchall():
        legacy_asset(db,a["id"],a["category"])
        for v in db.execute("SELECT * FROM versions WHERE asset=? ORDER BY num",(a["id"],)).fetchall():
            legacy_version(db,a["id"],v["id"],v["filename"],(v["digest"],v["size"]))
            db.execute("UPDATE media SET kind=?,modified=? WHERE asset=?",(kind_for(v["filename"]),v["created"],a["id"]))

    # Older uploads left the preceding source-only or referenced status on the asset.
    stale = db.execute("""
        WITH imported AS (
            SELECT asset_id, version_id, mode FROM imports WHERE state='committed'
        ), prior AS (
            SELECT DISTINCT asset_id, mode FROM imported WHERE mode IN ('source_only','referenced')
        )
        SELECT t.asset_id FROM prior
        JOIN asset_traits t ON t.asset_id=prior.asset_id AND t.availability=prior.mode
        LEFT JOIN imported current ON current.version_id=(
            SELECT id FROM versions WHERE asset=t.asset_id ORDER BY num DESC LIMIT 1
        )
        WHERE current.version_id IS NULL
    """).fetchall()
    for row in stale:
        db.execute("UPDATE asset_traits SET availability='managed' WHERE asset_id=?",(row["asset_id"],))
        reindex(db,row["asset_id"])


def empty_branches(db):
    """A group with live descendants is never empty, regardless of UI filters."""
    return [r[0] for r in db.execute("""
        WITH RECURSIVE occupied(id) AS (
          SELECT DISTINCT folder FROM media WHERE deleted IS NULL AND folder IS NOT NULL
          UNION SELECT f.parent FROM folders f JOIN occupied o ON o.id=f.id WHERE f.parent IS NOT NULL
        ) SELECT id FROM folders EXCEPT SELECT id FROM occupied
    """)]


def folder_id(db, value):
    if value:
        if not isinstance(value,str):
            raise Problem("请选择有效的资产组。")
        lookup(db,"folders",value)
    return value or None


def automatic_folder_color(order):
    """Use the folder's original slot even after another folder is removed."""
    palette = ("#1769d5", "#d54b30", "#7650cb", "#137e92", "#ba3772", "#a56806", "#4a56c7", "#9c4252")
    slot = order - 1
    if 0 <= slot < len(palette):
        return palette[slot]
    hue = (round(slot * 137.508) % 360) / 360
    return "#" + "".join(f"{round(v * 255):02x}" for v in colorsys.hls_to_rgb(hue, .48, .66))


def set_folder_color(db, key, color):
    if color is None:
        db.execute("DELETE FROM folder_colors WHERE folder=?",(key,))
        return None
    if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):
        raise Problem("资产组颜色须为六位十六进制色值。")
    color=color.lower()
    db.execute("INSERT INTO folder_colors(folder,color) VALUES(?,?) ON CONFLICT(folder) DO UPDATE SET color=excluded.color",(key,color))
    return color


def create_folder(db, data):
    parent = folder_id(db,data.get("parent"))
    name = field(data,"name",100,required=True)
    if name in (".","..") or any(c in name for c in "/\\"):
        raise Problem("组名称不能包含路径分隔符。")
    key = ident()
    try:
        db.execute("INSERT INTO folders VALUES(?,?,?)",(key,parent,name))
    except sqlite3.IntegrityError:
        raise Problem("这个父组中已有同名资产组。",409) from None
    return {"id":key,"name":name,"parent":parent,"color":set_folder_color(db,key,data.get("color"))}


def edit_folder(db,key,data):
    current=lookup(db,"folders",key)
    saved_color=db.execute("SELECT color FROM folder_colors WHERE folder=?",(key,)).fetchone()
    old_color=saved_color["color"] if saved_color else None
    previous=data.get("previous")
    if (not isinstance(previous,dict) or previous.get("name")!=current["name"]
            or "parent" not in previous or previous["parent"]!=current["parent"]
            or ("color" in data and ("color" not in previous or previous["color"]!=old_color))):
        raise Problem("资产组已更新，请重新读取。",409)
    parent=folder_id(db,data.get("parent",current["parent"]))
    name=field({"name":data.get("name",current["name"])},"name",100,required=True)
    if name in (".","..") or any(c in name for c in "/\\"):
        raise Problem("组名称不能包含路径分隔符。")
    if parent and db.execute("WITH RECURSIVE tree(id) AS (SELECT ? UNION SELECT f.id FROM folders f JOIN tree t ON f.parent=t.id) SELECT 1 FROM tree WHERE id=?",(key,parent)).fetchone():
        raise Problem("不能把资产组移动到自身或子组内。")
    try:
        db.execute("UPDATE folders SET name=?,parent=? WHERE id=?",(name,parent,key))
    except sqlite3.IntegrityError:
        raise Problem("这个父组中已有同名资产组。",409) from None
    color=set_folder_color(db,key,data["color"]) if "color" in data else old_color
    return {"id":key,"name":name,"parent":parent,"color":color}


def set_labels(db, asset, values):
    if not isinstance(values,list) or len(values)>32:
        raise Problem("每件素材可添加最多 32 个标签。")
    db.execute("DELETE FROM labels WHERE asset=?",(asset,))
    for value in values:
        name = field({"name":value},"name",60,required=True)
        key = normalize(name)
        db.execute("INSERT OR IGNORE INTO tags VALUES(?,?,?)",(ident(),name,key))
        db.execute("INSERT OR IGNORE INTO labels SELECT ?,id FROM tags WHERE normalized=?",(asset,key))


def require_live(db, asset, expected, trash=False):
    m = db.execute("SELECT * FROM media WHERE asset=?",(asset,)).fetchone()
    if not m:
        raise Problem("找不到这件素材。",404)
    if expected is None:
        raise Problem("请提供读取素材时返回的 rev。",428)
    if type(expected) is not int or expected != m["rev"]:
        raise Problem("这件素材已被更新，请重新打开后再操作。",409)
    if bool(m["deleted"]) != trash:
        raise Problem("素材的回收站状态已改变。",409)
    return m


def validate_kind(value):
    if not isinstance(value,str) or value not in MEDIA:
        raise Problem("请选择有效的素材类型。")
    return value


def change_meta(db, asset, data):
    a = lookup(db,"assets",asset)
    m = require_live(db,asset,data.get("rev"))
    kind = validate_kind(data.get("kind",m["kind"]))
    if (kind == "scene") != (m["kind"] == "scene"):
        raise Problem("三维场景类型由场景编辑器创建。")
    db.execute("UPDATE assets SET name=?,description=?,category=? WHERE id=?",
               (field(data|{"name":data.get("name",a["name"])},"name",140,required=True),
                field(data|{"description":data.get("description",a["description"])},"description",1500),LEGACY[kind],asset))
    db.execute("UPDATE media SET folder=?,kind=?,rev=rev+1,modified=? WHERE asset=?",
               (folder_id(db,data.get("folder",m["folder"])),kind,now(),asset))
    if "tags" in data:
        set_labels(db,asset,data["tags"])
    reindex(db,asset)


def move_assets(db, data):
    if "folder" not in data or (data["folder"] is not None and not isinstance(data["folder"],str)) or data["folder"] == "":
        raise Problem("请选择目标资产组，移出分组请传 null。")
    destination = folder_id(db,data["folder"])
    items = data.get("items")
    if not isinstance(items,list) or not 1 <= len(items) <= 100:
        raise Problem("一次可移动 1 至 100 件素材。")
    seen, changed = set(), []
    for item in items:
        if not isinstance(item,dict) or not isinstance(item.get("id"),str) or not item["id"]:
            raise Problem("每件素材需要有效的 id 和 rev。")
        key = item["id"]
        if key in seen:
            raise Problem("请勿重复提交同一件素材。")
        seen.add(key)
        media = require_live(db,key,item.get("rev"))
        if media["folder"] != destination:
            changed.append(key)
    stamp = now()
    db.executemany("UPDATE media SET folder=?, rev=rev+1, modified=? WHERE asset=?",
                   [(destination,stamp,key) for key in changed])
    return {"folder":destination,"moved":len(changed),"unchanged":len(items)-len(changed)}


def make_version(lib, db, asset, rows, note, preview=None):
    model_files = ()
    if db.execute("SELECT kind FROM media WHERE asset=?", (asset,)).fetchone()["kind"] == "scene":
        from .scenes import validate_scene
        model_files = validate_scene(lib, db, rows)
    # Each version owns a complete manifest. Its first file is the legacy primary file.
    if not rows:
        raise Problem("请选择至少一个版本文件。")
    first = rows[0]
    if preview is None:
        preview = next((r["digest"] for r in rows if r["name"].lower().endswith((".png",".jpg",".jpeg"))),None)
    vid = lib.add_version(db,asset,{"rights":"unknown","note":note},first["name"],(first["digest"],first["size"]),preview)
    db.execute("DELETE FROM files WHERE version=?",(vid,))
    db.executemany("INSERT INTO files VALUES(?,?,?,?,?,?)",((vid,i,r["name"],r["digest"],r["size"],r.get("source")) for i,r in enumerate(rows)))
    db.executemany("INSERT INTO scene_model_files VALUES(?,?,?)", ((vid,*ref) for ref in model_files))
    reindex(db,asset)
    return vid


def create(lib, db, data, rows):
    kind = data.get("kind")
    if not kind and len(rows) > 1 and web_entry(rows):
        kind = "component"
    kind = validate_kind(kind or (kind_for(rows[0]["name"]) if rows else "other"))
    if kind == "scene" and not rows:
        raise Problem("三维场景需要 scene.json。")
    key = lib.add_asset(db,{"name":data.get("name"),"description":data.get("description",""),"category":LEGACY[kind]})
    db.execute("UPDATE media SET folder=?,kind=? WHERE asset=?",(folder_id(db,data.get("folder")),kind,key))
    set_labels(db,key,data.get("tags",[]))
    if rows:
        make_version(lib,db,key,rows,field(data,"note",1500))
    else:
        reindex(db,key)
    return key


def file_list(db, version):
    return [dict(r) for r in db.execute("SELECT * FROM files WHERE version=? ORDER BY ordinal",(version,))]


def external_files(db, version):
    return [dict(r) for r in db.execute("""SELECT e.* FROM external_members e WHERE e.version_id=?
        ORDER BY COALESCE((SELECT f.idx FROM import_files f JOIN imports i ON i.id=f.job
                    WHERE i.version_id=e.version_id AND i.state='committed' AND f.name=e.part_key LIMIT 1),e.rowid)""",(version,))]


def restore_version(lib, db, asset, version, rev):
    require_live(db,asset,rev)
    v = lookup(db,"versions",version)
    if v["asset"]!=asset:
        raise Problem("版本与素材不匹配。",404)
    restored = make_version(lib,db,asset,file_list(db,version),f'从 V{v["num"]} 恢复',v["preview"])
    db.execute("""INSERT INTO external_members(version_id,part_key,root_id,path,bytes,sha256,role)
                  SELECT ?,part_key,root_id,path,bytes,sha256,role FROM external_members WHERE version_id=?""",
               (restored,version))
    origin = db.execute("SELECT * FROM imports WHERE version_id=? AND state='committed'",(version,)).fetchone()
    if origin:
        job = ident()
        db.execute("""INSERT INTO imports(id,actor,mode,state,options,write_root,source_root,asset_id,version_id,created)
                      SELECT ?,actor,mode,state,options,write_root,source_root,asset_id,?,? FROM imports WHERE id=?""",
                   (job,restored,now(),origin["id"]))
        db.execute("""INSERT INTO import_files SELECT ?,idx,name,size,digest,offset FROM import_files WHERE job=?""",
                   (job,origin["id"]))
    db.execute("UPDATE asset_traits SET availability=? WHERE asset_id=?",(origin["mode"] if origin else "managed",asset))
    reindex(db,asset)


BASE = """ FROM media m JOIN assets a ON a.id=m.asset LEFT JOIN versions v ON v.asset=a.id
 AND v.num=(SELECT MAX(num) FROM versions WHERE asset=a.id) """
COLS = """a.id,a.name,a.description,m.folder,m.kind,m.rev,m.deleted,m.modified,
 COALESCE(v.num,0) AS number,v.preview,v.filename,v.id AS version,v.created AS version_date"""


def add_tags(db, items):
    if items:
        lookup_items = {a["id"]:a for a in items}
        for a in items:
            a["tags"] = []
        marks = ",".join("?" for _ in items)
        for row in db.execute("SELECT l.asset,t.name FROM labels l JOIN tags t ON t.id=l.tag WHERE l.asset IN ("+marks+") ORDER BY t.normalized",tuple(lookup_items)):
            lookup_items[row["asset"]]["tags"].append(row["name"])
    return items


def detail(lib, db, key, local):
    row = db.execute("SELECT "+COLS+BASE+"WHERE a.id=?",(key,)).fetchone()
    if not row:
        raise Problem("找不到这件素材。",404)
    item = add_tags(db,[dict(row)])[0]
    item["versions"] = []
    for row in db.execute("SELECT id,num,note,created FROM versions WHERE asset=? ORDER BY num DESC",(key,)):
        v = dict(row)
        origin = db.execute("SELECT source_ref FROM imported_selection_assets WHERE version=? LIMIT 1",(v["id"],)).fetchone()
        if origin:
            v["transfer_origin"] = origin[0]
        manifest = file_list(db,v["id"])
        mode = db.execute("SELECT mode FROM imports WHERE version_id=? AND state='committed'",(v["id"],)).fetchone()
        if mode and mode[0] in ("referenced","source_only"):
            v["transfer_files"] = [dict(name=f["part_key"],digest=f["sha256"],size=f["bytes"],ordinal=i)
                                   for i,f in enumerate(external_files(db,v["id"]))]
        entry = web_entry(manifest) if item["kind"] in ("component", "site", "html") else None
        v["entry_ordinal"] = entry["ordinal"] if entry else None
        for f in manifest:
            f["preview_mode"] = preview_mode(f["name"], item["kind"])
            f["type"] = kind_for(f["name"])
            if local:
                f["path"] = str(lib.path(f["digest"]))
            else:
                f.pop("source",None)
        v["files"] = manifest
        item["versions"].append(v)
    return item


def listed_bytes(model_filter):
    # Use the registered original members for linked versions (their local file is a generated locator).
    return f"""CASE WHEN p.kind='scene' AND NOT EXISTS
        (SELECT 1 FROM scene_model_files r WHERE r.scene_version=p.version) THEN NULL
        ELSE (SELECT COALESCE(SUM(size),0) FROM (
            SELECT f.digest,f.size FROM files f WHERE f.version=p.version AND NOT EXISTS
                (SELECT 1 FROM external_members e WHERE e.version_id=p.version)
            UNION SELECT e.sha256,e.bytes FROM external_members e WHERE e.version_id=p.version
            UNION SELECT f.digest,f.size FROM scene_model_files r
                JOIN files f ON f.version=r.model_version AND f.ordinal=r.ordinal
                JOIN versions v ON v.id=r.model_version JOIN media model ON model.asset=v.asset
                WHERE r.scene_version=p.version {model_filter}
        )) END"""


def search(db, query, *, traits=False, project=None, branch_key=None, live_models_only=False):
    filters = ["m.deleted IS "+("NOT NULL" if query.get("trash")=="1" else "NULL")]
    scopes, scope_args = [], []
    model_filter = " AND model.deleted IS NULL" if live_models_only or branch_key else ""
    args = []
    if branch_key:
        from .access_keys import FOLDERS
        scopes.append("allowed_folders(id) AS ("+FOLDERS+")")
        scope_args.append(branch_key)
        filters.append("m.folder IN allowed_folders")
        model_filter += " AND model.folder IN allowed_folders"
    base=BASE
    if project:
        scopes.append("""project_versions(id) AS (SELECT DISTINCT sm.version_id FROM snapshot_members sm
            JOIN work_versions ws ON ws.id=sm.snapshot_id JOIN works w ON w.id=ws.work_id WHERE w.project_id=?)""")
        scope_args.append(project)
        base=""" FROM media m JOIN assets a ON a.id=m.asset JOIN versions v ON v.id=(
            SELECT vv.id FROM versions vv WHERE vv.id IN project_versions AND vv.asset=a.id ORDER BY vv.num DESC LIMIT 1) """
        model_filter += " AND r.model_version IN project_versions"
    if traits:
        if query.get("rights"):
            filters.append("""COALESCE((SELECT audience FROM rights_history WHERE version_id=v.id
                          ORDER BY seq DESC LIMIT 1),v.rights,'unknown')=?""")
            args.append(query.get("rights"))
        for name in ("purpose","locale","role","availability"):
            if query.get(name):
                filters.append(f"EXISTS(SELECT 1 FROM asset_traits t WHERE t.asset_id=a.id AND t.{name}=?)")
                args.append(query[name])
    folder = query.get("folder")
    include_children = query.get("include_children","1")
    if include_children not in ("0","1"):
        raise Problem("include_children 只接受 0 或 1。")
    if folder == "unassigned":
        filters.append("m.folder IS NULL")
    elif folder and include_children=="0":
        filters.append("m.folder=?")
        args.append(folder)
    elif folder:
        filters.append("m.folder IN (WITH RECURSIVE tree(id) AS (SELECT id FROM folders WHERE id=? UNION SELECT f.id FROM folders f JOIN tree t ON f.parent=t.id) SELECT id FROM tree)")
        args.append(folder)
    extension = (query.get("extension") or "").lower().removeprefix(".")
    if extension:
        if not re.fullmatch("[a-z0-9]{1,16}", extension):
            raise Problem("请输入文件扩展名，例如 psd。")
        suffix = "%." + extension
        filters.append("""(EXISTS(SELECT 1 FROM files f WHERE f.version=v.id AND lower(f.name) LIKE ?)
            OR EXISTS(SELECT 1 FROM external_members e WHERE e.version_id=v.id AND lower(e.part_key) LIKE ?))""")
        args.extend([suffix, suffix])
    if query.get("kind"):
        filters.append("m.kind=?")
        args.append(validate_kind(query["kind"]))
    for tag in dict.fromkeys(query.getlist("tag")):
        filters.append("EXISTS(SELECT 1 FROM labels l JOIN tags t ON t.id=l.tag WHERE l.asset=m.asset AND t.normalized=?)")
        args.append(normalize(tag))
    words = normalize(query.get("q","")).split()
    if sum(map(len,words))>160 or len(words)>12:
        raise Problem("搜索内容过长。")
    for word in words:
        indexed = sorted(terms(word,min(3,len(word))))
        filters.append("m.asset IN (SELECT asset FROM search_terms WHERE term=?)")
        args.append(indexed[0])
        filters.append("EXISTS(SELECT 1 FROM search_docs s WHERE s.asset=m.asset AND instr(s.body,?)>0)")
        args.append(word)
    sort = query.get("sort","new")
    usual_order = {"new":"m.modified DESC,a.rowid DESC","name":"a.name COLLATE NOCASE,a.id","old":"m.modified,a.rowid"}.get(sort)
    size_order = {"size-asc":"bytes ASC NULLS LAST,p.id","size-desc":"bytes DESC NULLS LAST,p.id"}.get(sort)
    if not usual_order and not size_order:
        raise Problem("排序方式无效。")
    try:
        limit = int(query.get("limit",48))
        offset = int(query.get("offset",0))
        if not 1<=limit<=100 or offset<0: raise ValueError()
    except ValueError:
        raise Problem("分页参数无效。") from None
    clause = base+" WHERE "+" AND ".join(filters)
    prefix = "WITH "+", ".join(scopes)+" " if scopes else ""
    bindings = (*scope_args,*args)
    total = db.execute(prefix+"SELECT COUNT(*)"+clause,bindings).fetchone()[0]
    candidates = "SELECT "+COLS+clause
    if usual_order:
        candidates += " ORDER BY "+usual_order+" LIMIT ? OFFSET ?"
    sql = prefix+"SELECT p.*, "+listed_bytes(model_filter)+" AS bytes FROM ("+candidates+") p"
    if size_order:
        sql += " ORDER BY "+size_order+" LIMIT ? OFFSET ?"
    rows = db.execute(sql,(*bindings,limit,offset))
    return {"items":add_tags(db,[dict(r) for r in rows]),"total":total,"limit":limit,"offset":offset}


def once(db, key, operation, data, rows, action):
    if not key:
        return action()
    if len(key)>180:
        raise Problem("Idempotency-Key 过长。")
    identity = [operation,data,[(r["name"],r["digest"],r.get("source")) for r in rows]]
    signature = hashlib.sha256(json.dumps(identity,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    old = db.execute("SELECT signature,result FROM catalog_requests WHERE key=?",(key,)).fetchone()
    if old:
        if signature!=old["signature"]:
            raise Problem("同一个请求键已用于其他内容。",409)
        return json.loads(old["result"])
    result = action()
    db.execute("INSERT INTO catalog_requests VALUES(?,?,?)",(key,signature,json.dumps(result)))
    return result
