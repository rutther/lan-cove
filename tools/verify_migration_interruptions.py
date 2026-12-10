"""Stop isolated migration workers at durable checkpoints; resume through ordinary service logic."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary import maintenance
from assetlibrary.backup import restore
from assetlibrary.library import Library


def worker(path,key,point):
    lib=Library(path)
    ordinary=maintenance.set_stage
    def stage(lib,key,state,name,result=None):
        ordinary(lib,key,state,name,result)
        if name==point:os._exit(74)
    maintenance.set_stage=stage
    original=Path.rename
    def rename(self,target):
        result=original(self,target)
        if point=="switched" and self.name==".asset-library-"+key:os._exit(74)
        return result
    Path.rename=rename
    maintenance.execute(lib,key,home=lib.root.parent / "profile")


def run(backup,out):
    cases={}
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        for stage in ("copying","copied","restored","switching","switched"):
            home=Path(tmp)/stage;home.mkdir()
            lib=Library(restore(backup,home/"source"));dest=home/"target"
            with lib.connect(write=True) as db:
                job=maintenance.preflight(lib,db,{"type":"migrate","target":str(dest.resolve())},"lead")
            key=job["id"]
            from assetlibrary.production import create_work
            with lib.connect(write=True) as db:
                proj=db.execute("SELECT project_id FROM works LIMIT 1").fetchone()[0]
                late=create_work(db,{"project_id":proj,"name":"预检后写入"})
                db.execute("UPDATE maintenance_jobs SET state='running' WHERE id=?",(key,))
            crash=subprocess.run([sys.executable,__file__,"--worker",str(lib.root),key,stage])
            assert crash.returncode==74,(stage,crash.returncode)
            maintenance.execute(lib,key,home=lib.root.parent / "profile")
            with lib.connect() as db:
                record=maintenance.describe(db,key)
                assert record["state"]=="committed",(stage,record)
                assert db.execute("SELECT retired FROM write_barrier").fetchone()[0]
            with Library(dest).connect() as db:
                assert db.execute("SELECT name FROM works WHERE id=?",(late["id"],)).fetchone()[0]=="预检后写入"
                assert not db.execute("SELECT 1 FROM write_barrier").fetchone()
            cases[stage]=record["result"]
    out.write_text(json.dumps(cases,ensure_ascii=False,indent=2),"utf8")
    print("Recovered",len(cases),"migration checkpoints")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--worker",nargs=3);p.add_argument("--backup",type=Path);p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.worker:worker(*a.worker)
    else:run(a.backup,a.output)

