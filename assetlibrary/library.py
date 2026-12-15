"""SQLite catalogue and immutable file storage."""
import hashlib
import os
import re
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = 3
CATEGORIES = ("模型", "材质", "图像", "动画", "文档", "其他")
RIGHTS = ("internal", "public", "unknown")
KINDS = ("镜头", "网页", "其他")
CHUNK = 1024 * 1024
SCHEMA = """
CREATE TABLE IF NOT EXISTS assets(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, owner TEXT NOT NULL,
 description TEXT NOT NULL, created TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS versions(
 id TEXT PRIMARY KEY, asset TEXT NOT NULL REFERENCES assets(id), num INTEGER NOT NULL,
 filename TEXT NOT NULL, digest TEXT NOT NULL, size INTEGER NOT NULL,
 preview TEXT, rights TEXT NOT NULL, note TEXT NOT NULL, created TEXT NOT NULL,
 status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','returned')),
 reviewer TEXT NOT NULL DEFAULT '', review_note TEXT NOT NULL DEFAULT '', reviewed TEXT,
 UNIQUE(asset,num));
CREATE TABLE IF NOT EXISTS uses(
 id TEXT PRIMARY KEY, asset TEXT NOT NULL REFERENCES assets(id),
 version TEXT NOT NULL REFERENCES versions(id), project TEXT NOT NULL, place TEXT NOT NULL,
 kind TEXT NOT NULL, scope TEXT NOT NULL, generation INTEGER NOT NULL DEFAULT 1, changed TEXT NOT NULL,
 UNIQUE(asset,project,place,kind));
CREATE TABLE IF NOT EXISTS events(
 seq INTEGER PRIMARY KEY, use_id TEXT NOT NULL REFERENCES uses(id),
 version TEXT NOT NULL REFERENCES versions(id), generation INTEGER NOT NULL,
 action TEXT NOT NULL, detail TEXT NOT NULL, digest TEXT NOT NULL, created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS use_assets ON uses(asset);
CREATE INDEX IF NOT EXISTS use_events ON events(use_id,generation,seq);
"""


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def field(values, name, limit, *, required=False):
    value = values.get(name, "")
    if not isinstance(value, str):
        raise Problem("输入的字段格式有误。")
    value = value.strip()
    if required and not value:
        raise Problem("请填写必填项。")
    if len(value) > limit or "\x00" in value:
        raise Problem(f"这个字段最多可用 {limit} 个字符。")
    return value


def choice(values, name, options):
    value = values.get(name)
    if value not in options:
        raise Problem("选项无效，请刷新后重新选择。")
    return value


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ident():
    return uuid.uuid4().hex


def digest_stream(stream, output=None):
    h = hashlib.sha256()
    size = 0
    while data := stream.read(CHUNK):
        h.update(data)
        size += len(data)
        if output is not None:
            output.write(data)
    return h.hexdigest(), size


def lookup(db, table, key):
    # Only internal callers supply a table name.
    row = db.execute(f"SELECT * FROM {table} WHERE id=?", (key,)).fetchone()
    if row is None:
        raise Problem("这条记录不存在。", 404)
    return dict(row)


def managed_object_path(db, standard, digest):
    from .storage import mounted
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='storage_roots'").fetchone():
        for row in db.execute("SELECT * FROM storage_roots WHERE purpose='managed'"):
            try:
                path = mounted(row) / "objects" / digest[:2] / digest
            except Problem:
                continue
            if path.is_file():
                return path
    return standard


