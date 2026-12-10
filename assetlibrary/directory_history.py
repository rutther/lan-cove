"""Versioned directory history for the current Windows account.

The SQLite history coordinates writers. Both portable snapshots include removals,
so an older copy cannot restore a directory the owner deliberately removed.
"""
import hashlib
import json
import logging
import os
import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

FORMAT = "lancove.directory-history/1"
FILE = "directory-history-v1.json"
COLUMNS = ("key", "root", "name", "library_id", "instance_id", "last_used_ns", "source", "network", "native")
LOG = logging.getLogger(__name__)


def _private_install_user(folder):
    """Only mirror personal paths into an install folder restricted to this account."""
    import win32api
    import win32security as security
    token = security.OpenProcessToken(win32api.GetCurrentProcess(), 8)
    user_sid = security.GetTokenInformation(token, security.TokenUser)[0]
    trusted = {security.ConvertSidToStringSid(user_sid), "S-1-5-18", "S-1-5-32-544", "S-1-3-0"}
    descriptor = security.GetFileSecurity(str(folder), security.DACL_SECURITY_INFORMATION)
    acl = descriptor.GetSecurityDescriptorDacl()
    if acl is None:
        return False
    for i in range(acl.GetAceCount()):
        (kind, flags), mask, *_, sid = acl.GetAce(i)
        if kind != security.ACCESS_DENIED_ACE_TYPE and mask and security.ConvertSidToStringSid(sid) not in trusted:
            return False
    return security.ConvertSidToStringSid(user_sid) if os.access(folder, os.W_OK) else None


def destinations(home):
    primary = home / FILE
    if sys.platform != "win32":
        return [primary]
    from .cli import app_home, windows_local_appdata
    if home.resolve() != app_home().resolve():
        return [primary]
    files = [primary, home.parent / "LanCove" / "Recovery" / FILE]
    # A sandboxed profile must never publish test data into a real installation.
    if windows_local_appdata().resolve() != home.resolve().parent:
        return files
    install = Path(sys.executable).resolve().parent
    if not (install / "folder-recovery.json").is_file():
        # Independent Python launches share the installed application history too.
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\AssetTeam\Installer",
                                access=winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                install = Path(winreg.QueryValueEx(key, "Directory")[0]).resolve()
        except (ValueError, OSError):
            return files
        if not (install / "folder-recovery.json").is_file():
            return files
    protected = [Path(p).resolve() for name in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
                 if (p := os.environ.get(name))]
    if not any(install.is_relative_to(p) for p in protected):
        try:
            sid = _private_install_user(install)
            if sid:
                files.append(install / f"directory-history-{sid}-v1.json")
        except Exception as exc:
            LOG.debug("Could not verify install folder permissions: %s", exc)
    return files


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _valid(row):
    if not isinstance(row, dict):
        return False
    strings = ("key", "root", "name", "library_id", "instance_id", "source", "network")
    if not all(isinstance(row.get(k), str) for k in strings):
        return False
    if not all(type(row.get(k)) is int and 0 <= row[k] < (1 << 63) for k in ("last_used_ns", "revision")):
        return False
    if row.get("native") not in (0, 1) or type(row.get("removed")) is not bool:
        return False
    root = row["root"]
    if root:
        if not Path(root).is_absolute() or row["key"] != os.path.normcase(os.path.normpath(root)):
            return False
    elif not row["key"].startswith("unlocated:"):
        return False
    return isinstance(json.loads(row["network"]), dict)


def merge(db, files):
    db.execute("""CREATE TABLE IF NOT EXISTS directory_changes (
        key TEXT PRIMARY KEY, revision INTEGER NOT NULL, removed INTEGER NOT NULL)""")
    writable = []
    for path in files:
        try:
            doc = json.loads(path.read_bytes())
            if not isinstance(doc, dict):
                raise ValueError("invalid history")
            if doc.get("format") != FORMAT:
                LOG.warning("Preserving unrecognized directory history: %s", path)
                continue
            rows = doc["records"]
            if not isinstance(rows, list) or hashlib.sha256(encode(rows)).hexdigest() != doc["sha256"]:
                raise ValueError("invalid history checksum")
            if not all(_valid(row) for row in rows):
                raise ValueError("invalid history record")
            for row in rows:
                prior = db.execute("SELECT revision FROM directory_changes WHERE key=?", (row["key"],)).fetchone()
                if prior and prior[0] >= row["revision"]:
                    continue
                # Unversioned rows may have been written by an intervening 1.8.5 install.
                old = db.execute("SELECT * FROM libraries WHERE key=?", (row["key"],)).fetchone()
                if not prior and old and old["last_used_ns"] > row["last_used_ns"] and not row["removed"]:
                    mark(db, row["key"], after=row["revision"])
                    continue
                db.execute("INSERT OR REPLACE INTO libraries VALUES (?,?,?,?,?,?,?,?,?)",
                           tuple(row[k] for k in COLUMNS))
                db.execute("INSERT OR REPLACE INTO directory_changes VALUES (?,?,?)",
                           (row["key"], row["revision"], int(row["removed"])))
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, TypeError):
            LOG.warning("Damaged directory history: %s", path)
            # Keep the damaged copy until at least one valid directory is recovered.
        except OSError as exc:
            LOG.warning("Directory history inaccessible: %s", exc)
            continue
        writable.append(path)
    return writable


def mark(db, key, removed=False, after=0):
    revision = db.execute("SELECT coalesce(max(revision),0) FROM directory_changes").fetchone()[0]
    db.execute("INSERT OR REPLACE INTO directory_changes VALUES (?,?,?)",
               (key, max(revision + 1, after + 1, time.time_ns()), int(removed)))


def sync(db, paths):
    rows = []
    for row in db.execute("""SELECT l.*, c.revision, c.removed FROM libraries l
                              JOIN directory_changes c USING(key) ORDER BY l.key"""):
        rows.append(dict(row, removed=bool(row["removed"])))
    if not rows:
        return
    data = encode({"format": FORMAT, "records": rows, "sha256": hashlib.sha256(encode(rows)).hexdigest()})
    for path in paths:
        tmp = None
        try:
            if path.is_file() and path.read_bytes() == data:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=path.parent, delete=False) as out:
                tmp = Path(out.name)
                out.write(data)
                out.flush()
                os.fsync(out.fileno())
            os.replace(tmp, path)
        except OSError as exc:
            LOG.warning("Will retry directory history backup: %s", exc)
        finally:
            if tmp:
                tmp.unlink(missing_ok=True)
