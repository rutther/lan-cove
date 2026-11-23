from pathlib import Path

from .library import Problem
from .library import lookup
from . import team
from datetime import date, timedelta


def examples(lib):
    demo = Path(__file__).parent/"demo"
    items = [
        ("滚筒输送机", "滚筒、侧梁和支架组成的输送段。两版的滚筒间距不同。", ["conveyor-1","conveyor-2"]),
        ("光电传感器", "带安装支架、光学窗口和接线口的教学模型。", ["sensor"]),
        ("气动执行器", "双拉杆端盖、缸筒和活塞杆的外形示意。", ["cylinder"]),
    ]
    with lib.connect(write=True) as db:
        if any(db.execute(f"SELECT 1 FROM {t} LIMIT 1").fetchone() for t in ("assets","jobs","projects")) or db.execute("SELECT COUNT(*) FROM members").fetchone()[0]>1:
            raise Problem("示例只能装入空库。",409)
        lead=lookup(db,"members","lead")
        project=team.named(db,"projects",{"name":"输送线演示","brief":"教学短片与设备网页的示例项目。"})
        maker=team.named(db,"members",{"name":"周晴"})
        review=team.named(db,"members",{"name":"林川"})
        people={x:lookup(db,"members",x) for x in (maker,review)}
        def task(title,place,brief,days,assigned=True,kind="镜头",scope="internal",priority="normal"):
            return team.new_job(db,{"project":project,"title":title,"brief":brief,"place":place,"kind":kind,"scope":scope,
                "priority":priority,"due":(date.today()+timedelta(days=days)).isoformat(),
                "owner":maker if assigned else None,"reviewer":review if assigned else None},lead)
        def reuse(job,version):
            team.submit(db,lookup(db,"jobs",job),version,people[maker],existing=True)
        for name, desc, slugs in items:
            key = lib.add_asset(db,{"name":name,"category":"模型","owner":"示例项目","description":desc})
            versions=[]
            for i,slug in enumerate(slugs):
                with (demo/(slug+".glb")).open("rb") as src, (demo/(slug+".png")).open("rb") as pic:
                    ver=lib.add_version(db,key,{"rights":"public","note":("16 根滚筒，缩小间距。" if i else "首版外形模型。")},
                                        slug+".glb",lib.store(src),lib.store(pic)[0])
                if slug!="cylinder":
                    lib.review(db,ver,{"status":"approved","reviewer":"示例项目"})
                versions.append(ver)
            if len(versions)>1:
                job=task("输送机全景模型","第 01 集 / 镜头 06","全景需要看清滚筒和两侧支承。",0)
                reuse(job,versions[0])
                team.decide(lib,db,job,{"rev":2,"decision":"approve","note":"全景轮廓和支承可辨。"},people[review])
                team.deliver(lib,db,job,{"rev":3,"note":"已交镜头制作。"},people[maker])
                lib.add_use(db,{"project":"输送线演示","place":"设备展示页","scope":"public","version":versions[1],"asset":key,"kind":"网页"})
            elif slugs[0]=="cylinder":
                job=task("气动执行器外形模型","第 02 集 / 镜头 03","核对端盖、拉杆和活塞杆的辨识度。",1,priority="high")
                team.submit(db,lookup(db,"jobs",job),versions[0],people[maker])
            else:
                job=task("传感器窗口特写","第 01 集 / 镜头 09","近景要看清两个光学窗口。",2)
                reuse(job,versions[0])
                team.decide(lib,db,job,{"rev":2,"decision":"return","note":"请补一张能同时看清两个窗口的正面预览。"},people[review])
        task("导向支架安装图","设备维护页","补充装配方向，供网页排版使用。",4,False,"网页")
