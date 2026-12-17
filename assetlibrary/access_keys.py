"""Owner-issued, folder-scoped browser credentials."""
import hmac
import ipaddress
import secrets
import string
import time
from werkzeug.security import check_password_hash, generate_password_hash

from flask import g, jsonify, request

from .library import Problem, field, ident, lookup
from . import team

SCHEMA = """
CREATE TABLE IF NOT EXISTS access_issuer(id INTEGER PRIMARY KEY CHECK(id=1), seed BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS access_settings(id INTEGER PRIMARY KEY,require_key INTEGER NOT NULL);
INSERT OR IGNORE INTO access_settings VALUES(1,0);
CREATE TABLE IF NOT EXISTS access_keys(id TEXT PRIMARY KEY,digest TEXT UNIQUE NOT NULL,name TEXT NOT NULL,
 created INTEGER NOT NULL,expires INTEGER NOT NULL,can_upload INTEGER NOT NULL,all_folders INTEGER NOT NULL,
 revoked INTEGER NOT NULL DEFAULT 0,last_used INTEGER);
CREATE TABLE IF NOT EXISTS owner_credentials(id INTEGER PRIMARY KEY,username TEXT NOT NULL,password_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS owner_sessions(digest TEXT PRIMARY KEY,expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS access_flags(key_id TEXT PRIMARY KEY REFERENCES access_keys(id) ON DELETE CASCADE,
 can_download INTEGER NOT NULL,can_create INTEGER NOT NULL,can_group INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS access_branches(key_id TEXT NOT NULL REFERENCES access_keys(id) ON DELETE CASCADE,
 folder TEXT NOT NULL REFERENCES folders(id) ON DELETE CASCADE,PRIMARY KEY(key_id,folder));
CREATE TABLE IF NOT EXISTS access_sessions(digest TEXT PRIMARY KEY,key_id TEXT NOT NULL REFERENCES access_keys(id) ON DELETE CASCADE);
CREATE INDEX IF NOT EXISTS access_session_key ON access_sessions(key_id);
CREATE TABLE IF NOT EXISTS access_attempts(peer TEXT PRIMARY KEY,started INTEGER NOT NULL,failures INTEGER NOT NULL);
"""
COOKIE = "lancove_access"
FOLDERS = """WITH RECURSIVE branches(id) AS
 (SELECT folder FROM access_branches WHERE key_id=? UNION SELECT f.id FROM folders f JOIN branches b ON f.parent=b.id)
 SELECT id FROM branches"""
READ = {"info","catalog.info","catalog.listing","catalog.item","catalog.cover","catalog.download",
        "catalog.open_site","catalog.site_resource","catalog.scene_package"}
WRITE_FLAGS={"catalog.create":"can_create","catalog.version_add":"can_upload","catalog.folder_create":"can_group"}


def local_owner_request():
    return request.remote_addr=="127.0.0.1" and request.host.split(":")[0]=="127.0.0.1"


def remote_owner(db):
    token=request.cookies.get("lancove_owner","")
    return bool(token and len(token)<=100 and db.execute(
        "SELECT 1 FROM owner_sessions WHERE digest=? AND expires>?",(team.key_hash(token),int(time.time()))).fetchone())


def mandatory(db):
    return bool(db.execute("SELECT require_key FROM access_settings WHERE id=1").fetchone()[0])


def issued_code(seed, key_id):
    """Generate a reproducible eight-character credential for this library and id."""
    alphabet = string.ascii_uppercase + string.digits + "!@#$%*+-"
    counter = 0
    while True:
        block = hmac.digest(seed, f"lancove-key-v1/{key_id}/{counter}".encode(), "sha256")
        counter += 1
        # Rejection sampling gives every allowed character equal probability.
        chars = [alphabet[n % len(alphabet)] for n in block if n < 256 - 256 % len(alphabet)][:8]
        if (len(chars) == 8 and sum(not c.isalnum() for c in chars) == 1
                and any(c.isdigit() for c in chars) and any(c.isalpha() for c in chars)):
            return "".join(chars)


def auth(db, cookie):
    if not cookie or len(cookie)>100:
        return None
    row=db.execute("""SELECT k.*,f.can_download,f.can_create,f.can_group FROM access_keys k JOIN access_flags f ON f.key_id=k.id JOIN access_sessions s ON s.key_id=k.id
                     WHERE s.digest=? AND k.revoked=0 AND k.expires>?""",(team.key_hash(cookie),int(time.time()))).fetchone()
    if row and (row["last_used"] or 0)<int(time.time())-60:
        db.execute("UPDATE access_keys SET last_used=? WHERE id=?",(int(time.time()),row["id"]))
    return row


