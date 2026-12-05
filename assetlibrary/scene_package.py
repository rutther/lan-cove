"""Build a portable scene, retaining pinned model files and their original placements."""
import base64
import json
import re
import tempfile
import zipfile

from . import access_keys
from .handoff import member_allowed
from .library import Problem, lookup


def plan(lib, db, version, actor, access):
    source = lookup(db, "versions", version)
    asset = lookup(db, "assets", source["asset"])
    media = db.execute("SELECT kind,deleted FROM media WHERE asset=?", (asset["id"],)).fetchone()
    if media["kind"] != "scene" or (media["deleted"] and actor["role"] != "lead"):
        raise Problem("找不到此场景。", 404)
    member_allowed(db, version, actor)
    files = []
    for row in db.execute("SELECT * FROM files WHERE version=? ORDER BY ordinal", (version,)):
        name = row["name"]
        if any(part in ("",".","..") for part in name.split("/")) or "\\" in name or ":" in name:
            raise Problem("场景含无法打包的文件名。", 409)
        path = lib.path(row["digest"])
        if not path.is_file():
            raise Problem("此版本的附件不齐全，无法下载完整场景。", 409)
        files.append((name, path))
    if not files or files[0][0] != "scene.json":
        raise Problem("场景清单不存在。", 409)
    manifest = json.loads(files[0][1].read_bytes())
    refs, models = {}, {}
    for item in manifest["instances"]:
        key = (item["asset"], item["version"], item["ordinal"])
        if key not in refs:
            row = db.execute("""SELECT f.digest,m.deleted FROM files f JOIN versions v ON v.id=f.version
                              JOIN media m ON m.asset=v.asset WHERE v.asset=? AND v.id=? AND f.ordinal=?""", key).fetchone()
            if not row:
                raise Problem("缺少引用的模型版本，无法下载完整场景。", 409)
            if access:
                access_keys.allowed_asset(db, access, key[0])
            member_allowed(db,key[1],actor)
            if row["deleted"] and actor["role"] != "lead":
                raise Problem("部分模型不可访问，无法下载完整场景。", 403)
            digest = row["digest"]
            path = lib.path(digest)
            if not path.is_file():
                raise Problem("缺少引用的模型文件，无法下载完整场景。", 409)
            models[digest] = path
            refs[key] = "models/"+digest+".glb"
        item["file"] = refs[key]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", asset["name"])[:100].strip(". ") or "场景"
    return dict(name=f"{name} V{source['num']}", files=files, models=models, manifest=manifest)


def archive(package, ui):
    bundle = tempfile.TemporaryFile()
    try:
        with zipfile.ZipFile(bundle,"w",allowZip64=True) as output:
            for name,path in package["files"]:
                output.write(path,"source/"+name)
            for digest,path in package["models"].items():
                output.write(path,"models/"+digest+".glb")
            manifest = json.dumps(package["manifest"], ensure_ascii=False).encode()
            output.writestr("scene-package.json", manifest)
            viewer = (ui/"scene-offline.html").read_text(encoding="utf8")
            module = (ui/"scene-view.js").read_text(encoding="utf8").replace(
                '"./vendor/scene-three.min.js"', '"scene-three"')
            module = module.replace('import {createSceneView} from "./scene-viewport.js";',
                                    (ui/"scene-viewport.js").read_text(encoding="utf8"))
            offline_manifest = dict(package["manifest"])
            surface_file = offline_manifest.get("surfaceFile")
            if isinstance(surface_file, str) and re.fullmatch(r"lancove-surfaces(?:-[a-zA-Z0-9_-]{1,80})?\.json", surface_file):
                path = dict(package["files"]).get(surface_file)
                if not path:
                    raise Problem("场景的地面与贴花附件缺失。", 409)
                surfaces = json.loads(path.read_bytes())
                offline_manifest["ground"] = surfaces.get("ground")
                offline_manifest["instances"] = [dict(i, decals=surfaces.get("marks", {}).get(i["id"], []))
                                                 for i in offline_manifest["instances"]]
            for token,data in (("__THREE__", (ui/"vendor/scene-three.min.js").read_bytes()),
                               ("__SCENE__",json.dumps(offline_manifest, ensure_ascii=False).encode())):
                viewer = viewer.replace(token, base64.b64encode(data).decode("ascii"))
            output.writestr("打开场景.html",viewer.replace("/* VIEW_MODULE */",module),zipfile.ZIP_DEFLATED)
            output.write(ui/"vendor/scene-three.LICENSE","licenses/scene-three.LICENSE")
        bundle.seek(0)
        return bundle
    except BaseException:
        bundle.close()
        raise