class Library:
    def __init__(self, root, *, restoring=False):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.blobs = self.root / "objects"
        self.blobs.mkdir(exist_ok=True)
        self.database = self.root / "library.sqlite3"
        with self.connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2, SCHEMA_VERSION):
                raise Problem("资料库版本较新，请使用与它匹配的软件。")
            if version in (1,2) and not restoring:
                from .backup import backup_file
                backup_file(self,self.root.parent/"AssetTeam-Rollback"/
                            f"{self.root.name}-schema{version}-{ident()}.zip")
            self.initialize_index(db, version)
            if not restoring:
                from .scenes import backfill_model_files
                backfill_model_files(self, db)
            db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")

    def initialize_index(self, db, version):
        from .team import TEAM_TABLES
        from .catalog import CATALOG_SCHEMA, migrate
        from . import production, snapshots, storage, maintenance, handoff, access_keys
        # executescript implicitly commits an existing transaction.
        schemas=(SCHEMA,TEAM_TABLES,CATALOG_SCHEMA,production.SCHEMA,snapshots.SCHEMA,storage.SCHEMA,maintenance.SCHEMA,handoff.SCHEMA,access_keys.SCHEMA)
        for statement in "".join(schemas).split(";"):
            if statement.strip():
                db.execute(statement)
        migrate(db)
        production.initialize(db,version,self.root.name)

    @contextmanager
    def connect(self, write=False, maintenance=False):
        db = sqlite3.connect(self.database, timeout=12, isolation_level=None, uri=getattr(self, "use_uri", False))
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA trusted_schema=OFF")
            if write:
                db.execute("BEGIN IMMEDIATE")
                if not maintenance and db.execute("SELECT 1 FROM sqlite_master WHERE name='write_barrier'").fetchone():
                    barrier=db.execute("SELECT target FROM write_barrier").fetchone()
                    if barrier:
                        raise Problem("资料库已停写。请查看迁移作业或切换到验证后的新库。",409)
            yield db
            if db.in_transaction:
                if write and db.total_changes:
                    db.execute("UPDATE workspace_state SET tick=tick+1 WHERE id=1")
                db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def path(self, digest):
        if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise Problem("文件摘要无效。")
        standard=self.blobs / digest[:2] / digest
        if standard.is_file():
            return standard
        with self.connect() as db:
            return managed_object_path(db, standard, digest)

    def store(self, stream):
        fd, temp = tempfile.mkstemp(dir=self.blobs, prefix=".incoming-")
        try:
            with os.fdopen(fd, "wb") as out:
                digest, size = digest_stream(stream, out)
                if not size:
                    raise Problem("文件是空的，请重新选择。")
                out.flush()
                os.fsync(out.fileno())
            self.publish_file(temp,digest,size)
            return digest, size
        finally:
            Path(temp).unlink(missing_ok=True)

    def publish_file(self, temp, digest, size):
        dest = self.path(digest)
        if not dest.exists():
            from .storage import selected, write_folder
            with self.connect() as db:
                root=selected(db,"managed")
                if root:
                    dest=write_folder(self,db,root["id"])/digest[:2]/digest
        dest.parent.mkdir(exist_ok=True)
        # Concurrent writers to the same address have identical bytes.
        if dest.exists():
            with dest.open("rb") as saved:
                if digest_stream(saved)!=(digest,size):
                    raise Problem("库内已有文件校验失败，请从备份恢复。",409)
        else:
            if os.stat(temp).st_dev==dest.parent.stat().st_dev:
                os.replace(temp,dest)
            else:
                with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as staged:
                    copied=Path(staged.name)
                try:
                    with open(temp,"rb") as src,copied.open("wb") as out:
                        if digest_stream(src,out)!=(digest,size):
                            raise Problem("跨盘复制的摘要不符。",409)
                        out.flush();os.fsync(out.fileno())
                    os.replace(copied,dest)
                finally:
                    copied.unlink(missing_ok=True)

    def add_asset(self, db, values):
        key = ident()
        db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?)", (
            key, field(values,"name",140,required=True), choice(values,"category",CATEGORIES),
            field(values,"owner",100), field(values,"description",1500), now()))
        from .catalog import legacy_asset
        legacy_asset(db,key,values["category"])
        return key

    def add_version(self, db, asset, values, filename, blob, preview):
        lookup(db,"assets",asset)
        filename = filename.replace("\\","/").split("/")[-1].strip()
        if not filename or len(filename)>220 or any(ord(c)<32 for c in filename):
            raise Problem("请使用有效的文件名。")
        number = db.execute("SELECT COALESCE(MAX(num),0)+1 FROM versions WHERE asset=?", (asset,)).fetchone()[0]
        key = ident()
        db.execute("""INSERT INTO versions(id,asset,num,filename,digest,size,preview,rights,note,created)
                  VALUES(?,?,?,?,?,?,?,?,?,?)""", (key,asset,number,filename,blob[0],blob[1],
                  preview,choice(values,"rights",RIGHTS),field(values,"note",1500),now()))
        from .catalog import legacy_version
        legacy_version(db,asset,key,filename,blob)
        return key

    def review(self, db, key, values):
        row = lookup(db,"versions",key)
        if row["status"] != "pending":
            raise Problem("这个版本已审定。刷新后查看最新结果。",409)
        status = choice(values,"status",("approved","returned"))
        note = field(values,"review_note",1500,required=status=="returned")
        db.execute("UPDATE versions SET status=?,reviewer=?,review_note=?,reviewed=? WHERE id=?",
                   (status,field(values,"reviewer",100),note,now(),key))

    def events(self, db, use):
        lookup(db,"uses",use)
        return [dict(r) for r in db.execute("""SELECT e.*,v.num FROM events e
            JOIN versions v ON v.id=e.version WHERE e.use_id=? ORDER BY seq DESC""",(use,))]

    def note_event(self, db, use, version, generation, action, detail="", digest=""):
        db.execute("INSERT INTO events(use_id,version,generation,action,detail,digest,created) VALUES(?,?,?,?,?,?,?)",
                   (use,version,generation,action,detail,digest,now()))

    def eligible(self, db, version, scope):
        row = lookup(db,"versions",version)
        if row["status"]!="approved":
            raise Problem("选用前请先审定这个版本。",409)
        if scope=="public" and row["rights"]!="public":
            raise Problem("该版本未登记公开使用许可。请选有相应许可的版本。",409)
        return row

    def add_use(self, db, values):
        scope = choice(values,"scope",("internal","public"))
        version = self.eligible(db,values.get("version"),scope)
        if values.get("asset") != version["asset"]:
            raise Problem("所选版本与资产不符。")
        key = ident()
        try:
            db.execute("""INSERT INTO uses(id,asset,version,project,place,kind,scope,changed)
                VALUES(?,?,?,?,?,?,?,?)""",(key,version["asset"],version["id"],field(values,"project",180,required=True),
                field(values,"place",180,required=True),choice(values,"kind",KINDS),scope,now()))
        except sqlite3.IntegrityError:
            raise Problem("该位置已经登记。请在使用位置里切换版本。",409) from None
        self.note_event(db,key,version["id"],1,"pin")
        return key

    def current(self, db, key, generation):
        use = lookup(db,"uses",key)
        if generation != use["generation"]:
            raise Problem("其他操作已更改选用版本。刷新后重试。",409)
        return use

    def repin(self, db, key, values):
        use = self.current(db,key,values.get("generation"))
        to = self.eligible(db,values.get("version"),use["scope"])
        if to["asset"]!=use["asset"] or to["id"]==use["version"]:
            raise Problem("请选择同一资产的另一个已审定版本。")
        generation = use["generation"]+1
        db.execute("UPDATE uses SET version=?,generation=?,changed=? WHERE id=?",(to["id"],generation,now(),key))
        self.note_event(db,key,to["id"],generation,"pin")

    def verify_use(self, db, key, generation, observed, filename):
        use = self.current(db,key,generation)
        pinned = lookup(db,"versions",use["version"])
        match = pinned["digest"]==observed
        self.note_event(db,key,pinned["id"],generation,"match" if match else "mismatch",filename[:220],observed)
        return match

    def list_uses(self, db, asset=None):
        sql = """SELECT u.*,a.name AS asset_name,v.num,v.digest,
              (SELECT action FROM events e WHERE e.use_id=u.id AND e.generation=u.generation
               ORDER BY e.seq DESC LIMIT 1) AS verification
              FROM uses u JOIN assets a ON a.id=u.asset JOIN versions v ON v.id=u.version"""
        params = ()
        if asset:
            sql+=" WHERE u.asset=?"
            params=(asset,)
        return [dict(r) for r in db.execute(sql+" ORDER BY u.changed DESC,u.project,u.place",params)]

    def assets(self, db):
        return [dict(r) for r in db.execute("""SELECT a.*,v.num,v.status,v.preview,v.filename,
               (SELECT COUNT(*) FROM uses u WHERE u.asset=a.id) AS use_count,
               (SELECT MAX(num) FROM versions p WHERE p.asset=a.id AND p.status='approved') AS approved_num
               FROM assets a JOIN versions v ON v.asset=a.id
               WHERE v.num=(SELECT MAX(num) FROM versions s WHERE s.asset=a.id)
               ORDER BY a.name COLLATE NOCASE,a.id""")]

    def detail(self, db, key):
        asset = lookup(db,"assets",key)
        asset["versions"] = [dict(r) for r in db.execute("SELECT * FROM versions WHERE asset=? ORDER BY num DESC",(key,))]
        asset["uses"] = self.list_uses(db,key)
        return asset
