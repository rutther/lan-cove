"""Exercise published Windows installations against an unpublished 1.8.11 Setup.

Run in a fresh disposable Windows guest. --verify-only never launches an installer.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import runpy
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid
import winreg
import zipfile
from contextlib import closing
from urllib.request import Request, urlopen


TARGET = "1.8.11"
RELEASES = {
    "1.8.10": ("1dc0d5d021a82a2e3b4cbe64a6f398ff897b6bb347b2235f098ab4baf9a4eaaa",
               "0d62ea1ae30bad90956d8047d560d963bdd7b8cb3462562f15660aa23f63e6b0"),
    "1.8.9": ("bb48fc02535d62361af708f5e4729fce885fcffb367df540d7a251aac51a30a8",
              "1540a0151d8ade8a4c4dd2177455a888d18fc5342a315665508b6ba5b7bb434e"),
    "1.8.7": ("1534fdf33ad57256e6269065c7c29095a6ed26ddb6165a6bf585e82769e54162",
              "68cbb4075b8bb1e0ece2923dab3914354b3339af93511a591c735218ec2cc2b2"),
    "1.8.6": ("d8f58faea52ce65bc976e7f5ed7cb200f3e67c35b32d40684eaec7d0b6122a51",
              "1cfac3468fb17c612bbeff457affec1d9181e46a7d1090e7c29d4a312bf51bc7"),
    "1.8.5": ("2a0f48850ae1945b834fd35e312fe00803b71c52791af314531a5251808cf93d",
              "13a3a80f3288659335ba591d504b4a563c9a5999870065c169ebae037359fd0a"),
    "1.8.4": ("f1ff8bcec41c9a29b782fb824daf03cff25e969ad78805e286bd7c7ad1a64bb2",
              "4e3c2df07e47efaacd32d9e8b074a93000efff956936ee5a360ba8b22b5d32d6"),
    "1.8.1": ("9342fea69c2de653743a6dc9a5fe2f7d38cd2325993a7156802ba847c1431fda",
              "9ebcf1d4c002a5d44784d5789e3619fe3815616c22c57d416b26c27d66143444"),
    "1.8.2": ("bdcc71dcbbb3a8794c6bd5568ed4082388633e6c904a93ba2821f07f4a96e49e",
              "2c253ab52bb70be92716337ad6e3744e2e90ddedff352557b1be6df137bcc58e"),
    "1.8.3": ("912f4c9bdc8782694dde79126397026cfabe4a312b0b2f1f022a6b00e066136b",
              "bbe6e9b936b392621a318bbfda3f1826fa7c3f3e47e6b9de488d0717b2b94503"),
}
REG = r"Software\AssetTeam\Installer"
SERVER_BUNDLES = {
    "1.8.10": "98de7c90557467467480d3c052518510ca849852b8fba19640f4b8379990b5d4",
    "1.8.9": "59009c2fcb7c12c9536e521c2b3d389f225fba00a3711da9471deaeef46c4f4a",
    "1.8.7": "9d8fa3db37fe6f9705cc205be9aadc12d72070cbb13d0b873a0b0f8450484d17",
    "1.8.6": "4859b9cdd18c63fad35abe20b585b71f1cd49fc2e5c96a174884e3b1d0f2ff46",
    "1.8.5": "7fd754d340a8124878ce8eb8c8bd4aaae9a883dce00de385c8aa5d73077b91b9",
    "1.8.4": "8dda354d3ed7dc0b49e5b50c6122daad180d5e6e68c00b1e9943ca706db5e40b",
    "1.8.1": "4bb59e44bdf7514d6b0ebad8d5417c98f13b7f3767edbd22ed4987375fc88383",
    "1.8.2": "5049162f75f2297f9ebc6a1d2012690f33f17856954815360e9c0b61e683331d",
    "1.8.3": "ff80b9f0ab0e012bb22c6ca976a36f6b14fe902180e663d9fc8bd4903dc59648",
}
HOME = Path(os.environ["LOCALAPPDATA"]) / "AssetTeam"
INSTALL = HOME.parent / "Programs" / "AssetTeam"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked(path, expected):
    require(re.fullmatch("[a-fA-F0-9]{64}", expected), "Invalid SHA-256")
    actual = sha(path)
    require(actual == expected.lower(), f"Digest mismatch for {path.name}: {actual}")
    return actual


def registration():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REG, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            return Path(winreg.QueryValueEx(key, "Directory")[0]), winreg.QueryValueEx(key, "Version")[0]
    except FileNotFoundError:
        return None


def product_state(version):
    revision = {"1.8.1": "-r2", "1.8.7": "-build-3", "1.8.9": "-build-18", "1.8.10": "-build-19"}.get(version, "")
    if version == TARGET:
        revision = "-build-" + str(runpy.run_path(str(Path(__file__).resolve().parents[1] / "assetlibrary" / "_build.py"))["BUILD"])
    product = uuid.uuid5(uuid.NAMESPACE_URL, "urn:asset-team:product-" + version + revision)
    return ctypes.windll.msi.MsiQueryProductStateW("{" + str(product).upper() + "}")


def insist_on_disposable_guest():
    hosted = os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted"
    sandbox = os.environ["USERNAME"].casefold() == "wdagutilityaccount"
    if not (hosted or sandbox):
        model = subprocess.check_output(["powershell", "-NoProfile", "-Command",
            "(Get-CimInstance Win32_ComputerSystem).Model"], text=True).lower()
        require(any(kind in model for kind in ("virtual machine", "vmware", "virtualbox", "kvm", "qemu")),
                "Clean disposable Windows VM or GitHub-hosted Windows runner required")
    require(not HOME.exists() and not INSTALL.exists() and registration() is None, "Existing LAN-COVE profile/installation")
    require(all(product_state(v) == -1 for v in (*RELEASES, TARGET)), "Registered LAN-COVE product found")


def run_setup(setup, location=None):
    command = [str(setup.resolve()), "/S"]
    if location is not None:
        # NSIS consumes the remainder of the raw Windows command line as the directory.
        command = subprocess.list2cmdline(command) + f" /D={location}"
    subprocess.run(command, check=True, timeout=180)


def library_info(port, root, version):
    address = f"http://127.0.0.1:{port}"
    with urlopen(address + "/api/v1/info", timeout=1) as reply:
        info = json.load(reply)
    require(Path(info["root"]).resolve() == root.resolve(), "Wrong library answered")
    require(info["version"] == version, f"Expected {version}, got {info['version']}")
    if version == "1.8.1":
        # This release exposed the instance identity on the production API only.
        with urlopen(address + "/api/v2/info", timeout=1) as reply:
            identity = json.load(reply)
        require(identity["version"] == version, "Version changed while reading library identity")
        info["instance_id"] = identity["instance_id"]
    return info


def ready(port, root, version):
    until = time.monotonic() + 90
    while True:
        try:
            return library_info(port, root, version)
        except (OSError, ValueError, KeyError, RuntimeError) as error:
            if time.monotonic() >= until:
                raise RuntimeError(f"Service at {port} did not recover {root} at {version}") from error
            time.sleep(.4)


def control_text(handle):
    # GetWindowText cannot reliably read a control owned by another process.
    text = ctypes.create_unicode_buffer(8192)
    length = ctypes.c_size_t()
    sent = ctypes.windll.user32.SendMessageTimeoutW(ctypes.c_void_p(handle), 0x000D, len(text),
        ctypes.c_void_p(ctypes.addressof(text)), 2, 1000, ctypes.byref(length))
    return text.value if sent else ""


def capture_failure():
    """Collect evidence only from this disposable guest's application."""
    import psutil
    import win32gui
    import win32process
    report = {"processes": [], "dialogs": [], "receipts": []}
    installed = registration()
    report["registered_version"] = installed[1] if installed else None
    report["target_msi_state"] = product_state(TARGET)
    for path in HOME.glob("update-*.json"):
        record = json.loads(path.read_text(encoding="utf8"))
        report["receipts"].append({k: record.get(k) for k in (
            "from", "to", "status", "launch", "identity", "checkpoint", "error")})
    for proc in psutil.process_iter(["pid", "ppid", "name", "cmdline"]):
        name = (proc.info["name"] or "").casefold()
        if name == "assetteam.exe" or name.startswith("lancove-"):
            report["processes"].append(proc.info)
    pids = {p["pid"] for p in report["processes"]}
    def window(handle, _):
        if win32process.GetWindowThreadProcessId(handle)[1] in pids:
            texts = [win32gui.GetWindowText(handle)]
            def child(h, _):
                if win32gui.GetClassName(h) == "Static":
                    texts.append(control_text(h))
                return True
            win32gui.EnumChildWindows(handle, child, None)
            report["dialogs"].append([s for s in texts if s])
        return True
    win32gui.EnumWindows(window, None)
    return report


