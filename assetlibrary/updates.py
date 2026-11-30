"""Discover and verify packages from the official stable release channel."""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

from . import __version__

REPOSITORY = "https://github.com/rutther/lan-cove"
FEED = "https://api.github.com/repos/rutther/lan-cove/releases/latest"
INTERVAL = 24 * 3600
LIMIT = 512 * 1024**2


def fetch(url):
    return urlopen(Request(url, headers={"User-Agent": "LAN-COVE/" + __version__}), timeout=30)


def release_info(platform):
    with fetch(FEED) as response:
        record = json.loads(response.read(2 * 1024**2))
    tag = record["tag_name"]
    if not re.fullmatch(r"v\d{1,5}\.\d{1,5}\.\d{1,5}", tag) or record.get("draft") or record.get("prerelease"):
        raise ValueError("更新源未返回正式版本。")
    version = tag[1:]
    name = (f"LanCove-{version}-Windows-x64-Setup.exe" if platform == "win32"
            else f"lancove-{version}-linux.tar.gz")
    url = f"{REPOSITORY}/releases/download/{tag}/{name}"
    for asset in record["assets"]:
        if (asset["name"] == name and asset["browser_download_url"] == url
                and re.fullmatch(r"sha256:[a-f0-9]{64}", asset.get("digest") or "")
                and 0 < asset["size"] <= LIMIT):
            return dict(version=version, name=name, url=url, digest=asset["digest"][7:],
                        size=asset["size"], notes=(record.get("body") or "").strip())
    raise ValueError("该正式版还缺少本平台安装包或 SHA-256 校验值。")


def download(release, directory):
    target = directory / release["name"]
    digest = hashlib.sha256()
    count = 0
    with fetch(release["url"]) as response, target.open("xb") as out:
        while chunk := response.read(1024**2):
            count += len(chunk)
            if count > release["size"]:
                raise ValueError("下载长度超过发布记录。")
            digest.update(chunk)
            out.write(chunk)
    if count != release["size"] or digest.hexdigest() != release["digest"]:
        raise ValueError("下载文件校验失败。")
    return target


def installation():
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\AssetTeam\Installer",
                                access=winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                directory = Path(winreg.QueryValueEx(key, "Directory")[0])
            if (directory / "AssetTeam.exe").samefile(sys.executable):
                return directory
        except OSError:
            pass
    if sys.platform.startswith("linux"):
        entry = Path(getattr(sys, "_lancove_launcher", sys.argv[0])).absolute()
        if entry.name == "start.py" and (entry.parent / "asset-team").is_file() and os.access(entry.parent, os.W_OK):
            return entry.parent
    return None


def stage_linux(archive, base, version):
    slots = base / ".lancove-updates"
    slots.mkdir(mode=0o700, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=f"v{version}-", dir=slots))
    with tarfile.open(archive, "r:gz") as tar:
        total = 0
        for member in tar:
            path = PurePosixPath(member.name)
            if not path.parts or path.parts[0] != f"lancove-{version}-linux" or ".." in path.parts:
                raise ValueError("发行包目录结构无效。")
            dest = folder.joinpath(*path.parts[1:])
            if member.isdir():
                dest.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                total += member.size
                if total > LIMIT * 3:
                    raise ValueError("解包大小超过限制。")
                dest.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, dest.open("xb") as out:
                    shutil.copyfileobj(src, out)
            else:
                raise ValueError("发行包中有不支持的文件。")
    command = [sys.executable, "-I", str(folder / "start.py"), "--version"]
    if subprocess.check_output(command, timeout=30, text=True).strip() != version:
        raise ValueError("新版启动自检失败。")
    return folder


def snapshot(root, home, target):
    database = (root / "library.sqlite3").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(database, uri=True)) as source, closing(sqlite3.connect(target / "library.sqlite3")) as dest:
        source.backup(dest)
        if dest.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("升级前的资料库快照校验失败。")
    if (home / "desktop.json").is_file():
        shutil.copy2(home / "desktop.json", target / "desktop.json")


