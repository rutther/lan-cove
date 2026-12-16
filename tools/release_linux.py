"""Build an offline Python server bundle from the release wheel and locked runtime."""
import argparse
import hashlib
import json
import runpy
import importlib.metadata as metadata
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ("flask", "werkzeug", "jinja2", "markupsafe", "itsdangerous", "blinker", "click", "waitress")


def build(out):
    wheel, = out.glob("asset_team-*-py3-none-any.whl")
    version = Version(wheel.name.split("-")[1]).base_version
    label = f"lancove-{version}-linux"
    locked = dict(x.strip().lower().split("==") for x in (ROOT/"tools/build-windows.lock").read_text().splitlines() if x.strip())
    archive = out/(label+".tar.gz")
    with tempfile.TemporaryDirectory() as scratch:
        app = Path(scratch)/label
        lib = app/"lib"
        lib.mkdir(parents=True)
        with zipfile.ZipFile(wheel) as z:
            z.extractall(lib)
        for name in RUNTIME:
            dist = metadata.distribution(name)
            if dist.version != locked[name]:
                raise ValueError(f"Build requires {name}=={locked[name]}")
            for entry in dist.files or []:
                # Keep package data, licenses and metadata; exclude generated scripts
                # and native accelerators. MarkupSafe ships a Python implementation.
                if ".." in entry.parts or entry.is_absolute() or "__pycache__" in entry.parts:
                    continue
                if entry.suffix.lower() in {".pyc", ".dll", ".exe", ".pyd", ".so"} or entry.name == "RECORD":
                    continue
                target = lib/entry
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(dist.locate_file(entry), target)
        (app/"asset-team").write_bytes(b'#!/bin/sh\nset -eu\nbase=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\nexec python3 -I "$base/start.py" "$@"\n')
        (app/"start.py").write_text(
            "import sys\nfrom pathlib import Path\n"
            "if sys.version_info < (3, 10):\n    sys.exit('LAN-COVE requires Python 3.10 or later.')\n"
            "base = Path(__file__).resolve().parent\n"
            "active = base / '.lancove-updates' / 'current'\n"
            "if active.is_dir():\n"
            "    import runpy\n"
            "    sys._lancove_launcher = str(base / 'start.py')\n"
            "    runpy.run_path(str(active.resolve() / 'start.py'), run_name='__main__')\n"
            "    raise SystemExit(0)\n"
            "sys.path.insert(0, str(base / 'lib'))\n"
            "from assetlibrary.cli import main\nraise SystemExit(main())\n",encoding="utf-8")
        shutil.copyfile(ROOT/"LICENSE",app/"LICENSE")
        shutil.copyfile(ROOT/"docs/release/linux.md",app/"README.md")
        def permissions(member):
            member.uid = member.gid = 0
            member.uname = member.gname = ""
            member.mode = 0o755 if member.isdir() or member.name == label+"/asset-team" else 0o644
            return member
        with tarfile.open(archive, "w:gz", compresslevel=6) as tar:
            tar.add(app, arcname=label, filter=permissions)
    stamp = runpy.run_path(str(ROOT/"assetlibrary"/"_build.py"))
    if stamp["COMMIT"]:
        names = [f"LanCove-{version}-Windows-x64-Setup.exe", archive.name]
        manifest = dict(format="lancove.build/1", version=version, revision=stamp["REVISION"],
                        build=stamp["BUILD"], commit=stamp["COMMIT"],
                        packages={name: hashlib.sha256((out/name).read_bytes()).hexdigest() for name in names})
        (out/"lancove-build.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode("ascii"))
    sums = [hashlib.sha256(p.read_bytes()).hexdigest()+"  "+p.name for p in sorted(out.iterdir())
            if p.is_file() and p.name != "SHA256SUMS.txt"]
    (out/"SHA256SUMS.txt").write_bytes(("\n".join(sums)+"\n").encode("ascii"))
    return archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("release_directory", type=Path)
    print(build(parser.parse_args().release_directory.resolve()))
