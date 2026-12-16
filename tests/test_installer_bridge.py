"""Exercise the built NSIS callbacks against an isolated registration and fake MSI."""
import os
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import uuid
import zipfile
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
NSIS = os.getenv("MAKENSIS") or shutil.which("makensis") or next(
    (path for path in (ROOT / "build/nsis-tools").glob("*/makensis.exe")), None)


@unittest.skipUnless(os.name == "nt" and NSIS, "Windows and the NSIS compiler required")
class InstallerBridgeTest(unittest.TestCase):
    def setUp(self):
        import winreg
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / "览库 程序目录"
        self.folder.mkdir()
        self.key = "Software\\LAN-COVE-test-" + uuid.uuid4().hex
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, self.key, 0,
                                winreg.KEY_WRITE | winreg.KEY_WOW64_64KEY) as k:
            winreg.SetValueEx(k, "Version", 0, winreg.REG_SZ, "1.8.1")
            winreg.SetValueEx(k, "Directory", 0, winreg.REG_SZ, str(self.folder))
        self.addCleanup(winreg.DeleteKeyEx, winreg.HKEY_CURRENT_USER, self.key)
        for name in ["update_locks.nsh", "setup-header.bmp", "setup-brand.bmp", "icon.ico"]:
            shutil.copy2(TOOLS / name, self.folder / name)
        # No MSI runs. A separate stub returns the chosen exit code and records
        # whether Setup launched the old binary with its original receipt.
        self.compile("stub.nsi", r'''
Unicode True
RequestExecutionLevel user
SilentInstall silent
OutFile "AssetTeam.exe"
!include "FileFunc.nsh"
Section
    ${GetParameters} $0
    StrCpy $1 $0 13
    StrCmp $1 "model install" record_component
    StrCmp $0 "hold" hold_file
    StrCmp $0 "resume-update" write_marker
    ReadEnvStr $0 "TEST_MSI_EXIT"
    SetErrorLevel $0
    Return
    record_component:
    FileOpen $1 "$EXEDIR\component" w
    FileWriteUTF16LE $1 "$0"
    FileClose $1
    SetErrorLevel 0
    Return
    hold_file:
    IfFileExists "$EXEDIR\released" fixture_done
    Sleep 40
    Goto hold_file
    write_marker:
    ReadEnvStr $0 "LAN_COVE_RESUME"
    FileOpen $1 "$EXEDIR\resumed" w
    FileWriteUTF16LE $1 "$0"
    FileClose $1
    fixture_done:
SectionEnd
''')
        source = (TOOLS / "setup.nsi").read_text(encoding="utf8").replace(
            r"Software\AssetTeam\Installer", self.key)
        self.assertIn('$SYSDIR\\msiexec.exe', source)
        source = source.replace('$SYSDIR\\msiexec.exe', '$INSTDIR\\AssetTeam.exe')
        (self.folder / "fixture.msi").write_bytes(b"not an installer")
        from assetlibrary import BUILD, REVISION, __version__
        self.source = source
        self.compile("test.nsi", source, f"/DVERSION={__version__}", f"/DBUILD={BUILD}",
                     f"/DREVISION={REVISION}", "/DSETUP=bridge.exe", "/DMSI=fixture.msi")

    def compile(self, filename, source, *defines):
        (self.folder / filename).write_text(source, encoding="utf8")
        subprocess.run([str(NSIS), "/V2", "/INPUTCHARSET", "UTF8", *defines, filename],
                       cwd=self.folder, check=True, timeout=30, capture_output=True)

    def test_offline_component_is_opt_in_and_uses_new_application(self):
        from assetlibrary import BUILD, REVISION, __version__, modeling
        args = (f"/DVERSION={__version__}", f"/DBUILD={BUILD}", f"/DREVISION={REVISION}",
                "/DSETUP=offline.exe", "/DMSI=fixture.msi", "/DMODEL_ZIP=fixture.msi",
                f"/DMODEL_VERSION={modeling.VERSION}", f"/DMODEL_COMPONENT={modeling.COMPONENT}")
        marker = self.folder / 'component'
        for selected in (False, True):
            source = self.source
            if selected:
                # Simulate a selection in an unattended run using the isolated registration.
                source = source.replace('StrCpy $ModelChoice ${BST_UNCHECKED}',
                                        'StrCpy $ModelChoice ${BST_CHECKED}')
            self.compile("offline.nsi", source, *args)
            subprocess.run([str(self.folder / "offline.exe"), "/S"], cwd=self.folder,
                           env=dict(os.environ, TEST_MSI_EXIT="0"), check=True, timeout=30)
            self.assertEqual(marker.is_file(), selected)
        command = marker.read_text("utf-16-le")
        self.assertTrue(command.startswith('model install "'), command)
        self.assertTrue(command.endswith('\\Blender-LC.zip"'), command)

    def run_update(self, msi_exit):
        result = self.folder / "installer-result.txt"
        original = self.folder / "update-test.json"
        environment = dict(os.environ, LAN_COVE_UPDATE_ASSISTANT="1",
                           LAN_COVE_UPDATE_RESULT=str(result), LAN_COVE_RESUME=str(original),
                           TEST_MSI_EXIT=str(msi_exit))
        run = subprocess.run([str(self.folder / "bridge.exe"), "/S", "/UPDATE"],
                             env=environment, cwd=self.folder, timeout=30)
        self.assertEqual(result.read_bytes(), str(run.returncode).encode("ascii"))
        return run.returncode

    def wait_for_resume(self):
        expected = str(self.folder / "update-test.json")
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            try:
                if (self.folder / "resumed").read_text(encoding="utf-16-le") == expected:
                    return
            except (FileNotFoundError, PermissionError):
                pass
            time.sleep(.05)
        self.fail("The old binary did not receive its original update receipt")

    def test_busy_copy_returns_32_and_resumes_without_ending_the_other_process(self):
        self.compile("owners.nsi", r'''
Unicode True
RequestExecutionLevel user
SilentInstall silent
OutFile "owners.exe"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "update_locks.nsh"
Section
    StrCpy $InstallExe "$EXEDIR\AssetTeam.exe"
    Call DescribeFileOwners
    FileOpen $0 "$EXEDIR\owners.txt" w
    FileWriteUTF16LE $0 "$LockOwners"
    FileClose $0
SectionEnd
''')
        with subprocess.Popen([str(self.folder / "AssetTeam.exe"), "hold"]) as holder:
            try:
                subprocess.run([str(self.folder / "owners.exe"), "/S"], check=True, timeout=10)
                listing = (self.folder / "owners.txt").read_text(encoding="utf-16-le")
                self.assertIn(f"PID {holder.pid}", listing)
                self.assertEqual(self.run_update(0), 32)
                self.assertIsNone(holder.poll())
                self.wait_for_resume()
            finally:
                (self.folder / "released").touch()
                holder.wait(5)

    def test_success_and_reboot_required_have_distinct_atomic_receipts(self):
        for code in (0, 3010):
            with self.subTest(code=code):
                self.assertEqual(self.run_update(code), code)
                self.wait_for_resume()
                (self.folder / "resumed").unlink()

    def test_old_release_reopens_original_library_with_a_second_library_still_running(self):
        import win32api
        import win32con
        import win32job
        from assetlibrary.update_recovery import identity
        from assetlibrary.web import create_app
        from assetlibrary.update_preflight import inspect_update

        archives = [ROOT / "dist" / version / f"asset-team-{version}-windows-x64.zip"
                    for version in ("1.8.1", "1.8.3", "1.8.4")]
        if any(not archive.is_file() for archive in archives):
            self.skipTest("Local historical release archives are required")

        def free_port():
            with socket.socket() as connection:
                connection.bind(("127.0.0.1", 0))
                return connection.getsockname()[1]

        def info_at(port, path="/api/v2/info"):
            until = time.monotonic() + 30
            while time.monotonic() < until:
                try:
                    with urlopen(f"http://127.0.0.1:{port}{path}", timeout=1) as reply:
                        return json.load(reply)
                except OSError:
                    time.sleep(.15)
            self.fail(f"Fixture library did not reopen on {port}")

        executable = self.folder / "AssetTeam.exe"
        for archive in archives:
            version = archive.parent.name
            with self.subTest(version=version):
                with zipfile.ZipFile(archive) as package, executable.open("wb") as out:
                    with package.open("AssetTeam.exe") as old:
                        shutil.copyfileobj(old, out)
                track = self.folder / version
                home = track / "AssetTeam"
                home.mkdir(parents=True)
                (home / "disable-update-check").touch()
                original = track / "Original library"
                create_app(original)
                original_id = identity(original)
                port, other_port = free_port(), free_port()
                while port == other_port:
                    other_port = free_port()
                receipt = home / "update-fixture.json"
                resume = dict(desktop=False, host="127.0.0.1", port=port, root=str(original),
                              shared=False, lan_browse=False)
                receipt.write_text(json.dumps(dict(launch=resume, identity=original_id)), encoding="utf8")
                result = track / "installer-result.txt"
                env = dict(os.environ, LOCALAPPDATA=str(track), LAN_COVE_RESUME=str(receipt),
                           LAN_COVE_UPDATE_ASSISTANT="1", LAN_COVE_UPDATE_RESULT=str(result))
                # This job contains only the temporary fixture and its child processes.
                job = win32job.CreateJobObject(None, "LAN-COVE-fixture-" + uuid.uuid4().hex)
                limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
                limits["BasicLimitInformation"]["LimitFlags"] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
                processes = []

                def launch(args):
                    p = subprocess.Popen([str(arg) for arg in args], cwd=self.folder, env=env,
                                         creationflags=subprocess.CREATE_NO_WINDOW)
                    processes.append(p)
                    handle = win32api.OpenProcess(win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE,
                                                  False, p.pid)
                    try:
                        win32job.AssignProcessToJobObject(job, handle)
                    finally:
                        handle.Close()
                    return p

                try:
                    other = track / "Independent library"
                    other_task = launch([executable, "serve", "--data-dir", other,
                                         "--port", str(other_port), "--no-browser"])
                    first = info_at(other_port)
                    self.assertEqual(first["version"], version)
                    seen = inspect_update(executable)
                    self.assertIn((other_port, first["name"]),
                                  [(service["port"], service.get("library_name")) for owner in seen["owners"]
                                   for service in owner["services"]])
                    installer = launch([self.folder / "bridge.exe", "/S", "/UPDATE"])
                    self.assertEqual(installer.wait(30), 32)
                    self.assertEqual(result.read_bytes(), b"32")
                    resumed = info_at(port)
                    self.assertEqual(resumed["instance_id"], original_id["instance_id"])
                    self.assertEqual(resumed["version"], version)
                    self.assertTrue(Path(info_at(port, "/api/v1/info")["root"]).samefile(original))
                    self.assertIsNone(other_task.poll())
                    self.assertEqual(info_at(other_port)["instance_id"], first["instance_id"])
                finally:
                    job.Close()
                    for process in processes:
                        process.wait(10)
                    # A one-file bootloader can release its mapped image after
                    # its waiting parent exits. Wait only on this fixture image.
                    until = time.monotonic() + 10
                    while inspect_update(executable)["state"] != "ready" and time.monotonic() < until:
                        time.sleep(.1)
