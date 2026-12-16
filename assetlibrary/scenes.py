"""Validate editable scene manifests inside the catalog write transaction."""
import json
import math
import re

from .library import Problem


MAX_INSTANCES = 512
MAX_ASSEMBLY_DEPTH = 16


def validate_lights(data):
    # The rig is optional so historic versions keep their existing appearance.
    if "lancoveEnvironment" in data:
        env = data["lancoveEnvironment"]
        if (not isinstance(env, dict) or env.get("environment") not in ("original", "studio", "outside")
                or env.get("preset") not in ("studio", "side", "flat")
                or type(env.get("strength")) is not int or not 0 <= env["strength"] <= 150
                or env["strength"] % 5 or not isinstance(env.get("mainShadow"), bool)
                or not isinstance(env.get("background"), str)
                or not re.fullmatch("#[a-fA-F0-9]{6}", env["background"])):
            raise Problem("场景环境光参数无效。")
    lamps = data.get("lancoveLights", [])
    if not isinstance(lamps, list) or len(lamps) > 32:
        raise Problem("每个场景最多 32 盏灯")
    def valid(value, low, high):
        return type(value) in (int, float) and low <= value <= high
    seen = set()
    for lamp in lamps:
        if not isinstance(lamp, dict):
            raise Problem("场景灯具数据无效。")
        target = lamp.get("target")
        name = lamp.get("name")
        key = lamp.get("id")
        if (type(key) is not int or not 1 <= key <= 2**31-1 or key in seen
                or lamp.get("type") not in ("point", "area", "spot")
                or not isinstance(name, str) or not name.strip() or len(name) > 48
                or not isinstance(lamp.get("enabled"), bool) or not isinstance(lamp.get("shadow"), bool)
                or not isinstance(target, list) or len(target) != 3
                or not all(valid(x, -1e9, 1e9) for x in target)
                or not all(valid(lamp.get(field), lo, hi) for field, lo, hi in (
                    ("angle", -180, 180), ("height", -1e9, 1e9), ("distance", 0, 1e9),
                    ("power", 0, 250), ("kelvin", 2700, 10000), ("width", .25, 10),
                    ("beam", 5, 120), ("range", 1, 60)))):
            raise Problem("场景灯具数据无效。")
        seen.add(key)


def validate_visibility(data):
    if "lancoveHidden" not in data:
        return
    hidden = data["lancoveHidden"]
    known = {item["id"] for key in ("instances", "assemblies") for item in data.get(key, [])
             if isinstance(item.get("id"), str)}
    if (not isinstance(hidden, list) or len(hidden) > len(known)
            or any(not isinstance(uid, str) or uid not in known for uid in hidden)
            or len(set(hidden)) != len(hidden)):
        raise Problem("隐藏列表包含重复或不存在的部件或组合。")


