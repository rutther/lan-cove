"""Upload real production samples through HTTP, restart the isolated server, verify complete files."""
import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import HTTPError,URLError
from urllib.request import Request,urlopen
from contextlib import contextmanager

BLOCK=8*1024*1024
ROOT=Path(__file__).resolve().parents[1]


def digest(path):
    with path.open("rb") as f:
        h=hashlib.sha256()
        while chunk:=f.read(BLOCK):h.update(chunk)
        return h.hexdigest()


class Trial:
    def __init__(self,home,exe=None):
        self.home=home;self.exe=exe
        with socket.socket() as s:
            s.bind(("127.0.0.1",0));self.port=s.getsockname()[1]
        self.base=f"http://127.0.0.1:{self.port}"
        self.proc=None

    def start(self):
        command=[str(self.exe)] if self.exe else [sys.executable,"-m","assetlibrary.cli"]
        self.proc=subprocess.Popen(command+["serve","--data-dir",str(self.home/"library"),"--no-browser","--port",str(self.port)],
                                   cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(180):
            try:self.req("GET","/api/v2/info");return
            except URLError:time.sleep(.1)
        raise RuntimeError("隔离服务启动失败")

    def stop(self):
        if self.proc:
            self.proc.kill();self.proc.wait(timeout=15);self.proc=None

    def req(self,method,path,data=None,headers=None):
        h={"X-Library-Request":"1",**(headers or {})}
        if data is not None and not isinstance(data,bytes):
            h["Content-Type"]="application/json";data=json.dumps(data).encode()
        try:
            with urlopen(Request(self.base+path,method=method,data=data,headers=h),timeout=600) as r:return json.load(r)
        except HTTPError as exc:
            raise RuntimeError((exc.code,exc.read()[:1000])) from exc

    def ingest(self,paths,kind,restart=False):
        files=[{"name":name,"size":p.stat().st_size,"sha256":digest(p)} for name,p in paths]
        job=self.req("POST","/api/v2/imports",{"name":paths[0][1].stem,"kind":kind,"source_mode":"managed","files":files})
        route="/api/v2/imports/"+job["id"]
        for idx,(_,path) in enumerate(paths):
            with path.open("rb") as stream:
                offset=0
                while chunk:=stream.read(BLOCK):
                    url=route+f"/files/{idx}/chunks/{offset}";h={"X-Chunk-SHA256":hashlib.sha256(chunk).hexdigest()}
                    got=self.req("PUT",url,chunk,h)["offset"]
                    assert got==offset+len(chunk)
                    if restart and offset==0:
                        self.stop();self.start()
                        assert self.req("GET",route)["files"][idx]["offset"]==got
                        assert self.req("PUT",url,chunk,h)["offset"]==got
                    offset=got
        done=self.req("POST",route+"/commit",{})
        assert self.req("POST",route+"/commit",{})["version_id"]==done["version_id"]
        result=self.req("GET","/api/v1/assets/"+done["asset_id"])["versions"][0]
        for f,expected in zip(result["files"],files,strict=True):
            assert f["name"]==expected["name"] and f["size"]==expected["size"] and digest(Path(f["path"]))==expected["sha256"]
        print(len(files),sum(f["size"] for f in files),done["version_id"],flush=True)
        return {"files":files,"asset_id":done["asset_id"],"version_id":done["version_id"],"restart":restart}


def main():
    p=argparse.ArgumentParser();p.add_argument("home",type=Path);p.add_argument("--exe",type=Path)
    a=p.parse_args();a.home=a.home.resolve();a.home.mkdir(parents=True,exist_ok=False)
    trial=Trial(a.home,a.exe);start=time.monotonic()
    try:
        trial.start()
        dst=a.home/"托管原件";dst.mkdir()
        trial.req("POST","/api/v2/roots",{"purpose":"managed","path":str(dst),"name":"原件盘"})
        base=ROOT.parent
        sources=[base/"paperclip-replica/delivery/replica-0-180.mp4",base/"3d-video-a/tokamak-study/V002/交付/托卡马克-V002-可编辑工程.zip"]
        samples=[]
        for path,kind in zip(sources,["video","other"]):
            samples.append(trial.ingest([(path.name,path)],kind,restart=True))
        paths=[]
        for i in range(129):
            name=f"层级/{i%3}/部件{i}.txt";path=a.home/"inputs"/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(str(i),encoding="utf8");paths.append((name,path))
        samples.append(trial.ingest(paths,"other"))
        (a.home/"receipt.json").write_text(json.dumps({"samples":samples,"seconds":time.monotonic()-start},ensure_ascii=False,indent=2),encoding="utf8")
    finally:trial.stop()


if __name__=="__main__":main()

