"""Browser latency from text entry to an actionable result on a 10k isolated catalog."""
import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def seed(path):
    from assetlibrary import catalog
    from assetlibrary.library import Library,now
    lib=Library(path)
    with lib.connect(write=True) as db:
        for i in range(10000):
            key=f"bench-{i}";name=f"机械零件 {i//2:05d}"
            db.execute("INSERT INTO assets VALUES(?,?,?,?,?,?)",(key,name,"模型","fixture","",now()))
            db.execute("INSERT INTO media VALUES(?,NULL,'model',1,NULL,?)",(key,now()))
            catalog.reindex(db,key)


def run(args):
    from playwright.sync_api import sync_playwright,expect
    from urllib.request import urlopen
    import socket
    with TemporaryDirectory(dir=args.output.parent) as tmp:
        subprocess.run([args.server_python,__file__,"--seed",tmp],check=True)
        with socket.socket() as s:
            s.bind(("127.0.0.1",0));port=s.getsockname()[1]
        server=subprocess.Popen([args.server_python,"-m","assetlibrary.cli","serve","--no-browser","--data-dir",tmp,"--port",str(port)],cwd=ROOT)
        try:
            base=f"http://127.0.0.1:{port}"
            for _ in range(150):
                try:
                    with urlopen(base+"/api/v2/info",timeout=1):break
                except OSError:time.sleep(.1)
            with sync_playwright() as pw:
                b=pw.chromium.launch(executable_path=args.chrome)
                page=b.new_page()
                page.add_init_script("sessionStorage.setItem('asset-team.catalog-view','grid')")
                page.goto(base)
                expect(page.locator("#result-count")).to_have_text("10000 件素材",timeout=12000)
                elapsed=[]
                for i in range(101):
                    query=f"机械零件 {(i*317)%5000:05d}"
                    start=time.perf_counter()
                    page.locator("#search").fill(query)
                    card=page.locator(".gallery a").filter(has_text=query).first
                    card.wait_for(state="visible")
                    card.click(trial=True,timeout=6000)
                    elapsed.append(round((time.perf_counter()-start)*1000,1))
                b.close()
            report={"device":platform.platform(),"volume":args.output.resolve().drive,"catalog_rows":10000,
                    "name_duplicates":2,"concurrent_users":1,"mode":"grid","cold_query_ms":elapsed[0],
                    "warm_runs":100,"warm_p95_ms":sorted(elapsed[1:])[94],"warm_ms":elapsed[1:]}
            args.output.write_text(json.dumps(report,indent=2),"utf8")
            print(report["warm_p95_ms"])
        finally:
            server.terminate();server.wait(timeout=15)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--seed",type=Path);p.add_argument("--server-python");p.add_argument("--chrome")
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.seed:seed(a.seed)
    else:run(a)