def validate_assemblies(data):
    """Assemblies index existing placements. Neither paths nor model IDs imply membership."""
    rows = data.get("assemblies", [])
    if not isinstance(rows, list) or len(rows) > MAX_INSTANCES:
        raise Problem("场景组合列表无效或超过数量上限。")
    if not rows:
        return
    parts = set()
    for item in data["instances"]:
        uid = item.get("id")
        if not isinstance(uid, str) or uid in parts:
            raise Problem("部件标识无效或重复。")
        parts.add(uid)
    groups = set()
    parent = {}
    for row in rows:
        uid = row.get("id") if isinstance(row, dict) else None
        if (not isinstance(uid, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", uid)
                or uid in parts or uid in groups):
            raise Problem("组合标识无效或重复。")
        groups.add(uid)
        name = row.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 140:
            raise Problem("请为组合填写名称（最多 140 字）。")
        for key in ("position", "rotation"):
            values = row.get(key)
            if not isinstance(values, list) or len(values) != 3 or not all(
                    type(v) in (float, int) and abs(v) <= 1e9 for v in values):
                raise Problem("组合的位置和旋转需要三个有效数值。")
        members = row.get("members")
        if not isinstance(members, list) or not members:
            raise Problem("组合内至少要有一项。")
        for child in members:
            if not isinstance(child, str) or child in parent:
                raise Problem("同一项不能重复加入组合。")
            parent[child] = uid
    if parent.keys() - parts - groups:
        raise Problem("组合引用了不存在的成员。")
    for uid in groups:
        depth = 1
        while uid in parent:
            uid = parent[uid]
            depth += 1
            if depth > MAX_ASSEMBLY_DEPTH:
                raise Problem("组合存在循环或超过 16 层。")


def inherit_attachments(db, asset, rows, data):
    base = data.get("scene_base")
    if not isinstance(base, str) or not db.execute(
        "SELECT 1 FROM versions WHERE asset=? AND id=?", (asset, base)
    ).fetchone():
        raise Problem("请选择此场景的原版本。")
    omitted = data.get("omit_files", [])
    if not isinstance(omitted, list) or any(type(i) is not int for i in omitted):
        raise Problem("移除附件的序号无效。")
    previous = list(db.execute("SELECT * FROM files WHERE version=? ORDER BY ordinal", (base,)))
    attachments = {f["ordinal"] for f in previous if f["name"] not in ("scene.json", "cover.png")}
    if not set(omitted) <= attachments:
        raise Problem("选中的附件不属于原版本。")
    names = {r["name"].casefold() for r in rows}
    return rows + [dict(f) for f in previous if f["name"].casefold() not in names
                   and f["ordinal"] not in omitted and f["name"] != "scene.json"]


def validate_scene(lib, db, rows):
    if not rows or rows[0]["name"] != "scene.json" or rows[0]["size"] > 1024 * 1024:
        raise Problem("三维场景首文件必须是 1 MiB 以内的 scene.json。")
    try:
        path = rows[0].get("staged") or lib.path(rows[0]["digest"])
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, ValueError, RecursionError):
        raise Problem("场景清单不是有效的 UTF-8 JSON。") from None
    if not isinstance(data, dict) or data.get("format") != "asset-team.scene/1":
        raise Problem("场景清单格式无效。")
    items = data.get("instances")
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_INSTANCES:
        raise Problem(f"一个场景可保存 1 到 {MAX_INSTANCES} 个部件。")
    seen = set()
    model_files = set()
    for item in items:
        if not isinstance(item, dict):
            raise Problem("场景部件无效。")
        for key in ("id", "asset", "version"):
            if not isinstance(item.get(key), str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", item[key]):
                raise Problem("场景部件或来源标识无效。")
        if item["id"] in seen:
            raise Problem("场景部件 ID 重复。")
        seen.add(item["id"])
        systems = item.get("systemPath", [])
        if not isinstance(systems, list) or len(systems) > 16 or any(
            not isinstance(name, str) or not name.strip() or len(name) > 140 for name in systems
        ):
            raise Problem("系统路径需要一到十六层有效名称，未归类的部件可留空。")
        if "locked" in item and type(item["locked"]) is not bool:
            raise Problem("部件锁定状态无效。")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip() or len(name) > 140:
            raise Problem("请为每个部件填写名称（最多 140 字）。")
        for key in ("position", "rotation", "scale"):
            values = item.get(key)
            if not isinstance(values, list) or len(values) != 3 or not all(
                type(v) in (int, float) and abs(v) <= 1e9 and math.isfinite(v)
                and (key != "scale" or v > 0) for v in values
            ):
                raise Problem("部件变换需要三个有效数值，缩放必须为正。")
        ordinal = item.get("ordinal")
        if type(ordinal) is not int or not 0 <= ordinal < 128:
            raise Problem("模型文件序号无效。")
        row = db.execute("""SELECT f.name FROM files f JOIN versions v ON v.id=f.version
                            WHERE v.asset=? AND v.id=? AND f.ordinal=?""",
                         (item["asset"], item["version"], ordinal)).fetchone()
        if not row or not row["name"].lower().endswith(".glb"):
            raise Problem("此部件引用的 GLB 文件或版本不存在。")
        model_files.add((item["version"], ordinal))
    validate_lights(data)
    validate_assemblies(data)
    validate_visibility(data)
    return model_files


def backfill_model_files(lib, db):
    pending = db.execute("""SELECT f.version,f.name,f.digest,f.size FROM media m
        JOIN versions v ON v.asset=m.asset JOIN files f ON f.version=v.id AND f.ordinal=0
        WHERE m.kind='scene' AND NOT EXISTS
        (SELECT 1 FROM scene_model_files r WHERE r.scene_version=v.id)""")
    for row in pending:
        try:
            refs = validate_scene(lib, db, [dict(row)])
        except (OSError, Problem):
            # A disconnected disk can come back on a later start. Keep its size unknown.
            continue
        db.executemany("INSERT INTO scene_model_files VALUES(?,?,?)", ((row["version"],*ref) for ref in refs))


def scene_usage(lib, db, asset):
    if not db.execute("""SELECT 1 FROM versions v JOIN files f ON f.version=v.id
                          WHERE v.asset=? AND lower(f.name) LIKE '%.glb' LIMIT 1""",(asset,)).fetchone():
        return dict(items=[],unreadable=0)
    return affected_scenes(lib, db, {asset})


def affected_scenes(lib, db, assets):
    """Read each scene version only once, even for large groups."""
    if not assets:
        return dict(items=[], unreadable=0)
    rows = db.execute("""SELECT a.id,a.name,v.num,f.digest FROM media m JOIN assets a ON a.id=m.asset
                      JOIN versions v ON v.asset=m.asset JOIN files f ON f.version=v.id AND f.ordinal=0
                      WHERE m.kind='scene' AND m.deleted IS NULL ORDER BY a.name,v.num DESC""")
    found, unreadable = [], 0
    for row in rows:
        try:
            data = json.loads(lib.path(row["digest"]).read_bytes())
            count = sum(item["asset"] in assets for item in data["instances"])
        except (OSError, KeyError, TypeError, ValueError):
            unreadable += 1
            continue
        if count:
            found.append(dict(id=row["id"], name=row["name"], version=row["num"], count=count))
    return dict(items=found, unreadable=unreadable)
