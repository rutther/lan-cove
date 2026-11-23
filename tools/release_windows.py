"""Build the wheel, Windows portable ZIP, source ZIP and their checksums."""
import argparse
import hashlib
import importlib.metadata as metadata
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary import __version__

def call(*args):
    subprocess.run([sys.executable,"-m",*map(str,args)],cwd=ROOT,check=True)

def files(path):
    return sorted(f for f in path.rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.suffix!=".pyc")

def make_release(out):
    out.mkdir(parents=True,exist_ok=True)
    build=ROOT/"build"/"windows"
    build.mkdir(parents=True,exist_ok=True)
    call("build","--wheel","--no-isolation","--outdir",out)
    call("PyInstaller","--noconfirm","--clean","--onefile","--windowed","--noupx","--name","AssetTeam",
         "--paths",ROOT,"--collect-data","assetlibrary","--icon",ROOT/"tools"/"icon.ico",
         "--distpath",build/"app","--workpath",build/"cache","--specpath",build,ROOT/"tools"/"portable.py")
    staging=build/"staging"
    staging.mkdir(exist_ok=True)
    shutil.copy2(build/"app"/"AssetTeam.exe",staging/"AssetTeam.exe")
    shutil.copy2(ROOT/"README.md",staging/"使用说明.md")
    shutil.copy2(ROOT/"LICENSE",staging/"LICENSE")
    notices=staging/"third-party-licenses"
    notices.mkdir(exist_ok=True)
    for source_license in (ROOT/"tools"/"licenses").glob("*.txt"):
        shutil.copy2(source_license,notices/source_license.name)
    pybase=Path(sys.base_prefix)
    shutil.copy2(pybase/"LICENSE.txt",notices/"CPython-LICENSE.txt")
    for file in (pybase/"tcl").glob("*/license.terms"):
        shutil.copy2(file,notices/(file.parent.name+"-license.txt"))
    for name in ("Flask","Werkzeug","Jinja2","MarkupSafe","itsdangerous","click","blinker","colorama","waitress","pyinstaller"):
        dist=metadata.distribution(name)
        lic=[f for f in dist.files or [] if "license" in f.name.lower() or "copying" in f.name.lower()]
        if not lic:raise RuntimeError("Missing license for "+name)
        for idx,f in enumerate(lic):
            shutil.copy2(dist.locate_file(f),notices/(name+"-"+str(idx)+"-"+f.name))
    binary=out/("asset-team-"+__version__+"-windows-x64.zip")
    with zipfile.ZipFile(binary,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in files(staging):z.write(f,f.relative_to(staging))
    source=out/("asset-team-"+__version__+"-source.zip")
    entries=[ROOT/x for x in ("LICENSE","README.md","pyproject.toml",".gitignore")]
    for d in ("assetlibrary","tools","tests"):entries.extend(files(ROOT/d))
    with zipfile.ZipFile(source,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(entries):z.write(f,"asset-team-"+__version__+"/"+f.relative_to(ROOT).as_posix())
    wheels=list(out.glob("asset_team-"+__version__+"-*.whl"))
    summary="".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n" for f in sorted([source,binary,*wheels]))
    (out/"SHA256SUMS.txt").write_text(summary,encoding="ascii")
    print(summary)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=ROOT/"dist")
    make_release(p.parse_args().out.resolve())
