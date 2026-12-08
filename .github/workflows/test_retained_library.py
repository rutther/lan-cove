"""Exercise the published uninstaller, then verify that the new desktop reopens the same library."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import qa_registered_upgrade as qa


def exercise(args, evidence):
    qa.require(os.environ.get("GITHUB_ACTIONS") == "true" and
               os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
               "This registration test requires a clean GitHub-hosted Windows runner")
    qa.insist_on_disposable_guest()
    old = "1.8.1"
    evidence["old_setup_sha256"] = qa.checked(args.old_setup, qa.RELEASES[old][0])
    evidence["candidate_sha256"] = qa.checked(args.candidate, args.sha256)
    exe = qa.INSTALL / "AssetTeam.exe"
    library = Path(tempfile.mkdtemp(prefix="lancove-reinstall-")) / "Original Library"

    subprocess.run([str(args.old_setup.resolve()), "/S"], check=True, timeout=180)
    qa.require(qa.registration() == (qa.INSTALL, old) and qa.product_state(old) == 5,
               "The original MSI was not installed")
    qa.HOME.mkdir(exist_ok=True)
    (qa.HOME / "disable-update-check").touch()
    subprocess.run([str(exe), "media-examples", "--data-dir", str(library)], check=True, timeout=90)
    before = qa.inventory(library)
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", 0))
        port = endpoint.getsockname()[1]
    settings = qa.HOME / "desktop.json"
    settings.write_text(json.dumps({"root": str(library), "port": port, "shared": False,
        "bind": "127.0.0.1", "lan_browse": False, "library_id": before["identity"][0],
        "instance_id": before["identity"][1]}), encoding="utf-8")
    subprocess.Popen([str(exe), "desktop", "--background"])
    qa.ready(port, library, old)
    qa.stop_fixture(port, library, old, exe)
    evidence["old_desktop"] = {"version": old, "identity": before["identity"],
        "assets": len(before["ids"]["assets"]), "file_rows": len(before["files"])}

    uninstaller = qa.INSTALL / "卸载 览库.exe"
    qa.require(uninstaller.is_file(), "Original registered uninstaller is missing")
    subprocess.run([str(uninstaller), "/S"], check=True, timeout=180)
    deadline = time.monotonic() + 150
    while qa.product_state(old) != -1 or exe.exists() or qa.registration() is not None:
        qa.require(time.monotonic() < deadline, "Uninstall did not remove the old MSI, executable and registration")
        time.sleep(.4)
    qa.require(qa.inventory(library) == before, "Uninstall changed library contents")
    remembered = json.loads(settings.read_text(encoding="utf-8"))
    qa.require(Path(remembered["root"]).samefile(library), "Uninstall lost the selected library")
    evidence["uninstalled"] = {"msi_state": qa.product_state(old), "registered": False,
        "program_file_present": exe.exists(), "library_and_originals_preserved": True}

    subprocess.run([str(args.candidate.resolve()), "/S"], check=True, timeout=180)
    qa.require(qa.registration() == (qa.INSTALL, qa.TARGET) and qa.product_state(qa.TARGET) == 5
               and qa.product_state(old) == -1, "New clean installation is not registered correctly")
    subprocess.Popen([str(exe), "desktop", "--background"])
    info = qa.ready(port, library, qa.TARGET)
    qa.require(qa.inventory(library) == before, "Reinstallation changed the library or original files")
    evidence["new_desktop"] = {"version": info["version"], "root": info["root"],
        "msi_state": qa.product_state(qa.TARGET), "identity": before["identity"],
        "automatically_reopened": True, "files_and_versions_verified": True}
    qa.stop_fixture(port, library, qa.TARGET, exe)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-setup", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    evidence = {"old": "1.8.1", "target": qa.TARGET, "passed": False}
    try:
        exercise(args, evidence)
        evidence["passed"] = True
    except Exception as error:
        evidence["error"] = str(error)
        raise
    finally:
        args.evidence.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