class Updater:
    def __init__(self, home, current=__version__):
        self.home = home
        self.current = current
        self.base = installation()
        self.lock = threading.RLock()
        self.state = "idle"
        self.message = ""
        self.release = None
        self.checked = 0
        self.auto = not (home / "disable-update-check").exists()
        self.finish = None
        self.network_busy = lambda: False
        self.desktop_busy = lambda: False
        self.stop = threading.Event()
        self.activity = threading.Condition()
        self.active = 0
        self.draining = False
        self.last_install = self.read_install()

    def read_install(self):
        try:
            record = json.loads((self.home / "last-update.json").read_text(encoding="utf8"))
            if record["to"] == self.current:
                return f"已从 {record['from']} 更新到 {self.current}。"
            if record["from"] == self.current:
                return f"上次尝试更新到 {record['to']}，当前仍运行 {self.current}。"
        except (OSError, ValueError, KeyError, TypeError):
            pass
        return ""

    def schedule(self):
        def poll():
            while not self.stop.wait(8):
                if self.auto and time.time() - self.checked >= INTERVAL:
                    self.check()
        threading.Thread(target=poll, daemon=True, name="Release polling").start()

    def set_auto(self, enabled):
        self.home.mkdir(parents=True, exist_ok=True)
        flag = self.home / "disable-update-check"
        if enabled:
            flag.unlink(missing_ok=True)
        else:
            flag.touch()
        self.auto = enabled

    def status(self):
        with self.lock:
            r = self.release or {}
            return dict(current=self.current, latest=r.get("version"), notes=r.get("notes",""),
                        state=self.state, message=self.message, checked=self.checked,
                        auto=self.auto, installable=bool(self.base and self.finish),
                        last_install=self.last_install, source=REPOSITORY + "/releases/latest")

    def check(self):
        with self.lock:
            if self.state in ("checking", "installing", "restarting"):
                return
            self.state, self.message = "checking", ""
        def worker():
            try:
                r = release_info(sys.platform)
                newer = tuple(map(int,r["version"].split("."))) > tuple(map(int,self.current.split(".")))
                with self.lock:
                    self.release = r
                    self.state = "available" if newer else "current"
            except Exception as e:
                with self.lock:
                    self.state, self.message = "error", f"无法检查 GitHub 正式版：{e}"
            finally:
                self.checked = time.time()
        threading.Thread(target=worker, daemon=True).start()

    def middleware(self, app):
        def wrapped(environ, start_response):
            with self.activity:
                if self.draining and not environ.get("PATH_INFO","").startswith("/api/updates"):
                    start_response("503 Service Unavailable", [("Retry-After","10")])
                    return [b"LAN-COVE is updating"]
                self.active += 1
            def stream():
                try:
                    response = app(environ, start_response)
                    try:
                        yield from response
                    finally:
                        if hasattr(response, "close"):
                            response.close()
                finally:
                    with self.activity:
                        self.active -= 1
                        self.activity.notify_all()
            return stream()
        return wrapped

    def install(self, version, root):
        with self.lock:
            if not self.base or not self.finish:
                raise ValueError("请使用正式安装版，或由管理安装目录的管理员更新。")
            if self.state != "available" or version != self.release["version"]:
                raise ValueError("版本状态已变化，请重新检查更新。")
            release = self.release.copy()
            self.state, self.message = "installing", "正在下载并校验安装包"
        def worker():
            try:
                work = self.home / "updates"
                work.mkdir(mode=0o700, parents=True, exist_ok=True)
                directory = Path(tempfile.mkdtemp(prefix=f"{version}-", dir=work))
                target = download(release, directory)
                staged = stage_linux(target,self.base,version) if sys.platform.startswith("linux") else None
                self.message = "正在等待进行中的传输完成"
                deadline = time.monotonic() + 180
                while self.network_busy() or self.desktop_busy():
                    if time.monotonic() >= deadline:
                        raise ValueError("还有传输或资料库操作未完成，请稍后再试。")
                    time.sleep(.25)
                with self.activity:
                    self.draining = True
                    if not self.activity.wait_for(lambda: self.active == 0, timeout=180):
                        raise ValueError("还有传输未完成，请稍后再试。")
                self.message = "正在备份资料库索引和设置"
                with closing(sqlite3.connect((root / "library.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
                    if db.execute("SELECT 1 FROM maintenance_jobs WHERE state IN ('running','pausing') LIMIT 1").fetchone():
                        raise ValueError("请等待存储维护作业完成后再更新。")
                snapshot(root,self.home,directory)
                receipt = directory / "receipt.json"
                receipt.write_text(json.dumps({"from":self.current, "to":version,
                                              "started":time.time()}), encoding="utf8")
                os.replace(receipt, self.home / "last-update.json")
                if staged:
                    link = staged.parent / (staged.name + ".link")
                    link.symlink_to(staged.name, target_is_directory=True)
                    active = staged.parent / "current"
                    previous = active.readlink() if active.is_symlink() else None
                    os.replace(link, active)
                else:
                    subprocess.Popen([str(target), "/S", "/UPDATE"], close_fds=True,
                                     env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
                self.state = "restarting"
                try:
                    self.finish()
                except OSError:
                    if staged:
                        if previous is None:
                            active.unlink()
                        else:
                            link.symlink_to(previous, target_is_directory=True)
                            os.replace(link, active)
                    raise
            except Exception as e:
                with self.activity:
                    self.draining = False
                with self.lock:
                    self.state, self.message = "error", f"更新未完成：{e}"
        threading.Thread(target=worker, daemon=True).start()
