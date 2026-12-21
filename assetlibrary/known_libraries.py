"""Per-user catalog of previously opened or prepared libraries, including offline ones."""
import hashlib
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from . import directory_history

LOCAL = {"shared": False, "bind": "127.0.0.1", "port": 8786, "lan_browse": False}
ID = ("library_id", "instance_id")


def _key(path):
    return os.path.normcase(os.path.normpath(str(path)))


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _identity(row):
    return all(isinstance(row.get(k), str) and row[k] for k in (*ID, "name"))


def _absolute(value):
    return isinstance(value, str) and bool(value) and "\x00" not in value and Path(value).is_absolute()


def _network(row):
    if row.get("shared") is not True:
        return dict(LOCAL, port=row.get("port", LOCAL["port"]))
    return {key: row.get(key, fallback) for key, fallback in LOCAL.items()}


def _history_connection(home):
    path = home / "library-history.sqlite3"

    def connect():
        db = sqlite3.connect(path, timeout=10)
        try:
            db.execute("SELECT name FROM sqlite_schema LIMIT 1").fetchone()
        except BaseException:
            db.close()
            raise
        return db

    def corrupt(exc):
        code = getattr(exc, "sqlite_errorcode", None)
        if code is None:  # Python 3.10 does not expose SQLite's numeric code.
            return str(exc) in ("file is not a database", "database disk image is malformed")
        return (code & 255) in (sqlite3.SQLITE_NOTADB, sqlite3.SQLITE_CORRUPT)

    try:
        return connect()
    except sqlite3.DatabaseError as exc:
        if not corrupt(exc):
            raise
    # Recheck after acquiring the repair lock. Another process may have recovered it.
    with (home / "directory-history-repair.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            return connect()
        except sqlite3.DatabaseError as exc:
            if not corrupt(exc):
                raise
        backup = home / ("history-damaged-" + str(time.time_ns()))
        backup.mkdir()
        for suffix in ("-wal", "-shm", "-journal", ""):
            source = Path(str(path) + suffix)
            if source.exists():
                source.rename(backup / source.name)
        return connect()


@contextmanager
def _catalog(home):
    home.mkdir(parents=True, exist_ok=True)
    with closing(_history_connection(home)) as db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS libraries (
            key TEXT PRIMARY KEY, root TEXT NOT NULL, name TEXT NOT NULL, library_id TEXT NOT NULL,
            instance_id TEXT NOT NULL, last_used_ns INTEGER NOT NULL, source TEXT NOT NULL,
            network TEXT NOT NULL, native INTEGER NOT NULL)""")
        db.execute("CREATE TABLE IF NOT EXISTS migration (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        with db:
            db.execute("BEGIN IMMEDIATE")
            files = directory_history.merge(db, directory_history.destinations(home))
            yield db
            db.execute("""INSERT OR IGNORE INTO directory_changes
                          SELECT key, 1, 0 FROM libraries""")
        # Commit first. Serialize snapshot publication with all other registry writers.
        with db:
            db.execute("BEGIN IMMEDIATE")
            directory_history.sync(db, files)


def _legacy(home):
    """Recover absolute paths from the formats which actually stored them."""
    rows = []
    pathless = []
    snapshots = list((home / "updates").glob("*/checkpoint.json")) + list((home / "updates").glob("*/desktop.json"))
    paths = [*sorted(snapshots), home / "desktop.json", *sorted((home / "known-libraries").glob("*.json")),
             *sorted(home.glob("update-*.json")), home / "last-update.json", *sorted(home.glob("library-*.json"))]
    for path in paths:
        if not path.is_file():
            continue
        row = _read(path)
        try:
            used = path.stat().st_mtime_ns
        except OSError:
            continue
        root = row.get("root")
        network = LOCAL
        origin = "legacy"
        if path.parent == home / "known-libraries" and row.get("format") == "lancove.directory/1":
            if (_absolute(root) and isinstance(row.get("name"), str) and all(isinstance(row.get(k), str) for k in ID)
                    and type(row.get("last_used_ns")) is int and 0 <= row["last_used_ns"] < (1 << 63)):
                rows.append((_key(root), root, row, row["last_used_ns"], "retained", _network(row)))
            continue
        if path.name == "desktop.json":
            if path.parent == home:
                network, origin = _network(row), "desktop"
            else:
                used = 1
            if not _absolute(root) or any(k in row and not isinstance(row[k], str) for k in ID):
                continue
            # Earlier desktop settings can contain a location alone. Preserve it even
            # when a removable drive is absent. Validate any saved IDs at actual open time.
            record = {k: row.get(k) or "" for k in ID}
            record["name"] = (row.get("name") if isinstance(row.get("name"), str) else "") or Path(root).name or root
            rows.append((_key(root), root, record, used, origin, network))
            continue
        elif path.name.startswith("update-") or path.name in ("last-update.json", "checkpoint.json"):
            row = row.get("identity") or {}
            if not isinstance(row, dict):
                continue
            # Receipt writes also occur during unattended updates.
            used = 1
        elif path.name.startswith("library-"):
            if _identity(row) and not _absolute(root):
                pathless.append((path.stem[8:], row, used))
                continue
            origin = "serve"
        elif row.get("opened", True) is False:
            used = 0
        if _absolute(root) and _identity(row):
            rows.append((_key(root), root, row, used, origin, network))
    return rows, pathless


def _local_parent(parent):
    if parent == parent.parent or str(parent).startswith(("//", "\\\\")):
        return False
    if os.name == "nt":
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(str(parent.anchor)) in (2, 3, 6)
    return True


def _nearby(home, roots, unresolved):
    """Check default folders and immediate siblings by exact legacy path hash, without a disk sweep."""
    if not unresolved:
        return {}
    parents = {home, *(Path(root).parent for root in roots)}
    matches = {}
    def candidate(path):
        digest = hashlib.sha256(os.fsencode(str(path))).hexdigest()
        if digest in unresolved:
            matches[digest] = str(path)
    for root in roots:
        candidate(Path(root))
    for parent in parents:
        if not _local_parent(parent):
            continue
        try:
            with os.scandir(parent) as children:
                for i, child in enumerate(children):
                    if i >= 512:
                        break
                    candidate(Path(child.path))
        except OSError:
            continue
    return matches


def _discover_local(home, known):
    # Earlier examples were placed directly in the private profile, with no bookmark.
    # A review of these directories reads sqlite metadata; the regular open migrates the database.
    from .desktop_service import read_identity

    reserved = {"updates", "backups", "assetteam-rollback", "rollback", "cache", "caches",
                "update-assistant", "known-libraries", "temp", "tmp", "logs"}
    with os.scandir(home) as dirs:
        for child in dirs:
            if child.name.casefold() in reserved or child.name.startswith("."):
                continue
            root = Path(child.path)
            if _key(root) in known:
                continue
            try:
                if not child.is_dir(follow_symlinks=False):
                    continue
                if getattr(child.stat(follow_symlinks=False), "st_file_attributes", 0) & 0x400:
                    continue
                if not (root/"library.sqlite3").is_file():
                    continue
                record = {"library_id": "", "instance_id": "", **read_identity(root)}
            except (ValueError, OSError, sqlite3.Error):
                continue
            yield _key(root), str(root), record, 0, "discovered", LOCAL


def _canonical_root(path):
    try:
        return str(Path(path).resolve())
    except (OSError, RuntimeError):
        return os.path.normpath(str(path))


def _merge_short_paths(db):
    # Older records can use an 8.3 spelling even when another process saved the
    # expanded Windows profile path. Keep the most recent registration or removal.
    if os.name != "nt":
        return
    for old in db.execute("SELECT * FROM libraries WHERE instr(root,'~')>0").fetchall():
        root = _canonical_root(old["root"])
        key = _key(root)
        if key == old["key"]:
            continue
        other = db.execute("SELECT * FROM libraries WHERE key=?", (key,)).fetchone()
        def state(row):
            change = db.execute("SELECT revision,removed FROM directory_changes WHERE key=?", (row["key"],)).fetchone()
            return tuple(change) if change else (1, 0)
        rev, removed = state(old)
        if not other or (rev, removed, old["last_used_ns"]) > (*state(other), other["last_used_ns"]):
            data = dict(old, key=key, root=root)
            db.execute("INSERT OR REPLACE INTO libraries VALUES (?,?,?,?,?,?,?,?,?)",
                       tuple(data[col] for col in directory_history.COLUMNS))
            db.execute("INSERT OR REPLACE INTO directory_changes VALUES (?,?,?)", (key,rev,removed))
        db.execute("DELETE FROM libraries WHERE key=?", (old["key"],))
        db.execute("DELETE FROM directory_changes WHERE key=?", (old["key"],))


def _import(db, home, candidate=None):
    _merge_short_paths(db)
    known_rows = {row["key"]: dict(row) for row in db.execute("SELECT * FROM libraries WHERE root != ''")}
    rows, pathless = _legacy(home)
    known = [row["root"] for row in known_rows.values()]
    roots = {*(row[1] for row in rows), *known, str(home / "Library"), str(home / "MediaLibrary")}
    if candidate is not None:
        roots.add(str(candidate))
    hashes = {hashlib.sha256(os.fsencode(root)).hexdigest(): root for root in roots}
    unresolved = {row[0] for row in pathless} - hashes.keys()
    matches = dict(hashes)
    if unresolved:
        signature = hashlib.sha256(json.dumps(sorted(roots) + sorted(unresolved)).encode()).hexdigest()
        previous = db.execute("SELECT value FROM migration WHERE key='nearby'").fetchone()
        if not previous or previous[0] != signature:
            matches.update(_nearby(home, roots, unresolved))
            db.execute("INSERT OR REPLACE INTO migration VALUES ('nearby', ?)", (signature,))
    for digest, row, used in pathless:
        root = matches.get(digest, "")
        rows.append((_key(root) if root else "unlocated:" + digest, root, row, used, "serve", LOCAL))
    rows.extend(_discover_local(home, known_rows.keys() | {row[0] for row in rows}))
    existing = {row[0] for row in db.execute("SELECT key FROM libraries")}
    strongest = {}
    normalized = []
    for key, root, record, used, origin, network in rows:
        if root:
            root = _canonical_root(root)
            key = _key(root)
        normalized.append((key, root, record, used, origin, network))
    desktop = next((row for row in normalized if row[4] == "desktop"), None)
    ordered = sorted(normalized, key=lambda row: -row[3])
    for key, _, record, *_ in ordered:
        if _identity(record):
            strongest.setdefault(key, record)
    for key, root, record, used, origin, network in ordered:
        other = strongest.get(key)
        if other and not _identity(record) and all(not record.get(k) or record[k] == other[k] for k in ID):
            record = dict(record, **{k: other[k] for k in ID})
        # Older desktop launches wrote the bookmark after desktop.json.
        # Its timestamp determines recency, and desktop.json supplies the listener settings.
        if (desktop and key == desktop[0] and
                all(not desktop[2].get(k) or desktop[2][k] == record[k] for k in ID)):
            network = desktop[5]
        if key in existing:
            continue
        db.execute("INSERT OR IGNORE INTO libraries VALUES (?,?,?,?,?,?,?,?,0)",
            (key, root, record["name"], record["library_id"], record["instance_id"], used, origin, json.dumps(network)))
        existing.add(key)


def display_name(name, root):
    """Resolve old generic captions without changing the persisted identity or directory."""
    generic = ("览库资料库", "览库存储库")
    if name not in generic:
        return name
    folder = Path(root).name if root else None
    return folder if folder and folder not in generic else "默认存储库"


def remember(home, root, identity, *, opened=True, source="desktop", network=None, reinstate=False, replaces=None):
    """Record a successful explicit open, or retain an unopened/automatically restored bookmark."""
    if not _identity(identity):
        raise ValueError("存储库身份记录缺失。")
    root = str(Path(root).resolve())
    with _catalog(Path(home)) as db:
        _import(db, Path(home))
        key = _key(root)
        prior = db.execute("SELECT removed FROM directory_changes WHERE key=?", (key,)).fetchone()
        if prior and prior[0] and not (opened or reinstate):
            return
        old_key = _key(_canonical_root(replaces)) if replaces else None
        if old_key and old_key != key:
            old = db.execute("SELECT library_id FROM libraries WHERE key=?", (old_key,)).fetchone()
            if old and old[0] and old[0] != identity["library_id"]:
                raise ValueError("原目录属于另一个项目。")
            if old:
                directory_history.mark(db, old_key, removed=True)
        before = db.execute("SELECT * FROM libraries WHERE key=?", (key,)).fetchone()
        db.execute("""INSERT INTO libraries VALUES (?,?,?,?,?,?,?,?,1)
            ON CONFLICT(key) DO UPDATE SET name=excluded.name, library_id=excluded.library_id,
            instance_id=excluded.instance_id, last_used_ns=CASE WHEN excluded.last_used_ns>0
                THEN max(excluded.last_used_ns, libraries.last_used_ns) ELSE libraries.last_used_ns END,
            source=CASE WHEN excluded.last_used_ns>0 THEN excluded.source ELSE libraries.source END,
            network=CASE WHEN ? THEN excluded.network ELSE libraries.network END, native=1""",
            (_key(root), root, identity["name"], identity["library_id"], identity["instance_id"],
             time.time_ns() if opened else 0, source, json.dumps(_network(network or {})), network is not None or source == "serve"))
        if (prior and prior[0]) or before != db.execute("SELECT * FROM libraries WHERE key=?", (key,)).fetchone():
            directory_history.mark(db, key)


def reserve_local(home, name):
    """Reserve a fresh sibling. Removed roots also stay reserved across reinstalls."""
    with _catalog(home) as db:
        reserved = {r[0] for r in db.execute("SELECT key FROM libraries")}
    number = 1
    while True:
        path = home / (name if number == 1 else f"{name}-{number}")
        number += 1
        if _key(path) in reserved:
            continue
        try:
            path.mkdir()
        except FileExistsError:
            continue
        return path


def forget(home, root):
    """Remove registration only. Keep files and suppress stale recovery records."""
    key = _key(Path(root).resolve())
    with _catalog(Path(home)) as db:
        _import(db, Path(home))
        if not db.execute("SELECT 1 FROM libraries WHERE key=?", (key,)).fetchone():
            raise ValueError("文件目录未登记。")
        directory_history.mark(db, key, removed=True)


def share_directories(home, instance, enabled):
    with _catalog(home) as db:
        db.execute("CREATE TABLE IF NOT EXISTS guest_shares(instance_id TEXT PRIMARY KEY)")
        if enabled:
            db.execute("INSERT OR IGNORE INTO guest_shares VALUES(?)", (instance,))
        else:
            db.execute("DELETE FROM guest_shares WHERE instance_id=?", (instance,))


def entries(home, *, candidate=None):
    home = Path(home)
    with _catalog(home) as db:
        _import(db, home, candidate)
        result = []
        for row in db.execute("""SELECT * FROM libraries l WHERE NOT EXISTS (
                SELECT 1 FROM directory_changes c WHERE c.key=l.key AND c.removed=1) AND (root != '' OR NOT EXISTS (
                SELECT 1 FROM libraries located WHERE located.root != '' AND located.library_id=l.library_id
                AND located.instance_id=l.instance_id))
                ORDER BY last_used_ns DESC, lower(name), key"""):
            result.append(dict(root=row["root"], name=row["name"], library_id=row["library_id"],
                instance_id=row["instance_id"], opened=row["last_used_ns"]>0, last_used_ns=row["last_used_ns"],
                source=row["source"], needs_location=not row["root"], **json.loads(row["network"])))
        return result


def at_path(home, root):
    root = Path(root).resolve()
    key = _key(root)
    return next((row for row in entries(home, candidate=root) if row["root"] and _key(row["root"]) == key), None)


def network_settings(home, root):
    return _network(at_path(home, root) or {})
