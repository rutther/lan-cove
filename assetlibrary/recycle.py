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
    return [dict(id=r["id"], name=r["name"], deleted=r["deleted"],
                 count=sum(m["deleted"] is None for m in json.loads(r["contents"])["members"]))
            for r in db.execute("SELECT * FROM recycled_groups ORDER BY deleted DESC,rowid DESC")]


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
