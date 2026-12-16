"""Read the desktop owner's saved catalogs without opening or migrating them."""
import hashlib
import os
import re
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from . import access_keys, catalog, known_libraries
from .library import Library, Problem, managed_object_path


def catalog_key(root):
    return hashlib.sha256(os.fsencode(os.path.normcase(root))).hexdigest()


def registered_directory(home, key):
    """Thumbnail requests can consult the committed registry without running migrations."""
    path = Path(home) / "library-history.sqlite3"
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute("""SELECT l.root,l.name,l.library_id,l.instance_id FROM libraries l
                                 LEFT JOIN directory_changes c USING(key)
                                 WHERE l.root!='' AND coalesce(c.removed,0)=0""")
            return next((dict(row) for row in rows if catalog_key(row["root"]) == key), None)
    except sqlite3.DatabaseError:
        return next((s for s in known_libraries.entries(home) if s["root"] and catalog_key(s["root"]) == key), None)


@contextmanager
def saved_index(saved):
    with closing(sqlite3.connect((Path(saved["root"]) / "library.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        identity = db.execute("SELECT library_id,instance_id FROM library_identity").fetchone()
        if not identity or any(saved[k] and saved[k] != identity[k] for k in known_libraries.ID):
            raise Problem("目录已更换。", 409)
        yield db


def versions(saved, asset):
    with saved_index(saved) as db:
        row = db.execute("SELECT a.name FROM assets a JOIN media m ON m.asset=a.id WHERE a.id=? AND m.deleted IS NULL",
                         (asset,)).fetchone()
        if not row:
            raise Problem("此目录中找不到该资产。", 404)
        history = [dict(v, files=catalog.file_list(db, v["id"])) for v in db.execute(
            "SELECT id,num,note FROM versions WHERE asset=? ORDER BY num DESC", (asset,))]
        return {"id": asset, "name": row["name"], "versions": history}


def cover_path(saved, version):
    root = Path(saved["root"])
    try:
        with saved_index(saved) as db:
            row = db.execute("""SELECT v.preview,v.digest,m.kind FROM versions v JOIN media m ON m.asset=v.asset
                                WHERE v.id=? AND m.deleted IS NULL""", (version,)).fetchone()
            digest = row and (row["preview"] or (row["digest"] if row["kind"] == "image" else None))
            if isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest):
                standard = root / "objects" / digest[:2] / digest
                path = standard if standard.is_file() else managed_object_path(db, standard, digest)
                if path.is_file():
                    return path
    except (sqlite3.Error, OSError):
        pass
    raise Problem("此版本的封面不可用。", 404)


def describe(saved, *, items=None, guest=False):
    """Missing counts mean this catalog could not be verified, not an empty catalog."""
    if not saved["root"]:
        return {}
    try:
        database = Path(saved["root"]) / "library.sqlite3"
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=0.1)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA trusted_schema=OFF")
            db.execute("BEGIN")
            has_identity = db.execute("SELECT 1 FROM sqlite_schema WHERE name='library_identity'").fetchone()
            if guest and has_identity and (not saved["instance_id"] or access_keys.mandatory(db)):
                return {}
            if not has_identity:
                if saved["library_id"] or saved["instance_id"]:
                    return {}
                asset_fields = {r[1] for r in db.execute("PRAGMA table_info(assets)")}
                version_fields = {r[1] for r in db.execute("PRAGMA table_info(versions)")}
                if not {"id", "name"} <= asset_fields or not {"id", "asset", "filename", "digest", "size"} <= version_fields:
                    return {}
                if guest:
                    if not is_legacy(db):
                        return {}
                    result = {"asset_count": db.execute("SELECT count(*) FROM assets").fetchone()[0], "scene_count": 0}
                    if items:
                        result["items"] = []
                        if items == "assets":
                            preview = "v.preview" if "preview" in version_fields else "NULL"
                            modified = "v.created" if "created" in version_fields else "NULL"
                            for row in db.execute(f"""SELECT a.id,a.name,v.id AS version,v.num AS number,v.filename,
                                                    {preview} AS preview,v.size AS bytes,{modified} AS modified FROM assets a
                                                    LEFT JOIN versions v ON v.asset=a.id AND v.num=(
                                                        SELECT MAX(num) FROM versions WHERE asset=a.id)"""):
                                result["items"].append(dict(row, kind=catalog.kind_for(row["filename"] or "")))
                    return result
                result = {"asset_count": db.execute("SELECT count(*) FROM assets").fetchone()[0], "scene_count": 0}
                if items:
                    result["items"] = [{"id": key, "name": name} for key, name in db.execute(
                        "SELECT id,name FROM assets ORDER BY name COLLATE NOCASE,id")] if items == "assets" else []
                return result
            library_id, instance_id = db.execute("SELECT library_id,instance_id FROM library_identity").fetchone() or ("","")
            if not instance_id or ((saved["library_id"] and library_id != saved["library_id"])
                                   or (saved["instance_id"] and instance_id != saved["instance_id"])):
                return {}
            total, count = db.execute("""SELECT count(*), count(CASE WHEN kind='scene' THEN 1 END)
                                         FROM media WHERE deleted IS NULL""").fetchone()
            result = {"asset_count": total, "scene_count": count}
            if not guest:
                result["trash"] = db.execute("SELECT count(*) FROM media WHERE deleted IS NOT NULL").fetchone()[0]
            if items:
                result["empty_folders"] = catalog.empty_branches(db)
                has_colors = db.execute("SELECT 1 FROM sqlite_schema WHERE name='folder_colors'").fetchone()
                color = "c.color" if has_colors else "NULL AS color"
                join = " LEFT JOIN folder_colors c ON c.folder=f.id" if has_colors else ""
                result["folders"] = [dict(row, automatic_color=catalog.automatic_folder_color(row["color_order"]))
                                     for row in db.execute("SELECT f.id,f.name,f.parent,f.rowid AS color_order," + color
                                                           + " FROM folders f" + join + " ORDER BY f.name COLLATE NOCASE")]
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
                sizes = catalog.listed_bytes("") if {"files", "external_members", "scene_model_files"} <= tables else "p.file_size"
                result["items"] = [dict(row) for row in db.execute("SELECT p.*, " + sizes + " AS bytes FROM ( " + """
                    SELECT a.id,a.name,f.name AS folder,m.folder AS folder_id,m.kind,
                           v.filename,v.id AS version,v.num AS number,v.preview,m.modified,m.rev,v.size AS file_size
                    """ + catalog.BASE + """ LEFT JOIN folders f ON f.id=m.folder
                    WHERE m.deleted IS NULL AND (?='assets' OR m.kind='scene')
                    ) p ORDER BY p.name COLLATE NOCASE,p.id""", (items,))]
                if {"tags", "labels"} <= tables:
                    for offset in range(0, len(result["items"]), 500):
                        catalog.add_tags(db, result["items"][offset:offset + 500])
                if "files" in tables:
                    by_version = {item["version"]:item for item in result["items"] if item["version"]}
                    names = db.execute("SELECT v.id, f.name " + catalog.BASE +
                                       " JOIN files f ON f.version=v.id WHERE m.deleted IS NULL AND (?='assets' OR m.kind='scene') AND f.ordinal>0",
                                       (items,))
                    for version, name in names:
                        by_version[version].setdefault("filenames", []).append(name)
                if not guest and "snapshot_members" in tables:
                    result["has_dependencies"] = bool(db.execute("SELECT 1 FROM snapshot_members LIMIT 1").fetchone())
            return result
    except (ValueError, sqlite3.Error, OSError):
        return {}


def directories(home, current, *, items=None, shared_rows=None):
    result = []
    seen = set()
    guest = shared_rows is not None
    rows = shared_rows if guest else known_libraries.entries(home)
    for saved in rows:
        root = saved["root"]
        if root:
            try:
                stat = (Path(root) / "library.sqlite3").stat()
                identity = (stat.st_dev, stat.st_ino)
                if stat.st_ino and identity in seen:
                    continue
                seen.add(identity)
            except OSError:
                pass
        details = describe(saved, items=items, guest=guest)
        if guest and not details:
            continue
        row = {"key": catalog_key(root) if root else None, "name": saved["name"],
               "current": bool(root and Path(root) == current), **details}
        if guest:
            row["key"] = shared_key(saved)
            for item in row.get("items", []):
                qualify_item(row["key"], item)
        else:
            row["root"] = root
            if root and saved.get("instance_id"):
                row["binding"] = binding(saved)
        result.append(row)
    return result


def shared_key(saved):
    # Bind links to the registered instance, even after a disk is replaced.
    identity = catalog_key(saved["root"]) + ":" + saved["instance_id"]
    return hashlib.sha256(identity.encode()).hexdigest()


def qualify_item(source, item):
    item["id"] = source + "~" + item["id"]
    if item.get("version"):
        item["version"] = source + "~" + item["version"]
    for version in item.get("versions", []):
        version["id"] = source + "~" + version["id"]
        for file in version["files"]:
            file["version"] = version["id"]


def sharing_scope(desktop, instance):
    """Only the host may opt in. A guest request never discovers or registers folders."""
    if desktop is None:
        return None
    path = desktop.preferences.parent / "library-history.sqlite3"
    try:
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro", uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            if not db.execute("SELECT 1 FROM guest_shares WHERE instance_id=?", (instance,)).fetchone():
                return None
            return [dict(row) for row in db.execute("""
                SELECT l.root,l.name,l.library_id,l.instance_id FROM libraries l
                LEFT JOIN directory_changes c USING(key)
                WHERE l.root!='' AND coalesce(c.removed,0)=0
                ORDER BY last_used_ns DESC, lower(name), l.key""")]
    except sqlite3.Error:
        return None


def is_legacy(db):
    return not db.execute("""SELECT 1 FROM sqlite_schema
                             WHERE name IN ('library_identity','media','access_settings')""").fetchone()


class GuestLibrary(Library):
    """Use the registered index in read-only mode, without starting another server."""
    def __init__(self, saved):
        self.saved = saved
        self.snapshot = None
        self.root = Path(saved["root"])
        self.blobs = self.root / "objects"

    @contextmanager
    def connect(self):
        if self.snapshot is not None:
            yield self.snapshot
            return
        with self.open_index() as db:
            self.snapshot = db
            try:
                yield db
            finally:
                self.snapshot = None

    @contextmanager
    def open_index(self):
        if not self.saved["instance_id"]:
            # Pre-identity databases store a single file per version. Upgrade a temporary
            # snapshot only. Browsing a shared folder must never migrate its on-disk data.
            uri = (self.root / "library.sqlite3").as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as source, closing(sqlite3.connect(":memory:")) as db:
                source.execute("BEGIN")
                if self.saved["library_id"] or not is_legacy(source):
                    raise Problem("目录已更换。", 409)
                source.backup(db)
                db.row_factory = sqlite3.Row
                db.execute("PRAGMA trusted_schema=OFF")
                columns = {r[1] for r in db.execute("PRAGMA table_info(versions)")}
                for name, default in (("preview","NULL"), ("created","''"), ("note","''"), ("rights","'unknown'")):
                    if name not in columns:
                        db.execute(f"ALTER TABLE versions ADD COLUMN {name} TEXT DEFAULT {default}")
                self.initialize_index(db, db.execute("PRAGMA user_version").fetchone()[0])
                db.execute("PRAGMA query_only=ON")
                yield db
            return
        with saved_index(self.saved) as db:
            if access_keys.mandatory(db):
                raise Problem("此目录需要访问密钥。", 403)
            yield db


def binding(saved):
    """A path locates a registration. The identity pair detects replaced indexes."""
    return hashlib.sha256((saved["library_id"] + ":" + saved["instance_id"]).encode()).hexdigest()


class RegisteredLibrary(Library):
    """Desktop owner only. Never initialize or migrate a directory on access."""
    use_uri = True

    def __init__(self, saved, expected):
        if not saved or not saved.get("instance_id") or expected != binding(saved):
            raise Problem("目录已更换，请刷新。", 409)
        self.saved = saved
        self.root = Path(saved["root"])
        self.database = (self.root / "library.sqlite3").as_uri() + "?mode=rw"
        self.blobs = self.root / "objects"

    @contextmanager
    def connect(self, write=False, maintenance=False):
        try:
            if not write:
                with saved_index(self.saved) as db:
                    yield db
                return
            with super().connect(write=True) as db:
                identity = db.execute("SELECT library_id,instance_id FROM library_identity").fetchone()
                if not identity or binding(identity) != binding(self.saved):
                    raise Problem("目录已更换，请刷新。", 409)
                yield db
        except sqlite3.OperationalError as exc:
            raise Problem("目录暂时不可读写，请检查连接后重试。", 409) from exc
