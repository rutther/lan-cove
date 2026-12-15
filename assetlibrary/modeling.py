"""Local-only, optional Blender component. Never discover a user's Blender via PATH."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import uuid
import zipfile
from contextlib import contextmanager

VERSION = "5.3.0"
PACKAGE = "61983da66033203c709e76f7ba2545eb964f9b9e5d80639309bca513bbda5447"
INVENTORY = "7a9d8d2dd314bfb588b45ae7c5f36f49885d24cbd1447f0b3b515e67c51ca7fa"
COMPONENT = "blender-" + VERSION + "-win64"
TOOLS = Path(__file__).with_name("model_tools")


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(chunk)
    return result.hexdigest()


def linked(path):
    return path.is_symlink() or (path.exists() and
        getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def verify(root):
    if linked(root) or not root.is_dir():
        raise ValueError("缺少独立建模组件，请在本机设置中安装。")
    inventory = {}
    for item in root.rglob("*"):
        if linked(item):
            raise ValueError("组件路径中含链接，请检查安装目录。")
        if item.is_file():
            with item.open("rb") as stream:
                inventory[item.relative_to(root).as_posix()] = digest(stream)
    fingerprint = hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if fingerprint != INVENTORY:
        raise ValueError("组件文件缺失或发生变化，请重新导入原组件包修复。")


@contextmanager
def exclusive(folder):
    if sys.platform != "win32":
        raise ValueError("此版本的独立建模组件仅支持 Windows x64。")
    import msvcrt
    if linked(folder):
        raise ValueError("组件目录不能是链接。")
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / ".modeling.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise ValueError("建模组件正在使用中，请稍后重试。") from None
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def isolated_env(folder):
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC",
                                      "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE") if k in os.environ}
    env["PATH"] = str(Path(env["SYSTEMROOT"]) / "System32")
    for key, name in {
        "APPDATA": "roaming", "LOCALAPPDATA": "local", "USERPROFILE": "user", "HOME": "user",
        "TEMP": "tmp", "TMP": "tmp", "BLENDER_USER_RESOURCES": "user-resources",
        "BLENDER_USER_CONFIG": "config", "BLENDER_USER_SCRIPTS": "scripts",
        "BLENDER_USER_EXTENSIONS": "extensions", "BLENDER_USER_DATAFILES": "datafiles"
    }.items():
        (folder / name).mkdir(exist_ok=True)
        env[key] = str(folder / name)
    env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(folder/"cache"), PYTHONUTF8="1", CUDA_CACHE_DISABLE="1")
    return env


def launch(root, output, script=None):
    # worker.py only runs as a Blender subprocess. Recipes are explicit local CLI inputs.
    with tempfile.TemporaryDirectory(prefix="lc-profile-") as profile:
        command = [str(root / "blender.exe"), "--background", "--factory-startup",
                   "--disable-autoexec", "--offline-mode", "--python-use-system-env", "-t", str(min(6, os.cpu_count() or 2)),
                   "--python-exit-code", "8", "--python", str(TOOLS / "worker.py"), "--",
                   str(output), profile]
        if script:
            command.append(str(script))
        log = output / "blender.log"
        with log.open("wb") as file:
            try:
                result = subprocess.run(command, env=isolated_env(Path(profile)), cwd=profile,
                                        stdin=subprocess.DEVNULL, stdout=file, stderr=subprocess.STDOUT,
                                        timeout=1800 if script else 90, creationflags=subprocess.CREATE_NO_WINDOW)
            except subprocess.TimeoutExpired:
                raise ValueError("建模超时，未提交本次结果。") from None
        if result.returncode or not (output / "runtime.json").is_file():
            tail = log.read_bytes()[-900:].decode("utf-8", errors="replace")
            raise ValueError("Blender 未完成任务。\n" + tail)
        runtime = json.loads((output / "runtime.json").read_text("utf8"))
        if runtime["version"] != VERSION or Path(runtime["binary"]).resolve() != (root / "blender.exe").resolve():
            raise ValueError("启动的 Blender 与已安装组件不一致。")
        return runtime


def probe(root):
    verify(root)
    with tempfile.TemporaryDirectory(prefix="lc-check-") as output:
        return launch(root, Path(output))


def install(root, package):
    if linked(root) or (root.exists() and not root.is_dir()):
        raise ValueError("目标组件目录异常，未作更改。")
    with package.open("rb") as stream:
        if digest(stream) != PACKAGE:
            raise ValueError("组件包校验失败，请选择览库专用 Blender 5.3.0 Windows 组件包。")
        if shutil.disk_usage(root.parent).free < 1_050_000_000:
            raise ValueError("安装组件需要至少 1 GiB 可用空间。")
        with tempfile.TemporaryDirectory(dir=root.parent, prefix=".unpack-") as scratch:
            candidate = Path(scratch) / "runtime"
            with zipfile.ZipFile(stream) as archive:
                for info in archive.infolist():
                    name = info.filename
                    if (not name or any(x in ("", ".", "..") for x in name.split("/"))
                            or ":" in name or "\\" in name or stat.S_ISLNK(info.external_attr >> 16)):
                        raise ValueError("组件包路径无效。")
                    archive.extract(info, candidate)
            probe(candidate)
            verify(candidate)
            backup = None
            if root.exists():
                try:
                    verify(root)
                except ValueError:
                    # Keep unexpected files out of the replacement and never delete them.
                    backup = root.parent / ("recovery-" + uuid.uuid4().hex)
                else:
                    backup = Path(scratch) / "previous"
                root.rename(backup)
            try:
                candidate.rename(root)
            except OSError:
                if backup:
                    backup.rename(root)
                raise
            return str(backup) if backup and backup.parent == root.parent else ""


def perform(home, action, *, package=None, recipe=None, output=None):
    folder = Path(home).absolute() / "components"
    root = folder / COMPONENT
    state = dict(version=VERSION, path=str(root), installed=(root / "blender.exe").is_file(),
                 present=root.exists(), supported=sys.platform == "win32")
    if action == "status":
        return state
    with exclusive(folder):
        details = {}
        if action == "install":
            details["recovery"] = install(root, Path(package))
        elif action == "check":
            details["runtime"] = probe(root)
        elif action == "remove":
            verify(root)
            # Only a complete pinned installation can be removed.
            with tempfile.TemporaryDirectory(dir=folder, prefix=".remove-") as tmp:
                root.rename(Path(tmp) / "runtime")
        elif action == "build":
            from .model_package import publish
            script = Path(recipe).resolve(strict=True)
            destination = Path(output).resolve()
            if not script.is_file() or script.suffix.lower() != ".py":
                raise ValueError("请选择本机可信的 Python 建模脚本。")
            if destination.exists() or destination.is_relative_to(folder.resolve()):
                raise ValueError("请指定组件目录之外的新输出目录，保留已有工程。")
            verify(root)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".draft-") as temp:
                staging = Path(temp) / "result"
                staging.mkdir()
                shutil.copyfile(script, staging / "recipe.py")
                details["runtime"] = launch(root, staging, staging / "recipe.py")
                details.update(publish(staging))
                staging.rename(destination)
            details["output"] = str(destination)
        else:
            raise ValueError("未知的建模操作。")
        return perform(home, "status") | details


class ComponentTask:
    """The native settings pipe polls this job without blocking the tray loop."""
    def __init__(self, home):
        self.home = home
        self.job = None
        self.result = {}

    def request(self, operation, body):
        if operation == "model-status":
            return perform(self.home, "status") | self.result
        if self.job and self.job.is_alive():
            raise ValueError("建模组件正在使用中。")
        action = body.get("action")
        package = body.get("package")
        if action not in ("install", "check", "remove") or (
                action == "install" and (not isinstance(package, str) or not Path(package).is_absolute())):
            raise ValueError("无效的组件操作。")

        def run():
            try:
                result = perform(self.home, action, package=package)
                self.result = dict(busy=False, done=action, recovery=result.get("recovery", ""))
            except Exception as exc:
                self.result = dict(busy=False, error=str(exc))

        self.result = dict(busy=True, pending=action)
        self.job = threading.Thread(target=run, name="Blender component")
        self.job.start()
        return self.request("model-status", {})


def parser(sub):
    cmd = sub.add_parser("model", help="管理独立 Blender 组件与运行本机建模脚本")
    cmd.add_argument("--component-home", type=Path, help=argparse.SUPPRESS)
    ops = cmd.add_subparsers(dest="action", required=True)
    for op in ("status", "check", "remove"):
        ops.add_parser(op)
    ops.add_parser("install").add_argument("package", type=Path)
    build = ops.add_parser("build", help="执行可信的本机 Python 脚本，与当前用户权限相同")
    build.add_argument("recipe", type=Path)
    build.add_argument("output", type=Path)