def allowed_folder(db, key, folder):
    if not key["all_folders"] and not db.execute("SELECT 1 FROM ("+FOLDERS+") WHERE id=?",(key["id"],folder)).fetchone():
        raise Problem("此目录不在密钥的授权范围内。",403)


def allowed_asset(db,key,asset):
    row=db.execute("SELECT folder FROM media WHERE asset=? AND deleted IS NULL",(asset,)).fetchone()
    if not row:
        raise Problem("素材不存在。",404)
    allowed_folder(db,key,row["folder"])


def authorize(db,key):
    endpoint=request.endpoint
    if request.method in ("GET","HEAD") and endpoint in READ and request.args.get("trash")!="1":
        if endpoint in ("catalog.download","catalog.open_site","catalog.site_resource","catalog.scene_package") and not key["can_download"]:
            raise Problem("此密钥仅可查看封面与素材信息。",403)
        args=request.view_args or {}
        if args.get("version"):
            allowed_asset(db,key,lookup(db,"versions",args["version"])["asset"])
        elif args.get("key"):
            allowed_asset(db,key,args["key"])
        return
    if request.method=="POST" and endpoint in WRITE_FLAGS and key[WRITE_FLAGS[endpoint]]:
        return
    raise Problem("此访问密钥没有该权限。",403)


def original_cover(db,digest):
    return digest and db.execute("SELECT 1 FROM files WHERE digest=? LIMIT 1",(digest,)).fetchone() is not None


def scoped_info(db,key):
    scope="1" if key["all_folders"] else "m.folder IN ("+FOLDERS+")"
    args=() if key["all_folders"] else (key["id"],)
    clause=" FROM media m WHERE m.deleted IS NULL AND "+scope
    counts=dict(db.execute("SELECT m.kind,count(*)"+clause+" GROUP BY m.kind",args))
    unassigned=db.execute("SELECT count(*)"+clause+" AND m.folder IS NULL",args).fetchone()[0]
    tags=[dict(r) for r in db.execute("SELECT t.id,t.name,count(*) AS count FROM labels l JOIN tags t ON t.id=l.tag "
         "JOIN media m ON m.asset=l.asset WHERE m.deleted IS NULL AND "+scope+" GROUP BY t.id ORDER BY t.normalized",args)]
    return counts,unassigned,tags


