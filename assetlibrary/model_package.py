"""Package a local Blender result for the existing transactional scene importer."""
import hashlib
import json
import math
import re
import struct
import tempfile
import zipfile
from pathlib import Path

from . import scene_import, scenes
from .modeling import digest


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def inspect_glb(path):
    with path.open("rb") as stream:
        header = stream.read(20)
        if len(header) != 20:
            raise ValueError("GLB 不完整。")
        magic, ver, size, n, kind = struct.unpack("<4sIII4s", header)
        if (magic != b"glTF" or ver != 2 or size != path.stat().st_size or
                kind != b"JSON" or n > size-20 or n > 32*1024**2):
            raise ValueError("GLB 格式或大小无效。")
        doc = json.loads(stream.read(n))
        if any("uri" in item for key in ("images", "buffers") for item in doc.get(key, [])):
            raise ValueError("模型仍然依赖外部文件。")
        count = 0
        for mesh in doc.get("meshes", []):
            for prim in mesh["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                attr = prim["attributes"]["POSITION"]
                bounds = doc["accessors"][attr]
                if not all(math.isfinite(x) for key in ("min","max") for x in bounds[key]):
                    raise ValueError("模型存在非有限坐标。")
                count += doc["accessors"][prim.get("indices", attr)]["count"] // 3
        if not count:
            raise ValueError("GLB 缺少三角网格。")
        stream.seek(0)
        return digest(stream), count


def publish(directory):
    draft = json.loads((directory / "draft.json").read_text("utf8"))
    group = draft["group"]
    if not isinstance(group, str) or not scene_import.valid_name(group):
        raise ValueError("请为本次建模填写有效的组名。")
    models, paths, counts, metadata, files = {}, {}, {}, {}, {}
    for slug, title in draft["models"].items():
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,47}", slug) or not scene_import.valid_name(title):
            raise ValueError("无效的模型标识或名称。")
        filename = slug + ".glb"
        path = directory / filename
        sha, counts[slug] = inspect_glb(path)
        source = hashlib.sha256(encode([group, draft["title"], slug])).hexdigest()[:32]
        key = scene_import.model_key(source, sha[:32], 0)
        models[slug] = dict(asset=source, version=sha[:32], ordinal=0, file="models/"+sha+".glb")
        files[sha] = path
        paths[key] = [group, "设备部件"]
        metadata[key] = dict(name=title, filename=filename)

    instances = []
    for obj in draft["instances"]:
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", obj["id"]) or not scene_import.valid_name(obj["name"]):
            raise ValueError("实例名称或标识无效。")
        for xyz in (obj["position"], obj["rotation"]):
            if len(xyz) != 3 or not all(type(v) in (int, float) and abs(v) <= 1e9 for v in xyz):
                raise ValueError("无效的部件位置或旋转。")
        instances.append({k:v for k,v in obj.items() if k != "part"} | models[obj["part"]])
    if len({i["id"] for i in instances}) != len(instances):
        raise ValueError("重复的实例标识。")
    scene = {"format":"asset-team.scene/1", "instances":instances, "assemblies":draft["assemblies"]}
    scenes.validate_assemblies(scene)
    manifest = scene | dict(sceneName=draft["title"], modelAssets=metadata,
                            storageGroups=dict(scene=[group, "装配场景"], assets=paths))
    plain = scene | dict(instances=[{k:v for k,v in row.items() if k!="file"} for row in instances])
    if len(encode(plain)) > 1024**2:
        raise ValueError("场景清单超过 1 MiB。")
    (directory/"scene.json").write_bytes(encode(plain))
    (directory/"依据与估算.txt").write_text(draft["notes"], encoding="utf8")
    package = directory / "scene.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("scene-package.json", encode(manifest))
        for filename in ("assembly.blend","scene.json","依据与估算.txt","cover.png"):
            archive.write(directory/filename, "source/"+filename)
        for sha, file in files.items():
            archive.write(file, "models/"+sha+".glb")
    plan = dict(sceneIndices=[0],extraModelKeys=[],assetDestination={"mode":"original"},
                sceneDestination={"mode":"original"})
    with tempfile.TemporaryDirectory(dir=directory) as staging, package.open("rb") as stream:
        scene_import.Batch(staging, plan).read(stream, package.name)
        stream.seek(0)
        receipt = dict(archive=digest(stream), plan=plan, modelTriangles=counts, instances=len(instances),
                       totalTriangles=sum(counts[i["part"]] for i in draft["instances"]))
    (directory / "delivery.json").write_bytes(encode(receipt))
    return receipt
