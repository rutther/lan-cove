"""Stable keyset pagination across explicitly authorized work indexes."""
import sqlite3
from pathlib import Path
from . import known_libraries, local_catalogs
from .library import Problem

# Limit each source before merging. Delivery filters never remove a work.
QUERY = """
WITH page AS (
 SELECT id,name,rev FROM works WHERE id>? AND instr(lower(name),lower(?))>0
 ORDER BY id LIMIT 25
)
SELECT w.*,s.id AS snapshot,s.seq,r.decision,
  (SELECT v.seq FROM work_versions v JOIN deliveries d ON d.snapshot_id=v.id
   LEFT JOIN withdrawals x ON x.delivery_id=d.id
   WHERE v.work_id=w.id AND x.id IS NULL AND d.locale=? AND d.channel=?
   ORDER BY d.delivered_at DESC,d.seq DESC LIMIT 1) AS delivered
FROM page w
LEFT JOIN work_versions s ON s.work_id=w.id AND
 s.seq=(SELECT max(seq) FROM work_versions WHERE work_id=w.id)
LEFT JOIN work_reviews r ON r.snapshot_id=s.id
ORDER BY w.id
"""


def page(lib, desktop, args):
    with lib.connect() as db:
        current = dict(db.execute("SELECT * FROM library_identity").fetchone(), root=str(lib.root))
    entries = known_libraries.entries(desktop.preferences.parent) if desktop else [current]
    source = args.get("source", "")
    after, _, last = args.get("cursor", "").partition("/")
    result, directories, seen = [], [], set()
    for saved in entries:
        if not saved["root"]:
            continue
        key = local_catalogs.catalog_key(saved["root"])
        here = key == local_catalogs.catalog_key(current["root"])
        name = saved["name"]
        if desktop and sum(row["name"] == name for row in entries) > 1:
            name = Path(saved["root"]).name or name
        directory = dict(key=key, name=known_libraries.display_name(name, saved["root"] if desktop else None), current=here)
        try:
            with local_catalogs.saved_index(saved) as db:
                identity = db.execute("SELECT library_id,instance_id FROM library_identity").fetchone()
                directory["binding"] = local_catalogs.binding(identity)
                if desktop:
                    stat = (Path(saved["root"]) / "library.sqlite3").stat()
                    file_id = (stat.st_dev, stat.st_ino)
                    if stat.st_ino and file_id in seen:
                        continue
                    seen.add(file_id)
                if (not source or source == key) and key >= after:
                    rows = db.execute(QUERY, (last if key == after else "", args.get("q",""),
                                              args.get("locale",""), args.get("channel",""))).fetchall()
                    result.extend(dict(row, source=key) for row in rows)
        except (OSError, sqlite3.Error, Problem):
            directory["offline"] = True
        directories.append(directory)
    result.sort(key=lambda row: (row["source"],row["id"]))
    cursor = result[23]["source"]+"/"+result[23]["id"] if len(result)>24 else None
    return dict(items=result[:24], directories=directories, next_cursor=cursor)
