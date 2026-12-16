"""Review and recycle a selection or a complete folder tree in one catalog transaction."""
import hashlib
import json
import sqlite3

from . import catalog, scenes
from .library import Problem, ident, lookup, now


def preview(lib, db, data):
    tree, members, grants = [], [], []
    if ("folder" in data) == ("items" in data):
        raise Problem("请选择一个资产组或一批资产。")
    if "folder" in data:
        folder = data["folder"]
        if not isinstance(folder, str) or not folder:
            raise Problem("请选择资产组。")
        lookup(db, "folders", folder)
        branch = """WITH RECURSIVE branch(id,depth) AS (
            SELECT ?,0 UNION ALL SELECT f.id,b.depth+1 FROM folders f JOIN branch b ON f.parent=b.id)
        """
        tree = [dict(r) for r in db.execute(branch + """
            SELECT f.*,f.rowid AS slot,c.color FROM branch b JOIN folders f ON b.id=f.id
            LEFT JOIN folder_colors c ON c.folder=f.id ORDER BY b.depth,f.id""", (folder,))]
        grants = [tuple(r) for r in db.execute(branch + """
            SELECT key_id,folder FROM access_branches WHERE folder IN (SELECT id FROM branch)
            ORDER BY key_id,folder""", (folder,))]
        members = [dict(r) for r in db.execute(branch + """
            SELECT asset,folder,rev,deleted FROM media WHERE folder IN (SELECT id FROM branch)
            ORDER BY asset""", (folder,))]
        targets = {r["asset"] for r in members if r["deleted"] is None}
    else:
        items = data["items"]
        if not isinstance(items, list) or not 1 <= len(items) <= 1000:
            raise Problem("一次可删除 1 至 1000 项资产。")
        targets = set()
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or item["id"] in targets:
                raise Problem("资产编号无效或重复。")
            catalog.require_live(db, item["id"], item.get("rev"))
            targets.add(item["id"])
    rows, models = [], set()
    ids = sorted(targets)
    for start in range(0, len(ids), 500):
        chunk = ids[start:start+500]
        slots = ",".join("?" for _ in chunk)
        rows.extend(dict(r) for r in db.execute(f"""
            SELECT a.id,a.name,m.rev,m.kind FROM media m JOIN assets a ON a.id=m.asset
            WHERE a.id IN ({slots}) ORDER BY a.id""", chunk))
        models.update(r[0] for r in db.execute(f"""
            SELECT DISTINCT v.asset FROM versions v JOIN files f ON f.version=v.id
            WHERE v.asset IN ({slots}) AND lower(f.name) LIKE '%.glb'""", chunk))
    usage = scenes.affected_scenes(lib, db, models)
    state = json.dumps([tree, grants, members, rows, usage], sort_keys=True).encode()
    plan = dict(token=hashlib.sha256(state).hexdigest(), groups=len(tree), grants=len(grants),
                subgroups=[f["name"] for f in tree[1:]], count=len(rows), names=[r["name"] for r in rows],
                scenes=sum(r["kind"] == "scene" for r in rows), **usage)
    return plan, tree, members, ids


def apply(lib, db, data):
    plan, tree, members, ids = preview(lib, db, data)
    if plan["token"] != data.get("token"):
        raise Problem("删除范围已变化，请重新核对。", 409)
    stamp = now()
    db.executemany("UPDATE media SET deleted=?,modified=?,rev=rev+1 WHERE asset=?",
                   ((stamp, stamp, key) for key in ids))
    archive = None
    if tree:
        archive = ident()
        trail = [tree[0]["name"]]
        parent = tree[0]["parent"]
        while parent:
            row = lookup(db, "folders", parent)
            trail.append(row["name"])
            parent = row["parent"]
        db.execute("INSERT INTO recycled_groups VALUES (?,?,?,?)",
                   (archive, " › ".join(reversed(trail)), stamp, json.dumps(dict(tree=tree, members=members))))
        # Even earlier trash can reference the branch. Keep it deleted and remember its original parent.
        db.executemany("UPDATE media SET folder=NULL WHERE folder=?", ((f["id"],) for f in tree))
        # FK cascades remove direct grants. Never recreate those grants on restore.
        db.executemany("DELETE FROM folders WHERE id=?", ((f["id"],) for f in reversed(tree)))
    return {"count": len(ids), "archive": archive}


def groups(db):
    archives = [(r, json.loads(r["contents"])) for r in db.execute(
        "SELECT * FROM recycled_groups ORDER BY deleted DESC,rowid DESC")]
    if not archives:
        return []
    # Only a matching, untouched revision still belongs to its original group.
    deleted = dict(db.execute("SELECT asset, rev FROM media WHERE deleted IS NOT NULL AND folder IS NULL"))
    parents = {a["tree"][0]["parent"] for _, a in archives}
    rows = []
    for row, archive in archives:
        members = [m for m in archive["members"]
                   if deleted.get(m["asset"]) == m["rev"] + int(m["deleted"] is None)]
        dependent = any(f["id"] in parents for f in archive["tree"])
        rows.append(dict(id=row["id"], name=row["name"], deleted=row["deleted"],
                         count=sum(m["deleted"] is None for m in members),
                         can_forget=not members and not dependent))
    return rows