def register(app,lib,shared,host="127.0.0.1"):
    try:
        lan_bound = shared and not ipaddress.ip_address(host).is_loopback
    except ValueError:
        lan_bound = False
    def directory_host():
        if shared and local_owner_request() and request.environ.get("SERVER_PORT")==app.config.get("OWNER_PORT"):
            return app.config.get("DESKTOP_CATALOGS")

    def payload():
        data=request.get_json()
        if not isinstance(data,dict):
            raise Problem("需要设置内容。")
        return data

    @app.post("/api/access/login")
    def access_login():
        if not shared:
            raise Problem("请使用共享存储库的地址。",409)
        code=payload().get("code")
        now=int(time.time())
        peer=request.remote_addr or "unknown"
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM access_attempts WHERE started<=?",(now-300,))
            rate=db.execute("SELECT failures FROM access_attempts WHERE peer=?",(peer,)).fetchone()
            if rate and rate[0]>=10:
                raise Problem("尝试过于频繁，请在五分钟后重试。",429)
            row=None
            if isinstance(code,str) and code.isascii() and len(code.strip())==8:
                row=db.execute("SELECT id,expires FROM access_keys WHERE digest=? AND expires>? AND revoked=0",
                               (team.key_hash(code.strip().upper()),now)).fetchone()
            if not row:
                db.execute("INSERT INTO access_attempts VALUES(?,?,1) ON CONFLICT(peer) DO UPDATE SET failures=failures+1",(peer,now))
            else:
                session=secrets.token_urlsafe(32)
                db.execute("DELETE FROM access_sessions WHERE digest=?",(team.key_hash(request.cookies.get(COOKIE,"")),))
                db.execute("INSERT INTO access_sessions VALUES(?,?)",(team.key_hash(session),row["id"]))
                db.execute("UPDATE access_keys SET last_used=? WHERE id=?",(now,row["id"]))
        if not row:
            raise Problem("密钥无效、已过期或已停用。",403)
        res=jsonify(ok=True)
        res.delete_cookie("asset_team_session")
        res.delete_cookie("lancove_owner")
        res.set_cookie(COOKIE,session,max_age=row["expires"]-now,httponly=True,secure=request.is_secure,samesite="Strict")
        return res

    @app.route("/api/access/keys",methods=["GET","POST"])
    def keys():
        team.allowed(g.actor)
        if request.method=="GET":
            with lib.connect() as db:
                items=[dict(r) for r in db.execute("SELECT id,name,created,expires,can_upload,all_folders,revoked,last_used FROM access_keys ORDER BY created DESC,rowid DESC")]
                seed = db.execute("SELECT seed FROM access_issuer WHERE id=1").fetchone()
                for item in items:
                    # Earlier releases kept a digest only.
                    item["recoverable"] = bool(seed and item["id"].startswith("k1_"))
                    flags=db.execute("SELECT can_download,can_create,can_group FROM access_flags WHERE key_id=?",(item["id"],)).fetchone()
                    item.update(dict(flags) if flags else {"can_download":0,"can_create":0,"can_group":0})
                    item["folders"]=[r[0] for r in db.execute("SELECT folder FROM access_branches WHERE key_id=?",(item["id"],))]
                from .local_catalogs import sharing_scope
                instance = db.execute("SELECT instance_id FROM library_identity").fetchone()[0]
                desktop = app.config.get("DESKTOP_CATALOGS")
                return {"items":items,"required":mandatory(db),"shared":shared,"lan_bound":lan_bound,
                        "lan_browse":app.config["LAN_BROWSE"], "can_share_directories":directory_host() is not None,
                        "share_directories":sharing_scope(desktop, instance) is not None}
        data=payload()
        name=field(data,"name",80,required=True)
        units={"hour":3600,"day":86400,"month":30*86400,"year":365*86400}
        unit=data.get("unit")
        n=data.get("duration")
        if not isinstance(unit,str) or unit not in units or type(n) is not int or not 1<=n*units[unit]<=365*86400:
            raise Problem("有效期必填，范围为 1 小时至 1 年。")
        all_folders=data.get("all_folders")
        upload=data.get("can_upload")
        flags=[data.get(n) for n in ("can_download","can_create","can_group")]
        if any(type(v) is not bool for v in flags):
            raise Problem("请选择密钥权限。")
        folders=data.get("folders",[])
        if type(all_folders) is not bool or type(upload) is not bool or not isinstance(folders,list) or not all(isinstance(f,str) for f in folders):
            raise Problem("请选择目录和上传权限。")
        if not all_folders and not folders:
            raise Problem("至少选择一个授权目录。")
        now=int(time.time())
        key="k1_"+ident()
        with lib.connect(write=True) as db:
            db.execute("INSERT OR IGNORE INTO access_issuer VALUES(1,?)",(secrets.token_bytes(32),))
            seed=db.execute("SELECT seed FROM access_issuer WHERE id=1").fetchone()[0]
            code=issued_code(seed,key)
            while db.execute("SELECT 1 FROM access_keys WHERE digest=?",(team.key_hash(code),)).fetchone():
                key="k1_"+ident()
                code=issued_code(seed,key)
            db.execute("INSERT INTO access_keys(id,digest,name,created,expires,can_upload,all_folders) VALUES(?,?,?,?,?,?,?)",
                       (key,team.key_hash(code),name,now,now+n*units[unit],upload,all_folders))
            db.execute("INSERT INTO access_flags VALUES(?,?,?,?)",(key,*flags))
            for folder in set(folders) if not all_folders else ():
                lookup(db,"folders",folder)
                db.execute("INSERT INTO access_branches VALUES(?,?)",(key,folder))
        return {"id":key,"code":code,"expires":now+n*units[unit]},201

    @app.post("/api/access/keys/<key>/reveal")
    def reveal_access(key):
        team.allowed(g.actor)
        with lib.connect() as db:
            row = lookup(db,"access_keys",key)
            if row["revoked"] or row["expires"] <= time.time():
                raise Problem("密钥已失效。",409)
            seed = db.execute("SELECT seed FROM access_issuer WHERE id=1").fetchone()
            if not seed or not key.startswith("k1_"):
                raise Problem("旧版密钥只保存了摘要，无法找回原文。需要再次分发时请新建密钥。",409)
            code = issued_code(seed[0],key)
            if not hmac.compare_digest(team.key_hash(code),row["digest"]):
                raise Problem("无法读取这把密钥。",409)
        return {"code":code}

    @app.patch("/api/access/keys/<key>")
    def edit_access(key):
        team.allowed(g.actor)
        data=payload()
        with lib.connect(write=True) as db:
            lookup(db,"access_keys",key)
            if set(data)=={"name"}:
                db.execute("UPDATE access_keys SET name=? WHERE id=?",(field(data,"name",80,required=True),key))
            elif data=={"revoke":True}:
                db.execute("UPDATE access_keys SET revoked=1 WHERE id=?",(key,))
                db.execute("DELETE FROM access_sessions WHERE key_id=?",(key,))
            else:
                raise Problem("请选择改名或停用。")
        return {"ok":True}

    @app.post("/api/access/policy")
    def access_policy():
        team.allowed(g.actor)
        data=payload()
        required=data.get("required")
        if type(required) is not bool:
            raise Problem("请选择访问方式。")
        with lib.connect(write=True) as db:
            if "share_directories" in data:
                from .known_libraries import share_directories
                desktop = directory_host()
                if desktop is None or type(data["share_directories"]) is not bool:
                    raise Problem("请在服务电脑上设置共享目录。", 403)
                instance = db.execute("SELECT instance_id FROM library_identity").fetchone()[0]
                share_directories(desktop.preferences.parent, instance, data["share_directories"])
            db.execute("UPDATE access_settings SET require_key=? WHERE id=1",(required,))
        return {"required":required}


    @app.route("/api/access/owner",methods=["GET","POST"])
    def owner_settings():
        team.allowed(g.actor)
        if not local_owner_request():
            raise Problem("请在服务器本机通过 127.0.0.1 配置主账号。",403)
        if request.method=="GET":
            with lib.connect() as db:
                row=db.execute("SELECT username FROM owner_credentials WHERE id=1").fetchone()
                sessions=db.execute("SELECT count(*) FROM owner_sessions WHERE expires>?",(int(time.time()),)).fetchone()[0]
            return {"username":row[0] if row else "", "sessions":sessions}
        data=payload()
        if data=={"sign_out_all":True}:
            with lib.connect(write=True) as db:
                db.execute("DELETE FROM owner_sessions")
            return {"ok":True}
        disabled=data.get("disable") is True
        if not disabled:
            username=field(data,"username",80,required=True)
            password=data.get("password")
            if not isinstance(password,str) or not 8<=len(password)<=256:
                raise Problem("主账号密码请输入 8 至 256 个字符。")
            hashed=generate_password_hash(password)
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM owner_sessions")
            db.execute("DELETE FROM owner_credentials")
            if not disabled:
                db.execute("INSERT INTO owner_credentials VALUES(1,?,?)",(username,hashed))
        return {"ok":True}

    @app.post("/api/access/owner-login")
    def owner_login():
        if not shared:
            raise Problem("请在本机管理入口打开存储库。",409)
        data=payload()
        password=data.get("password")
        peer="owner:"+str(request.remote_addr)
        now=int(time.time())
        with lib.connect(write=True) as db:
            db.execute("DELETE FROM access_attempts WHERE started<=?",(now-300,))
            tries=db.execute("SELECT failures FROM access_attempts WHERE peer=?",(peer,)).fetchone()
            if tries and tries[0]>=10:
                raise Problem("尝试过于频繁，请在五分钟后重试。",429)
            row=db.execute("SELECT * FROM owner_credentials WHERE id=1").fetchone()
            valid=(row and row["username"]==data.get("username") and isinstance(password,str)
                   and len(password)<=256 and check_password_hash(row["password_hash"],password))
            if valid:
                token=secrets.token_urlsafe(32)
                db.execute("DELETE FROM owner_sessions WHERE expires<=?",(now,))
                db.execute("INSERT INTO owner_sessions VALUES(?,?)",(team.key_hash(token),now+86400))
                db.execute("DELETE FROM access_attempts WHERE peer=?",(peer,))
            else:
                db.execute("INSERT INTO access_attempts VALUES(?,?,1) ON CONFLICT(peer) DO UPDATE SET failures=failures+1",(peer,now))
        if not valid:
            raise Problem("主账号未开启远程登录，或账号密码不正确。",403)
        res=jsonify(ok=True)
        res.delete_cookie(COOKIE)
        res.set_cookie("lancove_owner",token,max_age=86400,httponly=True,secure=request.is_secure,samesite="Strict")
        return res

    @app.post("/api/access/logout")
    def access_logout():
        with lib.connect(write=True) as db:
            for table,cookie in (("access_sessions",COOKIE),("owner_sessions","lancove_owner"),("sessions","asset_team_session")):
                column="token" if table=="sessions" else "digest"
                db.execute(f"DELETE FROM {table} WHERE {column}=?",(team.key_hash(request.cookies.get(cookie,"")),))
        res=jsonify(ok=True)
        for cookie in (COOKIE,"lancove_owner","asset_team_session"):
            res.delete_cookie(cookie)
        return res
