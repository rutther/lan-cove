"""Build the wheel, Windows portable ZIP, source ZIP and their checksums."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from assetlibrary import __version__, BUILD, REVISION
from assetlibrary.agent_discovery import agent_discovery
from assetlibrary.contract import contract
from assetlibrary import modeling
from packaging.version import Version

def call(*args):
    subprocess.run([sys.executable,"-m",*map(str,args)],cwd=ROOT,check=True)

def files(path):
    return sorted(f for f in path.rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.suffix!=".pyc")

def build_native_settings(out):
    source = ROOT / "tools" / "windows-settings"
    framework = Path(os.environ["SystemRoot"]) / "Microsoft.NET" / "Framework64" / "v4.0.30319"
    output = out / "LanCoveSettings.exe"
    out.mkdir(parents=True, exist_ok=True)
    references = [framework / "WPF" / f"{name}.dll"
                  for name in ("PresentationFramework", "PresentationCore", "WindowsBase", "UIAutomationTypes", "UIAutomationProvider")]
    references += [framework / "System.Xaml.dll", framework / "System.Web.Extensions.dll"]
    subprocess.run([framework / "csc.exe", "/nologo", "/target:winexe", "/platform:x64", "/optimize+",
                    "/codepage:65001", f"/out:{output}", f"/win32icon:{ROOT / 'tools' / 'icon.ico'}",
                    *(f"/reference:{dll}" for dll in references),
                    f"/resource:{source / 'Theme.xaml'},Theme.xaml",
                    f"/resource:{ROOT / 'assetlibrary' / 'static' / 'window-mark.png'},Icon.png",
                    *sorted(source.glob("*.cs"))], check=True)
    return output

def make_release(out, msi_python=None, makensis=None, model_zip=None):
    component_args = []
    if model_zip is not None:
        if not (msi_python and makensis):
            raise ValueError("The offline component requires the Windows Setup toolchain")
        model_zip = model_zip.resolve(strict=True)
        with model_zip.open("rb") as source:
            if modeling.digest(source) != modeling.PACKAGE:
                raise ValueError("Unexpected Blender package digest")
        component_args = [f"/DMODEL_ZIP={model_zip}", f"/DMODEL_VERSION={modeling.VERSION}",
                          f"/DMODEL_COMPONENT={modeling.COMPONENT}"]
    out.mkdir(parents=True,exist_ok=True)
    build=ROOT/"build"/"windows"
    build.mkdir(parents=True,exist_ok=True)
    settings = build_native_settings(build / "bundle-settings")
    call("build","--wheel","--no-isolation","--outdir",out)
    call("PyInstaller","--noconfirm","--clean","--onefile","--windowed","--noupx","--name","AssetTeam",
         "--paths",ROOT,"--collect-data","assetlibrary",
         "--add-data",str(ROOT/"assetlibrary/model_tools/worker.py")+os.pathsep+"assetlibrary/model_tools",
         "--add-binary",str(settings)+os.pathsep+"assetlibrary/static",
         "--add-data",str(ROOT/"assetlibrary/catalogui/manual/agent-client-v1.py")+os.pathsep+"assetlibrary/catalogui/manual",
         "--icon",ROOT/"tools"/"icon.ico",
         "--distpath",build/"app","--workpath",build/"cache","--specpath",build,ROOT/"tools"/"portable.py")
    staging=build/"staging"
    staging.mkdir(exist_ok=True)
    shutil.copy2(build/"app"/"AssetTeam.exe",staging/"AssetTeam.exe")
    shutil.copy2(ROOT/"docs/release/usage.md",staging/"使用说明.md")
    shutil.copy2(ROOT/"docs/release/1.1/迁移与回退.md",staging/"storage-and-recovery.md")
    shutil.copy2(ROOT/"LICENSE",staging/"LICENSE")
    notices=staging/"third-party-licenses"
    notices.mkdir(exist_ok=True)
    shutil.copy2(ROOT/"assetlibrary"/"catalogui"/"vendor"/"lucide-LICENSE.txt",notices/"lucide-LICENSE.txt")
    for source_license in (ROOT/"tools"/"licenses").glob("*.txt"):
        shutil.copy2(source_license,notices/source_license.name)
    shutil.copy2(ROOT/"assetlibrary"/"catalogui"/"vendor"/"model-viewer.LICENSE",notices/"model-viewer-LICENSE.txt")
    shutil.copy2(ROOT/"assetlibrary"/"catalogui"/"vendor"/"scene-three.LICENSE",notices/"three-LICENSE.txt")
    shutil.copy2(ROOT/"assetlibrary"/"catalogui"/"vendor"/"client-zip.LICENSE",notices/"client-zip-LICENSE.txt")
    pybase=Path(sys.base_prefix)
    shutil.copy2(pybase/"LICENSE.txt",notices/"CPython-LICENSE.txt")
    for file in (pybase/"tcl").glob("*/license.terms"):
        shutil.copy2(file,notices/(file.parent.name+"-license.txt"))
    for name in ("Flask","Werkzeug","Jinja2","MarkupSafe","itsdangerous","click","blinker","colorama","waitress","pyinstaller","pywin32"):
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
    entries.extend(files(ROOT/"docs"/"release"))
    entries.extend(files(ROOT/"docs"/"images"))
    for name in ("资产库-版本分类与AI接口.md", "界面与标识设计.md", "三维场景.md",
                 "scene-assemblies-a1.md", "scene-rendering-a2.md", "modeling-a4-a7.md"):
        product=ROOT/"docs"/"product"/name
        if product.is_file():entries.append(product)
    # Include the browser migration adapter and its v1 reader; project-specific media stay local.
    legacy=ROOT/"demo"
    if (legacy/"launch.js").is_file():
        for name in ("index.html","review-01.html","offline.html","launch.js","browser-v1.html","data.js","library.js","library.css","library-data.js","library-store.js"):
            entries.append(legacy/name)
        entries.extend(files(legacy/"vendor"))
    with zipfile.ZipFile(source,"w",zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for f in sorted(entries):z.write(f,"asset-team-"+__version__+"/"+f.relative_to(ROOT).as_posix())
    wheels=[f for f in out.glob("asset_team-*-py3-none-any.whl")
            if Version(f.name.split("-")[1]).base_version == __version__]
    if len(wheels) != 1:
        raise ValueError("Use a clean output directory with exactly one matching wheel")
    frontend=out/("asset-team-"+__version__+"-web.zip")
    ui=ROOT/"assetlibrary"/"catalogui"
    with zipfile.ZipFile(frontend,"w",zipfile.ZIP_DEFLATED) as bundle:
        for folder,prefix in [(ui,"library-ui"),(ROOT/"assetlibrary"/"static","static")]:
            for f in files(folder):
                bundle.write(f,prefix+"/"+f.relative_to(folder).as_posix())
        for dest in ("index.html","library/index.html"):
            bundle.write(ui/"index.html",dest)
        bundle.write(ui/"manual"/"llms.txt","llms.txt")
        bundle.writestr("agent.json",json.dumps(agent_discovery(),ensure_ascii=False))
        bundle.writestr("api/v1/openapi.json",json.dumps(contract(),ensure_ascii=False))
        bundle.write(ui/"works.html","works/index.html")
        bundle.write(ROOT/"LICENSE","LICENSE")
    installers=[]
    if msi_python:
        installer=out/("asset-team-"+__version__+"-windows-x64.msi")
        subprocess.run([msi_python, str(ROOT/"tools"/"build_msi.py"), str(staging), str(installer), __version__,
                        "--makensis", str(makensis or "makensis")], check=True)
        installers.append(installer)
        if makensis:
            setup = out / f"LanCove-{__version__}-Windows-x64-Setup.exe"
            subprocess.run([makensis, "/V2", "/INPUTCHARSET", "UTF8", f"/DVERSION={__version__}", f"/DBUILD={BUILD}", f"/DREVISION={REVISION}",
                            f"/DMSI={installer}", f"/DSETUP={setup}", *component_args,
                            str(ROOT / "tools" / "setup.nsi")], check=True)
            installers.append(setup)
    summary="".join(hashlib.sha256(f.read_bytes()).hexdigest()+"  "+f.name+"\n" for f in sorted([source,binary,frontend,*wheels,*installers]))
    (out/"SHA256SUMS.txt").write_text(summary,encoding="ascii")
    print(summary)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=ROOT/"dist")
    p.add_argument("--msi-python", help="Windows build Python with msilib (3.10–3.12)")
    p.add_argument("--makensis", help="Path to NSIS 3 makensis.exe to build the Windows setup wizard")
    p.add_argument("--model-zip", type=Path, help="Include a verified optional offline Blender component in Setup")
    args=p.parse_args()
    if args.makensis and not args.msi_python:
        p.error("--makensis requires --msi-python")
    make_release(args.out.resolve(),args.msi_python,args.makensis,args.model_zip)
