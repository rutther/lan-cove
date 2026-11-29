"""Regenerate the original bitmap, sound, video and web-folder examples (development only)."""
import io
import math
import struct
import subprocess
import wave
import zipfile
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw

DEST = Path(__file__).resolve().parents[1]/"assetlibrary"/"demo"


def conveyor(t):
    im=Image.new("RGB",(640,360),"#d8e3d9")
    d=ImageDraw.Draw(im)
    d.polygon([(0,227),(640,204),(640,360),(0,360)],fill="#b6c9b8")
    for x in (107,511):
        d.polygon([(x,197),(x+15,197),(x+15,287),(x,287)],fill="#506e65")
    for n in range(9):
        x=76+n*56
        d.ellipse([x,171,x+46,217],fill="#f0f2dd",outline="#405b54",width=3)
        ang=t*math.pi*2
        d.line([x+23,194,x+23+15*math.cos(ang),194+15*math.sin(ang)],fill="#6a8576",width=3)
    d.rounded_rectangle([58,204,586,225],radius=4,fill="#3b5c52")
    x=72+int(388*t/3)
    d.rounded_rectangle([x,111,x+87,173],radius=3,fill="#c58046",outline="#784c2e",width=2)
    d.rectangle([x+40,112,x+48,128],fill="#ebc99b")
    return im


def make():
    conveyor(1.5).save(DEST/"roller-motion.png")
    exe=imageio_ffmpeg.get_ffmpeg_exe()
    args=[exe,"-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","640x360","-framerate","24","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-movflags","+faststart",str(DEST/"roller-motion.mp4")]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for frame in range(72):
            proc.stdin.write(conveyor(frame/24).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError("Video encoding failed")
    with wave.open(str(DEST/"signal.wav"),"wb") as wav:
        wav.setparams((1,2,22050,0,"NONE","not compressed"))
        samples=bytearray()
        for n in range(22050):
            time=n/22050
            start=0 if time<.45 else .5
            delta=time-start
            env=max(0,min(1,delta/.02,(.28-delta)/.06))
            samples.extend(struct.pack("<h",int(4800*env*math.sin(2*math.pi*(523.25 if start==0 else 659.25)*time))))
        wav.writeframes(samples)
    html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>输送段结构</title><link rel="stylesheet" href="layout.css"><main><h1>输送段结构</h1><img src="parts/plan.svg" alt="输送段俯视图"><button type="button">查看结构说明</button><p id="answer" hidden>九根滚筒平行排列在两条侧梁之间。</p></main><script src="action.js"></script></html>'
    with zipfile.ZipFile(DEST/"conveyor-site.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("site/index.html",html)
        z.writestr("site/layout.css","*{box-sizing:border-box}body{margin:0;background:#eaf0ef;font:16px system-ui;color:#214959}main{padding:4% 7%}h1{font-size:clamp(22px,5vw,36px);margin:0}img{display:block;width:95%;max-height:50vh;object-fit:contain}button{border:0;border-radius:4px;background:#275969;color:white;padding:8px 16px;font:inherit}")
        z.writestr("site/action.js",'document.querySelector("button").onclick=()=>{document.getElementById("answer").hidden=false}')
        z.write(DEST/"roller-plan.svg","site/parts/plan.svg")

if __name__=="__main__":
    make()
