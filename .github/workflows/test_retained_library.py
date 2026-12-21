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


def installed_windows(exe):
    import psutil
    import win32gui
    import win32process
    path = os.path.normcase(str(exe))
    installed = [p for p in psutil.process_iter(["exe"]) if p.info["exe"] and
                 os.path.normcase(p.info["exe"]) == path]
    owners = {p.pid: "launcher" for p in installed}
    qa.require(owners, "No installed desktop process found")
    for process in installed:
        try:
            for child in process.children(recursive=True):
                if child.name().casefold() == "lancovesettings.exe":
                    owners[child.pid] = "native settings"
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    windows = []

    def inspect(hwnd, unused):
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        if pid in owners and win32gui.IsWindowVisible(hwnd):
            windows.append({"handle": hwnd, "pid": pid, "owner": owners[pid],
                            "class": win32gui.GetClassName(hwnd), "title": win32gui.GetWindowText(hwnd)})
        return True

    win32gui.EnumWindows(inspect, None)
    return windows


def reject_chooser(exe):
    windows = installed_windows(exe)
    qa.require(not any(w["owner"] == "native settings" or w["class"] in ("#32770", "TkTopLevel") for w in windows),
               f"Unexpected foreground dialog during automatic startup: {windows}")
    return windows


def verify_history_rows(profile, fixtures):
    """Check persisted identities separately from the installed Windows interface."""
    import assetlibrary
    from assetlibrary import known_libraries
    qa.require(assetlibrary.__version__ == qa.TARGET and not assetlibrary.DEVELOPMENT_CHECKOUT,
               "History verification must use the candidate wheel")
    recorded = {row["instance_id"]: row for row in known_libraries.entries(profile)}
    for path, snapshot in fixtures.items():
        lib_id, instance_id = snapshot["identity"]
        row = recorded[instance_id]
        qa.require(row["library_id"] == lib_id and Path(row["root"]).resolve() == path,
                   "Retained history points at a different library")


def open_installed_settings(exe):
    qa.require(qa.interactive_station(), "Installed native settings verification needs a visible Windows desktop")
    # Raise the registered background tray's settings without restarting
    # the listener that already passed the startup test.
    subprocess.run([str(exe), "desktop"], check=True, timeout=25)
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        windows = [w for w in installed_windows(exe) if w["owner"] == "native settings"]
        if len(windows) == 1:
            return windows[0]
        time.sleep(.25)
    raise RuntimeError("The installed candidate did not show its native Windows settings")


def verify_native_history(workspace, window, current, destination, fixtures, name):
    from assetlibrary.local_catalogs import catalog_key
    case = {"pid": window["pid"], "current": str(current), "destination": str(destination),
            "browse": "browse-" + catalog_key(str(destination)), "target_id": fixtures[destination]["identity"][1]}
    case["records"] = []
    for path, snapshot in fixtures.items():
        instance_id = snapshot["identity"][1]
        action = "browse-" + catalog_key(str(path)) if path.is_dir() else "locate-" + instance_id
        case["records"].append({"root": str(path), "instance_id": instance_id, "action": action})
    fixture_file = workspace / f"{name}-fixture.json"
    evidence_file = workspace / f"{name}-native.json"
    fixture_file.write_text(json.dumps(case), encoding="utf-8")
    command = ["powershell", "-NoProfile", "-NonInteractive", "-STA", "-File",
               str(Path(__file__).with_name("read_windows_library_list.ps1")),
               "-WindowHandle", str(window["handle"]), "-Fixture", str(fixture_file), "-Evidence", str(evidence_file)]
    result = subprocess.run(command, capture_output=True, timeout=65)
    qa.require(result.returncode == 0, "Installed settings automation failed:\n" +
               result.stderr.decode(errors="replace") + result.stdout.decode(errors="replace"))
    report = json.loads(evidence_file.read_text(encoding="utf-8"))
    qa.require(report["records"] == case["records"] and report["browse_control"] == case["browse"],
               "The installed settings returned different retained library rows")
    return report


def check_browsed_folder(exe, path, instance):
    import psutil
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        pids = {p.pid for p in psutil.process_iter(["exe"]) if p.info["exe"] and Path(p.info["exe"]) == exe}
        for conn in psutil.net_connections(kind="tcp4"):
            if conn.pid not in pids or conn.status != psutil.CONN_LISTEN or conn.laddr.ip != "127.0.0.1":
                continue
            try:
                if qa.library_info(conn.laddr.port, path, qa.TARGET)["instance_id"] == instance:
                    return conn.laddr.port
            except (OSError, KeyError, RuntimeError, ValueError):
                pass
        time.sleep(.25)
    raise RuntimeError(f"Browsing did not open a loopback listener for {path}")


