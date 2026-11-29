"""Validate editable scene manifests inside the catalog write transaction."""
import json
import math
import re

from .library import Problem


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
    if not isinstance(items, list) or not 1 <= len(items) <= 256:
        raise Problem("一个场景可保存 1 到 256 个部件。")
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise Problem("场景部件无效。")
        for key in ("id", "asset", "version"):
            if not isinstance(item.get(key), str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", item[key]):
                raise Problem("场景部件或来源标识无效。")
        if item["id"] in seen:
            raise Problem("场景部件 ID 重复。")
        seen.add(item["id"])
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
