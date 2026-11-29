"""Observe a published web snapshot using an isolated browser. Write evidence after playback."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import unquote,urlsplit
from urllib.request import Request,urlopen

from playwright.sync_api import sync_playwright


def run(url,sid,output,selector,time_input,times,chrome,post):
    def api(path,data=None):
        body=json.dumps(data).encode() if data is not None else None
        with urlopen(Request(url+path,data=body,headers={"Content-Type":"application/json","X-Library-Request":"1",
                     "Idempotency-Key":"web-"+sid+"-"+hashlib.sha256(body or b"").hexdigest()[:24]})) as res:return json.load(res)
    snap=api("/api/v2/snapshots/"+sid);manifest=snap["manifest"]
    prefix="/api/v2/view/"+sid+"/"
    observed={};states=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=chrome,args=["--enable-unsafe-swiftshader"])
        page=browser.new_page()
        responses=[];page.on("response",lambda r:responses.append(r))
        page.goto(url+"/works/#"+snap["work_id"]+"/"+sid)
        frame=page.frame_locator(".stage")
        state=frame.locator(selector)
        state.wait_for(state="visible")
        for t in times:
            frame.locator(time_input).evaluate("(e,t)=>{e.value=t;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));}",str(t))
            page.wait_for_timeout(250)
            states.append({"requested_time":t,"dataset":state.evaluate("e=>({...e.dataset})"),
                           "media_time":frame.locator("audio,video").first.evaluate("e=>e.currentTime") if frame.locator("audio,video").count() else None})
        for r in responses:
            path=unquote(urlsplit(r.url).path)
            if path.startswith(prefix) and r.ok:
                try:observed[path[len(prefix):]]=hashlib.sha256(r.body()).hexdigest()
                except Exception:continue
        browser.close()
    items=[{"version_id":f["version_id"],"part_key":f["part_key"],"role":f["role"],"sha256":f["sha256"]}
           for f in manifest["files"] if observed.get(f["mount"])==f["sha256"]]
    payload={"work_id":snap["work_id"],"snapshot_id":sid,"shot_id":manifest["shots"][0]["shot_id"],"evidence":"observed",
             "coverage":"当前镜头在所列时刻的 HTTP 响应中可核对的完整文件。分段响应和未执行的分支另列。","members":items,
             "unverified":[f["mount"] for f in manifest["files"] if observed.get(f["mount"])!=f["sha256"]],
             "states":states,"selector":selector}
    if post:payload["receipt"]=api("/api/v2/receipts",payload)
    output.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf8")
    print(len(items),"observed;",states)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("url");parser.add_argument("snapshot");parser.add_argument("output",type=Path)
    parser.add_argument("--selector",required=True);parser.add_argument("--time-input",required=True)
    parser.add_argument("--times",nargs="+",type=float,required=True)
    parser.add_argument("--chrome",default=os.environ.get("CHROME_BIN"));parser.add_argument("--post",action="store_true")
    a=parser.parse_args();run(a.url.rstrip("/"),a.snapshot,a.output,a.selector,a.time_input,a.times,a.chrome,a.post)

