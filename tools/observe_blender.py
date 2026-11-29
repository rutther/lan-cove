"""Run inside a trusted, saved .blend with --disable-autoexec. Never saves the scene."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy


def fingerprint(path):
    try:
        with path.open("rb") as f:
            return {"sha256":hashlib.file_digest(f,"sha256").hexdigest(),"bytes":path.stat().st_size}
    except OSError as exc:return {"missing":True,"reason":type(exc).__name__}


def describe(item,kind):
    packed=getattr(item,"packed_file",None)
    if packed:
        data=packed.data
        return {"name":item.name,"kind":kind,"storage":"packed","bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    path=Path(bpy.path.abspath(item.filepath,library=getattr(item,"parent",None) or getattr(item,"library",None))).resolve()
    return {"name":item.name,"kind":kind,"path":str(path),"storage":"external",**fingerprint(path)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("output",type=Path);parser.add_argument("--frames",nargs="+",type=int,default=[1])
    parser.add_argument("--objects",nargs="*",default=[])
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    src=Path(bpy.data.filepath).resolve(strict=True)
    inputs=[describe(l,"library") for l in bpy.data.libraries]
    inputs.extend(describe(i,"texture") for i in bpy.data.images if i.filepath or i.packed_file)
    actions=[{"name":a.name,"range":list(a.frame_range),"users":a.users} for a in bpy.data.actions]
    scene=bpy.context.scene;frames=[]
    for frame in args.frames:
        scene.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        poses={}
        for name in args.objects:
            obj=scene.objects.get(name)
            if obj:poses[name]=[list(row) for row in obj.evaluated_get(graph).matrix_world]
        frames.append({"frame":frame,"objects":poses})
    result={"host":"Blender "+bpy.app.version_string,"project":{"path":str(src),**fingerprint(src)},"inputs":inputs,
            "units":scene.unit_settings.system,"actions":actions,"frames":frames,"coverage":"已保存工程登记外链、图片与动作及所选帧求值。追加件来源、嵌套链上下级和未执行的渲染分支须查构建记录。"}
    with args.output.open("x",encoding="utf8") as f:json.dump(result,f,ensure_ascii=False,indent=2)
    if any(i.get("missing") for i in inputs):raise RuntimeError("缺少登记的输入，详见回执")


if __name__=="__main__":main()