def inventory(root):
    with closing(sqlite3.connect((root / "library.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
        require(db.execute("PRAGMA quick_check").fetchone()[0] == "ok", "Invalid database")
        identity = db.execute("SELECT library_id,instance_id FROM library_identity").fetchone()
        rows = list(db.execute("SELECT version,ordinal,digest,size FROM files ORDER BY version,ordinal"))
        keys = {t: [r[0] for r in db.execute("SELECT id FROM " + t + " ORDER BY id")]
                for t in ("folders", "assets", "versions", "works", "work_versions")}
        locations = list(db.execute("SELECT id,purpose,location,enabled FROM storage_roots ORDER BY id"))
    require(rows and keys["assets"], "No test assets")
    managed = [root / "objects"]
    originals = {}
    for location_id, purpose, path, _ in locations:
        folder = Path(path)
        marker = folder / ".asset-team-storage-id"
        require(marker.read_text(encoding="ascii") == location_id, "Registered storage identity changed")
        if purpose == "managed":
            managed.append(folder / "objects")
        if purpose == "external":
            for file in folder.iterdir():
                if file.is_file() and file != marker:
                    originals[str(file)] = sha(file)
    placements = {}
    for _, _, digest, size in rows:
        matches = [folder / digest[:2] / digest for folder in managed if (folder / digest[:2] / digest).is_file()]
        require(len(matches) == 1, "Wrong number of copies for asset " + digest)
        obj = matches[0]
        require(obj.stat().st_size == size and sha(obj) == digest, "Invalid original asset " + digest)
        placements[digest] = str(obj)
    return {"identity": list(identity), "files": rows, "ids": keys, "locations": locations,
            "placements": placements, "originals": originals}


def register_storage_fixture(port, root, original):
    """Use the installed server to register two managed roots and an external folder."""
    paths = []
    for name, purpose in (("Archive objects", "managed"), ("New uploads", "managed"), ("External originals", "external")):
        folder = root.parent / name
        folder.mkdir()
        if purpose == "external":
            (folder / "supplier-specs.txt").write_bytes(b"External original remains in this folder.")
        body = json.dumps({"path": str(folder), "purpose": purpose}).encode()
        request = Request(f"http://127.0.0.1:{port}/api/v2/roots", data=body,
                          headers={"Content-Type": "application/json", "X-Library-Request": "1"})
        with urlopen(request, timeout=15) as response:
            require(response.status == 201, "Installed version did not register " + name)
        if purpose == "managed":
            paths.append(folder / "objects")
    digests = list(dict.fromkeys(row[2] for row in original["files"]))
    require(len(digests) >= len(paths), "The fixture requires at least two different stored files")
    for digest, folder in zip(digests, paths):
        destination = folder / digest[:2] / digest
        destination.parent.mkdir(parents=True, exist_ok=True)
        (root / "objects" / digest[:2] / digest).rename(destination)
    recorded = inventory(root)
    require(len(recorded["locations"]) == 3 and len(recorded["originals"]) == 1,
            "The multiple-location fixture was not established")
    return recorded


def verify_retained_storage(port, saved):
    active, = (row for row in saved["locations"] if row[1] == "managed" and row[3] == 1)
    with urlopen(f"http://127.0.0.1:{port}/api/v2/storage/write-location", timeout=10) as response:
        write = json.load(response)
    require(write == {"root_id": active[0], "path": str(Path(active[2]) / "objects"), "online": True},
            "The running server did not restore the original default write location")
    for version, ordinal, digest, size in saved["files"]:
        with urlopen(f"http://127.0.0.1:{port}/api/v1/versions/{version}/files/{ordinal}", timeout=10) as response:
            content = response.read()
        require(len(content) == size and hashlib.sha256(content).hexdigest() == digest,
                "The running server did not stream the original bytes for " + digest)
    return {"registered_locations": len(saved["locations"]), "readable_versions": len(saved["files"]),
            "write_location_verified": True, "external_originals_verified": len(saved["originals"])}


def stop_fixture(port, root, version, exe):
    import psutil
    library_info(port, root, version)
    owners = {c.pid for c in psutil.net_connections("tcp") if c.laddr and
              c.laddr.port == port and c.status == psutil.CONN_LISTEN}
    require(len(owners) == 1 and None not in owners, "Fixture listener owner is ambiguous")
    process = psutil.Process(owners.pop())
    require(Path(process.exe()).resolve() == exe.resolve(), "Unrelated listener")
    parent = process.parent()
    if parent and Path(parent.exe()).resolve() == exe.resolve():
        process = parent
    # Only terminate the controlled fixture's one-file process tree, after
    # matching the live library path, version, port, owner and executable.
    subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], check=True, capture_output=True)


def native_lock_dialog(process):
    import win32gui
    import win32process
    result = []
    def window(handle, _):
        if (win32process.GetWindowThreadProcessId(handle)[1] != process.pid or
                win32gui.GetClassName(handle) != "#32770" or not win32gui.IsWindowVisible(handle)):
            return True
        if all(ctypes.windll.user32.GetDlgItem(ctypes.c_void_p(handle), item) for item in (2, 4)):
            texts = []
            def child(h, _):
                if win32gui.GetClassName(h) == "Static":
                    texts.append(control_text(h))
                return True
            win32gui.EnumChildWindows(handle, child, None)
            result.append((handle, " ".join(texts)))
        return True
    win32gui.EnumWindows(window, None)
    return result[0] if result else None


def interactive_station():
    user = ctypes.windll.user32
    user.GetProcessWindowStation.restype = ctypes.c_void_p
    flags = (ctypes.c_uint32 * 3)()
    length = ctypes.c_uint32()
    if not user.GetUserObjectInformationW(ctypes.c_void_p(user.GetProcessWindowStation()), 1,
            ctypes.byref(flags), ctypes.sizeof(flags), ctypes.byref(length)):
        raise ctypes.WinError()
    return bool(flags[2] & 1)


def interact(process, external, action):
    """On GUI stations exercise the native button. Service sessions return the silent exit code."""
    import win32gui
    until = time.monotonic() + 120
    dialog_deadline = None
    while time.monotonic() < until:
        dialog = native_lock_dialog(process) if process.poll() is None else None
        if dialog:
            handle, text = dialog
            if not ("assetteam.exe" in text.lower() and "pid" in text.lower()):
                if dialog_deadline is None:
                    dialog_deadline = time.monotonic() + 5
                require(time.monotonic() < dialog_deadline,
                        "Lock dialog missing executable or owner PID: " + text)
                time.sleep(.1)
                continue
            if action == "retry":
                external()
            win32gui.PostMessage(handle, 0x111, 4 if action == "retry" else 2, 0)
            return process.wait(timeout=150), {"button": action, "text": text}
        if process.poll() is not None:
            require(not interactive_station(), "A visible legacy handoff exited without showing Retry / Cancel")
            return process.returncode, {"button": "silent exit"}
        time.sleep(.2)
    raise TimeoutError("Native setup did not report lock or complete within 120 seconds")


def handoff(candidate, digest, old, root, exe, port, desktop, *, primary_stopped=False):
    """Execute the official old wheel's install worker, delivering a local candidate instead of querying public latest."""
    import assetlibrary
    from assetlibrary import updates
    require(assetlibrary.__version__ == old, "Install the matching published old wheel in the QA Python environment")
    worker = updates.Updater(HOME)
    worker.base = exe.parent
    worker.desktop = desktop
    worker.bind_library(root, "127.0.0.1", port, False, False)
    worker.release = {"name": candidate.name, "version": TARGET, "digest": digest,
                      "size": candidate.stat().st_size, "url": candidate.as_uri()}
    worker.state = "available"
    launched = []
    stopped = threading.Event()
    # Capture the real process handle without changing legacy argv, environment or constructor.
    original = updates.subprocess
    class Monitor:
        @staticmethod
        def Popen(*args, **kwargs):
            process = original.Popen(*args, **kwargs)
            launched.append(process)
            return process
    def finish():
        if not primary_stopped:
            stop_fixture(port, root, old, exe)
        stopped.set()
    worker.finish = finish
    updates.subprocess = Monitor
    try:
        worker.install(TARGET, root)
        until = time.monotonic() + 120
        while not stopped.wait(.2):
            require(worker.state != "error", "Legacy update worker: " + worker.message)
            require(time.monotonic() < until, "Legacy update handoff timed out")
    finally:
        updates.subprocess = original
    require(len(launched) == 1, "Unexpected number of installer launches")
    return launched[0], worker.receipt_path


def load_old_modules(args, work):
    names = ("assetlibrary/updates.py", "assetlibrary/update_recovery.py")
    if args.old_wheel:
        with zipfile.ZipFile(args.old_wheel) as wheel:
            expected = {name: wheel.read(name) for name in names}
    else:
        # The 1.8.1 GitHub release distributed these Python sources in its
        # server tarball. The actual registered Windows installer is used below.
        prefix = f"lancove-{args.old}-linux/lib/"
        lib = (work / "old-lib").resolve()
        expected = {}
        with tarfile.open(args.old_bundle, "r:gz") as bundle:
            for item in bundle.getmembers():
                if not item.isfile() or not item.name.startswith(prefix):
                    continue
                relative = item.name[len(prefix):]
                dest = (lib / relative).resolve()
                require(dest.is_relative_to(lib), "Unexpected archive path")
                payload = bundle.extractfile(item).read()
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(payload)
                if relative in names:
                    expected[relative] = payload
        sys.path.insert(0, str(lib))
    from assetlibrary import updates, update_recovery
    for name, module in zip(names, (updates, update_recovery)):
        require(Path(module.__file__).read_bytes() == expected[name],
                "QA Python must use the verified legacy implementation: " + name)


def run(args, evidence):
    import psutil
    insist_on_disposable_guest()
    old = args.old
    work = Path(tempfile.mkdtemp(prefix="lan-cove-upgrade-")).resolve()
    custom = work / "览库 程序目录" if args.custom_install else None
    install = custom or INSTALL
    exe = install / "AssetTeam.exe"
    load_old_modules(args, work)
    primary, other = work / "Original Library", work / "External Library"
    mainport, otherport = 18786, 18936
    for endpoint in (mainport, otherport):
        require(not any(c.laddr and c.laddr.port == endpoint for c in psutil.net_connections("tcp")),
                f"Fixture port {endpoint} already in use")
    run_setup(args.old_setup, custom)
    require(registration() == (install, old) and product_state(old) == 5, "Old MSI was not registered")
    evidence["old_msi"] = {"path": str(install), "version": old, "product_state": product_state(old)}
    HOME.mkdir(exist_ok=True)
    (HOME / "disable-update-check").touch()
    for root in (primary, other):
        subprocess.run([str(exe), "media-examples", "--data-dir", str(root)], check=True, timeout=90)
    before, external_before = inventory(primary), inventory(other)
    require(before["identity"] != external_before["identity"], "Fixture libraries share an identity")
    (HOME / "desktop.json").write_text(json.dumps({"root": str(primary), "port": mainport, "shared": False,
        "bind": "127.0.0.1", "lan_browse": False, "library_id": before["identity"][0],
        "instance_id": before["identity"][1]}), encoding="utf8")
    def start(root, port, use_tray=False):
        command = ["desktop", "--background"] if use_tray else [
            "serve", "--no-browser", "--data-dir", str(root), "--host", "127.0.0.1", "--port", str(port)]
        subprocess.Popen([str(exe), *command])
        ready(port, root, old)
    desktop = args.primary == "desktop"
    start(primary, mainport, desktop)
    start(other, otherport)
    before = register_storage_fixture(mainport, primary, before)
    old_hash = sha(exe)
    evidence["primary"] = {"root": str(primary), "port": mainport, "identity": before["identity"], "mode": args.primary}
    evidence["external"] = {"root": str(other), "port": otherport, "identity": external_before["identity"]}
    def release_external():
        stop_fixture(otherport, other, old, exe)
    def start_update():
        return handoff(args.candidate, evidence["candidate_sha256"], old, primary, exe, mainport, desktop)
    if old in ("1.8.4", "1.8.5", "1.8.6", "1.8.7", "1.8.9", "1.8.10"):
        # Test the published preflight inside the real primary process; its own
        # one-file parent/child PIDs must be distinguished from the other service.
        def live_check():
            base = f"http://127.0.0.1:{mainport}"
            request = Request(base + "/api/updates", data=b'{"action":"preflight"}',
                              headers={"Origin": base, "Content-Type": "application/json",
                                       "X-Library-Request": "1", "X-Library-Instance": before["identity"][1]})
            with urlopen(request, timeout=20) as response:
                return json.load(response)["preflight"]
        blocked = live_check()
        require(blocked["state"] == "blocked" and any(not o["managed"] for o in blocked["owners"]),
                f"Published {old} failed to detect the separate running old library")
        ready(mainport, primary, old)
        release_external()
        deadline = time.monotonic() + 25
        while live_check()["state"] != "ready":
            require(time.monotonic() < deadline, f"Published {old} could not release its preflight block")
            time.sleep(.3)
        # The isolated copy of the official worker is outside the old server PID.
        # Retire that controlled process so the real second preflight sees a free EXE.
        stop_fixture(mainport, primary, old, exe)
        from assetlibrary.update_preflight import inspect_update
        deadline = time.monotonic() + 15
        while inspect_update(exe)["state"] != "ready":
            require(time.monotonic() < deadline, "Published old EXE remained locked after fixture shutdown")
            time.sleep(.2)
        evidence["published_preflight"] = {"blocked": blocked, "after_release": "ready"}
        setup, receipt = handoff(args.candidate, evidence["candidate_sha256"], old,
                                 primary, exe, mainport, desktop, primary_stopped=True)
        code = setup.wait(timeout=180)
        retry = {"button": f"published {old} preflight recheck"}
    else:
        setup, receipt = start_update()
        code, cancel = interact(setup, release_external, "cancel")
        require(code in (32, 33), f"Unexpected lock exit {code}")
        require(registration() == (install, old) and sha(exe) == old_hash and product_state(old) == 5, "Blocked update modified old install")
        ready(mainport, primary, old)
        ready(otherport, other, old)
        record = json.loads(receipt.read_text(encoding="utf8"))
        require(record.get("status") != "verified", "Blocked install is marked verified")
        evidence["cancel_while_locked"] = {**cancel, "exit": code, "old_exe_sha256": old_hash, "both_old_services": True}
        setup, receipt = start_update()
        code, retry = interact(setup, release_external, "retry")
        if retry["button"] == "silent exit":
            require(code in (32, 33), f"Unexpected silent recheck exit {code}")
            ready(mainport, primary, old)
            release_external()
            setup, receipt = start_update()
            code = setup.wait(timeout=180)
    require(code == 0, f"Candidate install exit {code}")
    require(registration() == (install, TARGET) and product_state(TARGET) == 5 and product_state(old) == -1,
            "MSI upgrade registration incorrect")
    require(sha(exe) != old_hash, "Old binary remained in place")
    evidence["installed_before_resume"] = {
        "exit": code, "path": str(install), "new_exe_sha256": sha(exe), "old_state": product_state(old),
        "new_state": product_state(TARGET), "interaction": retry}
    ready(mainport, primary, TARGET)
    record = json.loads(receipt.read_text(encoding="utf8"))
    require(record.get("status") == "verified" and record.get("to") == TARGET and record.get("from") == old,
            "Old-version handoff receipt did not verify")
    require(inventory(primary) == before and inventory(other) == external_before, "Library or file changed during upgrade")
    evidence["retained_storage"] = verify_retained_storage(mainport, before)
    require(sha(Path(record["checkpoint"]) / "AssetTeam.exe") == old_hash, "Incorrect retained previous runtime")
    evidence["retry_and_restore"] = {**retry, "exit": code, "live_version": TARGET, "msi_product_state": product_state(TARGET),
        "old_msi_product_state": product_state(old), "receipt_status": record["status"], "file_rows": len(before["files"]),
        "assets": len(before["ids"]["assets"]), "originals_hash_verified": True}
    start_process = subprocess.Popen([str(exe), "serve", "--no-browser", "--data-dir", str(other), "--port", str(otherport)])
    ready(otherport, other, TARGET)
    evidence["external_reopen"] = {"same_root": True, "version": TARGET, "launcher_pid": start_process.pid}
    stop_fixture(otherport, other, TARGET, exe)
    stop_fixture(mainport, primary, TARGET, exe)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--old", choices=RELEASES, required=True)
    p.add_argument("--old-setup", type=Path, required=True)
    runtime = p.add_mutually_exclusive_group(required=True)
    runtime.add_argument("--old-wheel", type=Path)
    runtime.add_argument("--old-bundle", type=Path, help="Official Linux server tarball containing the original Python update worker")
    p.add_argument("--candidate", type=Path)
    p.add_argument("--sha256")
    p.add_argument("--primary", choices=("desktop", "serve"), default="desktop")
    p.add_argument("--custom-install", action="store_true", help="Install the old version in a Unicode directory containing spaces")
    p.add_argument("--evidence", type=Path)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--disposable-guest", action="store_true")
    args = p.parse_args()
    evidence = {"old": args.old, "target": TARGET, "started": time.time(), "verification": "package hashes"}
    try:
        expected_setup, expected_wheel = RELEASES[args.old]
        evidence["old_setup_sha256"] = checked(args.old_setup, expected_setup)
        if args.old_wheel:
            evidence["old_wheel_sha256"] = checked(args.old_wheel, expected_wheel)
        else:
            evidence["old_bundle_sha256"] = checked(args.old_bundle, SERVER_BUNDLES[args.old])
        if args.candidate or args.sha256 or args.disposable_guest:
            require(args.candidate and args.sha256, "Provide both candidate and SHA-256")
            args.candidate = args.candidate.resolve(strict=True)
            require(args.candidate.name == f"LanCove-{TARGET}-Windows-x64-Setup.exe", "Unexpected candidate filename")
            evidence["candidate_sha256"] = checked(args.candidate, args.sha256)
        if args.disposable_guest:
            evidence["verification"] = "registered install; official legacy update worker with local package delivery"
            run(args, evidence)
        evidence["passed"] = True
    except BaseException as exc:
        evidence["passed"] = False
        evidence["error"] = str(exc)
        if args.disposable_guest and "old_msi" in evidence:
            try:
                evidence["failure_diagnostic"] = capture_failure()
            except Exception as diagnostic_error:
                evidence["diagnostic_error"] = str(diagnostic_error)
        raise
    finally:
        if args.evidence:
            report = json.dumps(evidence, indent=2, ensure_ascii=False)
            args.evidence.write_text(report + "\n", encoding="utf8")
        print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    main()
