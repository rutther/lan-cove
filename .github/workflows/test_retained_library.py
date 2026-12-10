"""Exercise the published uninstaller, then verify that the new desktop reopens the same library."""
import argparse
import json
import os
from pathlib import Path
import socket
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import closing
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import qa_registered_upgrade as qa


def age_profile(home, days=400):
    """Simulate an extended uninstall interval without changing the runner clock."""
    delta = days * 86400 * 1_000_000_000
    database = home / "library-history.sqlite3"
    changed_rows = 0
    if database.is_file():
        with closing(sqlite3.connect(database)) as db:
            def timestamps():
                return dict(db.execute("SELECT key, last_used_ns FROM libraries"))
            before = timestamps()
            # 0 is a never-opened entry; 1 is the importer’s unknown-time sentinel.
            qa.require(all(t in (0, 1) or t > delta + 1 for t in before.values()), "Invalid fixture timestamp")
            changed_rows = db.execute("UPDATE libraries SET last_used_ns = last_used_ns - ? WHERE last_used_ns > 1",
                                      (delta,)).rowcount
            db.commit()
            qa.require(timestamps() == {k: t - delta if t > 1 else t for k, t in before.items()},
                       "Aging changed the original order or dropped history entries")
    paths = [home / "desktop.json", home / "last-update.json", *home.glob("library-*.json"),
             *home.glob("update-*.json"), *(home / "known-libraries").glob("*.json"),
             *(home / "updates").glob("*/checkpoint.json"), *(home / "updates").glob("*/desktop.json")]
    changed_files = []
    for path in paths:
        if path.is_file():
            ts = path.stat()
            os.utime(path, ns=(ts.st_atime_ns - delta, ts.st_mtime_ns - delta))
            qa.require(path.stat().st_mtime_ns == ts.st_mtime_ns - delta, "Legacy file age mismatch")
            changed_files.append(str(path.relative_to(home)))
    return {"shift_ns": delta, "catalog_rows_shifted": changed_rows, "legacy_files_shifted": changed_files}


def open_explicitly(exe, library, port, version):
    subprocess.Popen([str(exe), "serve", "--data-dir", str(library), "--port", str(port), "--no-browser"])
    info = qa.ready(port, library, version)
    qa.stop_fixture(port, library, version, exe)
    return info


def establish_legacy_selection(exe, library, port, version):
    # Before 1.8.5 the desktop resolves its default directory on first launch
    # and writes its canonical location to desktop.json. After this first open
    # remove the fixture's junction so falling back to the default cannot pass.
    bootstrap = qa.HOME / "Library"
    qa.require(not os.path.lexists(bootstrap), "Legacy bootstrap directory already exists")
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                    "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path $env:QA_LINK -Target $env:QA_TARGET | Out-Null"],
                   env={**os.environ, "QA_LINK": str(bootstrap), "QA_TARGET": str(library)},
                   check=True, timeout=30)
    qa.require(bootstrap.lstat().st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT
               and bootstrap.samefile(library), "Unexpected bootstrap location")
    subprocess.Popen([str(exe), "desktop", "--background"])
    qa.ready(port, library, version)
    qa.stop_fixture(port, library, version, exe)
    record = json.loads((qa.HOME / "desktop.json").read_text(encoding="utf-8"))
    qa.require(Path(record["root"]) == library, "The legacy desktop did not save the nondefault library path")
    bootstrap.rmdir()  # Removes only the verified junction, retaining its target library.
    qa.require(library.is_dir() and not os.path.lexists(bootstrap), "Bootstrap junction was not detached")


