"""Check the complete release directory against both its manifest and the Setup used by Windows QA."""
import argparse
import hashlib
import json
import os
import runpy
from pathlib import Path
import re


def verify(folder, setup_digest):
    version = "1.8.10"
    setup = f"LanCove-{version}-Windows-x64-Setup.exe"
    expected = {setup, f"asset_team-{version}-py3-none-any.whl", f"lancove-{version}-linux.tar.gz"}
    expected.update(f"asset-team-{version}-{suffix}" for suffix in
                    ("source.zip", "web.zip", "windows-x64.zip", "windows-x64.msi"))
    expected.add("lancove-build.json")
    actual = {path.name for path in folder.iterdir()}
    if actual != expected | {"SHA256SUMS.txt"}:
        raise ValueError(f"Unexpected release directory entries: {actual ^ (expected | {'SHA256SUMS.txt'})}")
    entries = {}
    for line in (folder / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        if not match or match[2] in entries:
            raise ValueError("Malformed or duplicate SHA256SUMS entry")
        entries[match[2]] = match[1]
    if set(entries) != expected:
        raise ValueError("SHA256SUMS must name exactly the distributable files and build manifest")
    for name in sorted(expected):
        with (folder / name).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if entries[name] != digest:
            raise ValueError(f"Digest mismatch: {name}")
        print(f"{digest}  {name}")
    metadata = json.loads((folder/"lancove-build.json").read_bytes())
    stamp = runpy.run_path(str(Path(__file__).resolve().parents[2]/"assetlibrary"/"_build.py"))
    linux = f"lancove-{version}-linux.tar.gz"
    if (metadata.get("format") != "lancove.build/1" or metadata["version"] != version
            or metadata["revision"] != stamp["REVISION"] or metadata["build"] != stamp["BUILD"]
            or not re.fullmatch("[a-f0-9]{40}", metadata["commit"])
            or metadata["commit"] != os.environ.get("GITHUB_SHA", metadata["commit"])
            or metadata["packages"] != {setup:entries[setup], linux:entries[linux]}):
        raise ValueError("Build manifest does not match this revision")
    if entries[setup] != setup_digest.lower():
        raise ValueError("Setup is different from the executable used by the registered Windows tests")
    # setup.nsi stores its MSI uncompressed. The separate MSI must be the
    # same package that was exercised through the Setup executable.
    msi = folder / f"asset-team-{version}-windows-x64.msi"
    if msi.read_bytes() not in (folder / setup).read_bytes():
        raise ValueError("The separate MSI differs from the MSI embedded in Setup")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("sha256")
    args = parser.parse_args()
    verify(args.folder, args.sha256)
