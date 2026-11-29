"""Install media examples only when explicitly requested for an empty library."""
import sys
from pathlib import Path

from . import catalog
from .library import Problem


def media_examples(lib, local_media=None):
    base=Path(__file__).parent/"demo"
    with lib.connect(write=True) as db:
        if db.execute("SELECT 1 FROM assets UNION ALL SELECT 1 FROM folders LIMIT 1").fetchone():
            raise Problem("示例只可加入空库。",409)
        def folder(name,parent=None):
            return catalog.create_folder(db,{"name":name,"parent":parent})["id"]
        equipment=folder("工业设备")
        line=folder("输送线",equipment)
        models=folder("机械部件",line)
        drawings=folder("图纸与图像",line)
        media=folder("演示素材")
        pages=folder("网页与工具",media)
        def record(name,kind,group,tags,description,files,prior=None):
            def rows(paths):
                result=[]
                for path in paths:
                    f=path if isinstance(path,Path) else base/path
                    with f.open("rb") as src:
                        digest,size=lib.store(src)
                    result.append({"name":f.name,"digest":digest,"size":size,"source":None if getattr(sys,"frozen",False) else str(f.resolve())})
                return result
            values={"name":name,"kind":kind,"folder":group,"tags":tags,"description":description,"note":"首个版本"}
            key=catalog.create(lib,db,values,rows(prior or files))
            if prior:
                catalog.make_version(lib,db,key,rows(files),"滚筒改为 16 根")
            return key
        record("输送段素材说明","text",media,["输送线","说明"],"配合结构图和动作片段的文字说明。",["roller-notes.md"])
        record("双音提示音","audio",media,["声音"],"两个音符组成的一秒提示音。",["signal.wav"])
        record("线速度换算","html",pages,["输送线","工具"],"输入米每秒，换算为米每分钟。",["speed.html"])
        record("输送段结构网页","site",pages,["输送线","交互"],"含 HTML、样式、脚本与结构图的静态网站。",["conveyor-site.zip"])
        if local_media and local_media.is_dir():
            water=folder("水厂扩产")
            source=local_media/"water-project"
            files=[source/n for n in ("conveyor-v1.glb","bottle-v1.glb","buffer-motion.mjs","conveyor-v1.blend")]
            if all(f.is_file() for f in files):
                record("积放输送机","model",water,["输送线","水厂"],"整机、瓶体和出口挡杆配合，演示生产线中瓶子的积放与放行。挡杆对应模型内的 Stop_Pivot 节点。",[*files,local_media/"assembly.jpg"])
            record("瓶流挡停与放行","video",water,["水厂","动作"],"出口机构的动作片段。",[local_media/"outfeed.mp4",local_media/"held.jpg"])
            record("出口挡杆近景","image",water,["水厂","细节"],"输送线出口的挡停机构。",[local_media/"gate.jpg"])
        record("输送动作演示","video",media,["输送线","动作"],"箱体在固定的输送机架上通过。",["roller-motion.mp4","roller-motion.png"])
        record("光电传感器","model",models,["检测","设备"],"带安装支架和接线口的三维模型。",["sensor.glb","sensor.png"])
        record("气动执行器","model",models,["气动","设备"],"可旋转查看活塞杆、缸筒和端盖。",["cylinder.glb","cylinder.png"])
        record("执行器外形图","image",drawings,["气动","外形"],"执行器的独立渲染图。",["cylinder.png"])
        record("输送线俯视图","drawing",drawings,["输送线","图纸"],"九根滚筒及两侧支承的二维俯视图。",["roller-plan.svg"])
        record("滚筒输送机","model",models,["输送线","设备"],"两版输送段，均可旋转模型、查看滚筒间距。",["conveyor-2.glb","conveyor-2.png"],["conveyor-1.glb","conveyor-1.png"])