def reject_chooser(exe):
    import psutil
    import win32gui
    import win32process
    owners = {p.pid for p in psutil.process_iter(["exe"]) if p.info["exe"] and
              os.path.normcase(p.info["exe"]) == os.path.normcase(str(exe))}
    qa.require(owners, "No installed desktop process found")
    windows = []
    def inspect(hwnd, unused):
        if win32gui.IsWindowVisible(hwnd) and win32process.GetWindowThreadProcessId(hwnd)[1] in owners:
            windows.append((win32gui.GetClassName(hwnd), win32gui.GetWindowText(hwnd)))
        return True
    win32gui.EnumWindows(inspect, None)
    # Background startup must not demand input from a native or Tk picker.
    qa.require(not any(kind in ("#32770", "TkTopLevel") for kind, title in windows),
               f"Unexpected foreground dialog during automatic startup: {windows}")
    return windows


def verify_visible_history(profile, primary, others):
    """Render the exact release wheel's settings page with the installed client's retained profile."""
    import tkinter as tk
    from tkinter import ttk
    import assetlibrary
    from assetlibrary import desktop, known_libraries
    from assetlibrary.desktop_library_dialogs import LibraryList
    qa.require(assetlibrary.__version__ == qa.TARGET and not assetlibrary.DEVELOPMENT_CHECKOUT,
               "History verification must use the candidate wheel")
    recorded = {row["instance_id"]: row for row in known_libraries.entries(profile)}
    for path, snapshot in others.items():
        lib_id, instance_id = snapshot["identity"]
        row = recorded[instance_id]
        qa.require(row["library_id"] == lib_id and Path(row["root"]).resolve() == path,
                   "Retained history points at a different library")
    rendered = []
    services = []
    from assetlibrary.desktop_service import DesktopService
    def service_factory(*args, **kwargs):
        service = DesktopService(*args, **kwargs)
        services.append(service)
        return service
    def descendants(w):
        for c in w.winfo_children():
            yield c
            yield from descendants(c)
    def observe(win):
        try:
            win.update()
            win.deiconify()
            win.update()
            lists = [w for w in descendants(win) if isinstance(w, LibraryList) and w.winfo_ismapped()]
            qa.require(len(lists) == 1, "The library settings list is not visible")
            rendered.extend(str(w.cget("text")) for w in descendants(lists[0]) if isinstance(w, ttk.Label))
            visible = {os.path.normcase(os.path.normpath(t)) for t in rendered}
            for path in others:
                qa.require(os.path.normcase(str(path)) in visible, f"Missing visible history path: {path}")
        finally:
            for service in services:
                service.close()
            for callback in win.tk.splitlist(win.tk.call("after", "info")):
                win.after_cancel(callback)
            win.destroy()
    with (patch.object(tk.Tk, "mainloop", observe), patch.object(desktop, "DesktopService", service_factory),
          patch.object(desktop.webbrowser, "open", return_value=True)):
        desktop.run(background=True)
    return {"visible_labels": rendered, "current": str(primary),
            "records": [{"root": recorded[s["identity"][1]]["root"], "identity": list(s["identity"])}
                        for s in others.values()]}