def restore(db, key):
    archive = json.loads(lookup(db, "recycled_groups", key)["contents"])
    root = archive["tree"][0]
    if root["parent"] and not db.execute("SELECT 1 FROM folders WHERE id=?", (root["parent"],)).fetchone():
        raise Problem("请先恢复上级资产组。", 409)
    try:
        for f in archive["tree"]:
            slot = f["slot"]
            if db.execute("SELECT 1 FROM folders WHERE rowid=?", (slot,)).fetchone():
                slot = None
            db.execute("INSERT INTO folders(rowid,id,parent,name) VALUES(?,?,?,?)",
                       (slot, f["id"], f["parent"], f["name"]))
            if f["color"]:
                catalog.set_folder_color(db, f["id"], f["color"])
    except sqlite3.IntegrityError as exc:
        raise Problem("已有同名资产组，请先将它重命名。", 409) from exc
    stamp = now()
    for m in archive["members"]:
        # A separate restore or a later deletion changes rev. Leave those assets alone.
        live_before = m["deleted"] is None
        db.execute("""UPDATE media SET folder=?,deleted=?,rev=rev+1,modified=?
                   WHERE asset=? AND deleted IS NOT NULL AND folder IS NULL AND rev=?""",
                   (m["folder"], m["deleted"], stamp, m["asset"], m["rev"] + int(live_before)))
    db.execute("DELETE FROM recycled_groups WHERE id=?", (key,))
    return {"id": root["id"]}


def purge(lib, db, data, garbage):
    """Delete an explicitly confirmed, revision-pinned selection in one directory."""
    if data.get("confirm") is not True:
        raise Problem("请确认彻底删除。")
    if "archive" in data:
        if "items" in data or not isinstance(data["archive"], str):
            raise Problem("请单独选择一个已清空的资产组。")
        group = next((g for g in groups(db) if g["id"] == data["archive"]), None)
        if not group or not group["can_forget"]:
            raise Problem("资产组已变更，或仍有关联的资产或子组。请刷新回收站。", 409)
        db.execute("DELETE FROM recycled_groups WHERE id=?", (group["id"],))
        return {"count": 0}
    items = data.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 500:
        raise Problem("请选择 1 至 500 项回收站资产。")
    ids = set()
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or item["id"] in ids:
            raise Problem("资产编号无效或重复。")
        catalog.require_live(db, item["id"], item.get("rev"), trash=True)
        ids.add(item["id"])
    params = sorted(ids)
    slots = ",".join("?" for _ in params)
    versions = f"SELECT id FROM versions WHERE asset IN ({slots})"
    # New scenes pin files by foreign key. Old, unindexed scenes must also be
    # checked, including ones in the bin which users may restore later.
    if db.execute(f"SELECT 1 FROM files WHERE version IN ({versions}) AND lower(name) LIKE '%.glb'", params).fetchone():
        scenes.backfill_model_files(lib, db)
        for row in db.execute(f"""SELECT a.name, v.id, r.model_version FROM media m
            JOIN assets a ON a.id=m.asset JOIN versions v ON v.asset=a.id
            LEFT JOIN scene_model_files r ON r.scene_version=v.id
            WHERE m.kind='scene' AND a.id NOT IN ({slots})
            AND (r.model_version IS NULL OR r.model_version IN ({versions})) LIMIT 1""", params * 2):
            if row["model_version"]:
                raise Problem("场景「"+row["name"]+"」仍在引用模型，请先处理该场景。", 409)
            raise Problem("无法核对场景「"+row["name"]+"」的引用，请检查文件是否在线。", 409)
    for field in ("digest", "preview"):
        garbage.update(r[0] for r in db.execute(f"SELECT {field} FROM versions WHERE asset IN ({slots}) AND {field} IS NOT NULL", params))
    garbage.update(r[0] for r in db.execute(f"SELECT digest FROM files WHERE version IN ({versions})", params))
    try:
        for table, field in (("scene_model_files","scene_version"), ("external_members","version_id"),
                             ("rights_history","version_id"), ("files","version")):
            db.execute(f"DELETE FROM {table} WHERE {field} IN ({versions})", params)
        db.execute(f"DELETE FROM import_files WHERE job IN (SELECT id FROM imports WHERE asset_id IN ({slots}))", params)
        db.execute(f"DELETE FROM imports WHERE asset_id IN ({slots})", params)
        for table in ("search_docs","search_terms","labels","media","versions"):
            db.execute(f"DELETE FROM {table} WHERE asset IN ({slots})", params)
        db.execute(f"DELETE FROM asset_traits WHERE asset_id IN ({slots})", params)
        db.execute(f"DELETE FROM assets WHERE id IN ({slots})", params)
    except sqlite3.IntegrityError as exc:
        raise Problem("作品、任务或交接记录仍在引用所选资产。本次没有删除任何资产。", 409) from exc
    return {"count":len(ids)}


def reclaim(lib, candidates):
    """Only unlink unshared content in this library's own object store.

    Never follow directory links or remove external originals, backup files,
    or objects on storage volumes which may serve other libraries.
    """
    import re
    try:
        with lib.connect(write=True) as db:
            used = {r[0] for r in db.execute("""SELECT digest FROM versions UNION SELECT preview FROM versions
                         UNION SELECT digest FROM files UNION SELECT sha256 FROM external_members""")}
            root = lib.root.resolve() / "objects"
            if root.resolve() != root:
                return
            for digest in candidates - used:
                if not re.fullmatch("[a-f0-9]{64}", digest):
                    continue
                obj = root / digest[:2] / digest
                try:
                    if obj.resolve() == obj:
                        obj.unlink(missing_ok=True)
                except OSError:
                    continue  # A running preview may hold an open handle.
    except (Problem, sqlite3.Error, OSError):
        # A new migration barrier or an ejected disk must never retry a deletion.
        return