def active_listener(profile, root, identity):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            config = json.loads((profile / "desktop.json").read_text(encoding="utf-8"))
            if (Path(config["root"]) == root and config["instance_id"] == identity[1] and
                    config["library_id"] == identity[0]):
                live = qa.library_info(config["port"], root, qa.TARGET)
                if live["instance_id"] == identity[1]:
                    return config["port"]
        except (OSError, KeyError, RuntimeError, ValueError):
            pass
        time.sleep(.25)
    raise RuntimeError(f"The selected library did not become active: {root}")


def exercise(args, evidence):
    qa.require(os.environ.get("GITHUB_ACTIONS") == "true" and
               os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
               "This registration test requires a clean GitHub-hosted Windows runner")
    qa.insist_on_disposable_guest()
    old = args.old
    old_digest = args.sha256 if old == qa.TARGET else qa.RELEASES[old][0]
    evidence["old_setup_sha256"] = qa.checked(args.old_setup, old_digest)
    evidence["candidate_sha256"] = qa.checked(args.candidate, args.sha256)
    workspace = Path(tempfile.mkdtemp(prefix="lancove-reinstall-")).resolve()
    custom = workspace / "览库 程序目录" if args.custom_install else None
    old_install = custom or qa.INSTALL
    exe = old_install / "AssetTeam.exe"
    library = workspace / "Original Library"

    qa.run_setup(args.old_setup, custom)
    qa.require(qa.registration() == (old_install, old) and qa.product_state(old) == 5,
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
    if old not in ("1.8.5", "1.8.6", "1.8.7", "1.8.9", "1.8.10", qa.TARGET):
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
    evidence["old_desktop"] = {"version": old, "install_path": str(old_install), "last_explicit_root": opened["root"], "saved_port": saved["port"], "identity": before["identity"],
        "assets": len(before["ids"]["assets"]), "file_rows": len(before["files"])}

    uninstaller = old_install / "卸载 览库.exe"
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
    qa.run_setup(args.candidate)
    qa.require(qa.registration() == (qa.INSTALL, qa.TARGET) and qa.product_state(qa.TARGET) == 5
               and (old == qa.TARGET or qa.product_state(old) == -1), "New clean installation is not registered correctly")
    exe = qa.INSTALL / "AssetTeam.exe"
    subprocess.Popen([str(exe), "desktop", "--background"])
    info = qa.ready(port, library, qa.TARGET)
    qa.require(qa.inventory(library) == before, "Reinstallation changed the library or original files")
    evidence["retained_storage"] = qa.verify_retained_storage(port, before)
    evidence["new_desktop"] = {"version": info["version"], "install_path": str(qa.INSTALL), "root": info["root"],
        "msi_state": qa.product_state(qa.TARGET), "identity": before["identity"],
        "automatically_reopened": True, "files_and_versions_verified": True}
    evidence["new_desktop"]["unexpected_windows"] = reject_chooser(exe)
    if others:
        qa.require(not offline.exists(), "Offline path was recreated")
        fixtures = {library: before, **others}
        verify_history_rows(qa.HOME, fixtures)
        window = open_installed_settings(exe)
        secondary = next(path for path in others if path != offline)
        evidence["library_list"] = verify_native_history(workspace, window, library, secondary, fixtures, "disconnected")
        check_browsed_folder(exe, secondary, others[secondary]["identity"][1])
        active_listener(qa.HOME, library, before["identity"])
        qa.require(qa.inventory(secondary) == others[secondary], "Switching to the retained library changed its files")
        qa.require(not offline.exists(), "Viewing the offline entry recreated its directory")
        away.rename(offline)
        evidence["library_reconnected"] = verify_native_history(workspace, window, library, offline, fixtures, "reconnected")
        check_browsed_folder(exe, offline, others[offline]["identity"][1])
        active_port = active_listener(qa.HOME, library, before["identity"])
        qa.require(qa.inventory(offline) == others[offline], "Reconnecting the previously offline library changed its files")
        qa.stop_fixture(active_port, library, qa.TARGET, exe)
        evidence["reconnected_and_verified"] = True
    else:
        qa.stop_fixture(port, library, qa.TARGET, exe)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", choices=(*qa.RELEASES, qa.TARGET), required=True)
    parser.add_argument("--old-setup", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--custom-install", action="store_true", help="Install the old version in a Unicode directory containing spaces")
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