def exercise(args, evidence):
    qa.require(os.environ.get("GITHUB_ACTIONS") == "true" and
               os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
               "This registration test requires a clean GitHub-hosted Windows runner")
    qa.insist_on_disposable_guest()
    old = args.old
    old_digest = args.sha256 if old == qa.TARGET else qa.RELEASES[old][0]
    evidence["old_setup_sha256"] = qa.checked(args.old_setup, old_digest)
    evidence["candidate_sha256"] = qa.checked(args.candidate, args.sha256)
    exe = qa.INSTALL / "AssetTeam.exe"
    workspace = Path(tempfile.mkdtemp(prefix="lancove-reinstall-")).resolve()
    library = workspace / "Original Library"

    subprocess.run([str(args.old_setup.resolve()), "/S"], check=True, timeout=180)
    qa.require(qa.registration() == (qa.INSTALL, old) and qa.product_state(old) == 5,
               "The original MSI was not installed")
    qa.HOME.mkdir(exist_ok=True)
    (qa.HOME / "disable-update-check").touch()
    subprocess.run([str(exe), "media-examples", "--data-dir", str(library)], check=True, timeout=90)
    before = qa.inventory(library)
    # A standalone serve may use any port; desktop startup without an explicit
    # per-library desktop preference uses 8786. Verify it is free on this guest.
    port = 8786
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", port))
    if old != qa.TARGET:
        establish_legacy_selection(exe, library, port, old)
    others = {}
    offline = workspace / "Offline Library"
    away = workspace / "Disconnected Drive"
    if old != "1.8.1":
        for other in (workspace / "Secondary Library", offline):
            subprocess.run([str(exe), "media-examples", "--data-dir", str(other)], check=True, timeout=90)
            with socket.socket() as endpoint:
                endpoint.bind(("127.0.0.1", 0))
                other_port = endpoint.getsockname()[1]
            open_explicitly(exe, other, other_port, old)
            others[other] = qa.inventory(other)
        qa.require(len({tuple(s["identity"]) for s in [before, *others.values()]}) == 3,
                   "Three independently created fixture libraries are required")
        offline.rename(away)
    settings = qa.HOME / "desktop.json"
    opened = open_explicitly(exe, library, port, old)
    qa.require(opened["instance_id"] == before["identity"][1], "Explicit last open resolved to the wrong instance")
    subprocess.Popen([str(exe), "desktop", "--background"])
    qa.ready(port, library, old)
    before = qa.register_storage_fixture(port, library, before)
    qa.stop_fixture(port, library, old, exe)
    saved = json.loads(settings.read_text(encoding="utf-8"))
    qa.require(Path(saved["root"]).samefile(library) and saved["port"] == port
               and [saved["library_id"], saved["instance_id"]] == before["identity"],
               "Running installed desktop did not save the original library and port")
    evidence["old_desktop"] = {"version": old, "last_explicit_root": opened["root"], "saved_port": saved["port"], "identity": before["identity"],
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

    evidence["simulated_elapsed_days"] = 400
    evidence["history_aging"] = age_profile(qa.HOME)
    subprocess.run([str(args.candidate.resolve()), "/S"], check=True, timeout=180)
    qa.require(qa.registration() == (qa.INSTALL, qa.TARGET) and qa.product_state(qa.TARGET) == 5
               and (old == qa.TARGET or qa.product_state(old) == -1), "New clean installation is not registered correctly")
    subprocess.Popen([str(exe), "desktop", "--background"])
    info = qa.ready(port, library, qa.TARGET)
    qa.require(qa.inventory(library) == before, "Reinstallation changed the library or original files")
    evidence["retained_storage"] = qa.verify_retained_storage(port, before)
    evidence["new_desktop"] = {"version": info["version"], "root": info["root"],
        "msi_state": qa.product_state(qa.TARGET), "identity": before["identity"],
        "automatically_reopened": True, "files_and_versions_verified": True}
    evidence["new_desktop"]["unexpected_windows"] = reject_chooser(exe)
    qa.stop_fixture(port, library, qa.TARGET, exe)
    if others:
        qa.require(not offline.exists(), "Offline path was recreated")
        evidence["library_list"] = verify_visible_history(qa.HOME, library, others)
        qa.require(not offline.exists(), "Viewing the offline entry recreated its directory")
        away.rename(offline)
        for other, snapshot in others.items():
            subprocess.Popen([str(exe), "serve", "--data-dir", str(other), "--port", str(port), "--no-browser"])
            qa.ready(port, other, qa.TARGET)
            qa.require(qa.inventory(other) == snapshot, "Original files or identity changed: " + str(other))
            qa.stop_fixture(port, other, qa.TARGET, exe)
        evidence["reconnected_and_verified"] = len(others)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", choices=("1.8.1","1.8.4",qa.TARGET), required=True)
    parser.add_argument("--old-setup", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    evidence = {"old": args.old, "target": qa.TARGET, "passed": False}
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
