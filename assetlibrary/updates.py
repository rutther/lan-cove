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
import uuid
from contextlib import closing
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from . import __version__, BUILD, REVISION, COMMIT, DEVELOPMENT_CHECKOUT, update_recovery

REPOSITORY = "https://github.com/rutther/lan-cove"
FEED = "https://api.github.com/repos/rutther/lan-cove/releases/latest"
INTERVAL = 24 * 3600
LIMIT = 512 * 1024**2


def fetch(url, *, method="GET"):
    response = urlopen(Request(url, method=method, headers={"User-Agent": "LAN-COVE/" + __version__}), timeout=30)
    if not response.geturl().startswith("https://"):
        response.close()
        raise ValueError("更新下载地址必须使用 HTTPS。")
    return response


def release_name(tag, platform):
    version = tag[1:]
    return (f"LanCove-{version}-Windows-x64-Setup.exe" if platform == "win32"
            else f"lancove-{version}-linux.tar.gz")


BUILD_FILE = "lancove-build.json"


def with_build(release, digest):
    """Bind the public numeric build to this exact platform package."""
    if digest is None:
        return release  # Historical three-part releases have no build metadata.
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("构建清单校验值无效。")
    url = release["url"].rsplit("/", 1)[0] + "/" + BUILD_FILE
    with fetch(url) as response:
        data = response.read(65537)
    if len(data) > 65536 or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("构建清单校验失败，请稍后重试。")
    meta = json.loads(data)
    if (not isinstance(meta, dict) or meta.get("format") != "lancove.build/1"
            or meta.get("version") != release["version"]
            or type(meta.get("build")) is not int or not 1 <= meta["build"] <= 65535
            or not re.fullmatch(r"R[1-9][0-9]{0,4}", str(meta.get("revision")))
            or not re.fullmatch(r"[0-9a-f]{40}", str(meta.get("commit")))
            or not isinstance(meta.get("packages"), dict)
            or meta["packages"].get(release["name"]) != release["digest"]):
        raise ValueError("安装包与发布构建不一致，请稍后重新检查。")
    return dict(release, build=meta["build"], revision=meta["revision"], commit=meta["commit"])


def release_key(version, build):
    return (*map(int, version.split(".")), build)


def build_label(version, build, revision):
    if not build:
        return version
    return f"{version} {revision} · #{build}"


def published_release(platform):
    """Use the repository's public release page and manifest during API rate limits."""
    with fetch(f"{REPOSITORY}/releases/latest") as page:
        exact = re.fullmatch(re.escape(REPOSITORY) + r"/releases/tag/(v\d{1,5}\.\d{1,5}\.\d{1,5})", page.geturl())
    if exact is None:
        raise ValueError("更新源未返回正式版本。")
    tag = exact[1]
    name = release_name(tag, platform)
    base = f"{REPOSITORY}/releases/download/{tag}"
    with fetch(f"{base}/SHA256SUMS.txt") as response:
        manifest = response.read(64 * 1024 + 1)
    if len(manifest) > 64 * 1024:
        raise ValueError("发布校验清单格式无效。")
    matches = re.findall(rf"^([a-f0-9]{{64}})[ \t]+{re.escape(name)}\r?$", manifest.decode("ascii"), re.MULTILINE)
    if len(matches) != 1:
        raise ValueError("该正式版还缺少本平台安装包或 SHA-256 校验值。")
    url = f"{base}/{name}"
    with fetch(url, method="HEAD") as response:
        length = response.headers.get("Content-Length", "")
    if not length.isascii() or not length.isdecimal() or len(length) > 10 or not 0 < int(length) <= LIMIT:
        raise ValueError("正式版安装包大小无效。")
    # Release notes are optional on old tags. A missing text file cannot block a verified install.
    notes = ""
    try:
        with fetch(f"https://raw.githubusercontent.com/rutther/lan-cove/{tag}/docs/release/{tag[1:]}.md") as response:
            notes = response.read(64 * 1024).decode("utf-8", errors="replace").strip()
    except (OSError, ValueError):
        pass
    rows = [line.split() for line in manifest.decode("ascii").splitlines()
            if line.rstrip().endswith(BUILD_FILE)]
    if rows and (len(rows) != 1 or len(rows[0]) != 2 or rows[0][1] != BUILD_FILE):
        raise ValueError("构建清单条目无效。")
    return with_build(dict(version=tag[1:], name=name, url=url, digest=matches[0],
                           size=int(length), notes=notes), rows[0][0] if rows else None)


def release_info(platform):
    try:
        with fetch(FEED) as response:
            record = json.loads(response.read(2 * 1024**2))
    except HTTPError as error:
        if error.code != 429 and not (error.code == 403 and
                (error.headers.get("X-RateLimit-Remaining") == "0" or "rate limit" in str(error.reason).casefold())):
            raise
        error.close()
        return published_release(platform)
    tag = record["tag_name"]
    if not re.fullmatch(r"v\d{1,5}\.\d{1,5}\.\d{1,5}", tag) or record.get("draft") or record.get("prerelease"):
        raise ValueError("更新源未返回正式版本。")
    version = tag[1:]
    name = release_name(tag, platform)
    url = f"{REPOSITORY}/releases/download/{tag}/{name}"
    manifests = [a for a in record["assets"] if a["name"] == BUILD_FILE]
    digest = None
    if manifests:
        meta = manifests[0]
        if (len(manifests) != 1 or meta.get("browser_download_url") != url.rsplit("/", 1)[0]+"/"+BUILD_FILE
                or not re.fullmatch(r"sha256:[a-f0-9]{64}", meta.get("digest") or "")):
            raise ValueError("构建清单来源无效。")
        digest = meta["digest"][7:]
    for asset in record["assets"]:
        if (asset["name"] == name and asset["browser_download_url"] == url
                and re.fullmatch(r"sha256:[a-f0-9]{64}", asset.get("digest") or "")
                and 0 < asset["size"] <= LIMIT):
            return with_build(dict(version=version, name=name, url=url, digest=asset["digest"][7:],
                        size=asset["size"], notes=(record.get("body") or "").strip()), digest)
    raise ValueError("该正式版还缺少本平台安装包或 SHA-256 校验值。")


def download(release, directory, progress=None):
    with fetch(release["url"]) as response:
        return write_package(response, release, directory, progress)


def write_package(source, release, directory, progress=None):
    target = directory / release["name"]
    digest = hashlib.sha256()
    count = 0
    with target.open("xb") as out:
        while chunk := source.read(1024**2):
            count += len(chunk)
            if count > release["size"]:
                raise ValueError("下载长度超过发布记录。")
            digest.update(chunk)
            out.write(chunk)
            if progress:
                progress(count)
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
            raise ValueError("升级前的存储库快照校验失败。")
    if (home / "desktop.json").is_file():
        shutil.copy2(home / "desktop.json", target / "desktop.json")


class Updater:
    def __init__(self, home, current=__version__, build=None):
        self.home = home
        self.current = current
        self.build = (BUILD if current == __version__ else 0) if build is None else build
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
        self.checkpoint = None
        self.deferred_root = None
        self.recovery_error = ""
        self.recovering = False
        self.desktop = False
        self.launch = {}
        self.receipt_path = home / "last-update.json"
        self.remember_path = None
        self.task_id = ""
        self.phase = ""
        self.downloaded_bytes = 0
        self.total_bytes = 0
        self.last_preflight = None
        self.package_folder = None
        self.package_digest = None

    def profile_receipt(self, root, host, port):
        key = "desktop" if self.desktop else str(root)+"|"+host+"|"+str(port)
        key = hashlib.sha256((str(self.base)+"|"+key).encode()).hexdigest()
        return self.home / ("update-"+key+".json")

    def matches_install(self, record):
        # Receipts created by old clients (including 1.8.6) lack these fields.
        return (record.get("to") == self.current
                and (not record.get("to_build") or record["to_build"] == self.build)
                and (not record.get("to_commit") or record["to_commit"] == COMMIT))

    def desktop_receipt(self):
        """Broken launch metadata must not prevent an independent desktop startup."""
        path = self.profile_receipt(self.home / "Library", "", 0)
        try:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(record, dict) or record.get("status") not in ("pending", "verified"):
                raise ValueError
            if record.get("status") == "pending" and self.matches_install(record):
                launch, identity = record["launch"], record["identity"]
                if (not isinstance(record["root"], str) or not Path(record["root"]).is_absolute()
                        or "\x00" in record["root"] or not isinstance(launch, dict)
                        or not isinstance(launch.get("host"), str) or type(launch.get("port")) is not int
                        or not isinstance(identity, dict) or not identity.get("library_id")
                        or not identity.get("instance_id") or not isinstance(record["checkpoint"], str)
                        or Path(record["checkpoint"]).parent.resolve() != (self.home/"updates").resolve()):
                    raise ValueError
            return record
        except FileNotFoundError:
            return {}
        except (ValueError, TypeError, KeyError, OSError, RuntimeError):
            self.last_install = "无法读取上次更新记录，未确认原存储库。"
            return {}

    def desktop_pending(self):
        record = self.desktop_receipt()
        if record.get("status") == "pending" and self.matches_install(record):
            return record
        return None

    def bind_library(self, root, host, port, shared, lan_browse, *, independent=False):
        root = Path(root).resolve()
        self.launch = dict(root=str(root),host=host,port=port,shared=shared,lan_browse=lan_browse,desktop=self.desktop)
        # A desktop installation remembers one active library. Project servers are independent.
        self.receipt_path = self.profile_receipt(root,host,port)
        self.checkpoint = None
        self.deferred_root = None
        self.recovery_error = ""
        self.remember_path = None
        if self.base and not self.desktop:
            identity_key=hashlib.sha256(os.fsencode(str(root))).hexdigest()
            self.remember_path=self.home/("library-"+identity_key+".json")
            if self.remember_path.exists() and not self.receipt_path.is_file():
                remembered=json.loads(self.remember_path.read_text(encoding="utf8"))
                current=update_recovery.identity(root)
                if current["instance_id"]!=remembered["instance_id"] or current["library_id"]!=remembered["library_id"]:
                    raise ValueError("这个目录中的存储库已改变。请核对原库位置："+str(root))
        if not self.receipt_path.is_file():
            if not (sys.platform.startswith("linux") and self.base and
                    (self.base/".lancove-updates"/"current").is_dir()):
                return
            self.adopt_linux_checkpoint(root)
            if not self.receipt_path.is_file():
                return
        if self.desktop:
            record = self.desktop_receipt()
            if not record:
                return
            if record.get("status") == "pending" and self.matches_install(record):
                original = Path(record["root"])
                # The receipt belongs to the old directory only. Do not validate,
                # complete or overwrite it on behalf of a different directory.
                if independent and original.resolve() != root:
                    self.deferred_root = original.resolve()
                    self.last_install = "已启动其他目录，更新前的存储库仍待核对。"
                    self.state = "idle"
                    self.message = ""
                    return
        else:
            record = json.loads(self.receipt_path.read_text(encoding="utf8"))
        self.task_id = record.get("task_id", "")
        if record.get("status")=="verified":
            if self.remember_path and self.remember_path.exists():
                actual=update_recovery.identity(root)
                remembered=json.loads(self.remember_path.read_text(encoding="utf8"))
                if any(actual[k]!=remembered[k] for k in ("library_id","instance_id")):
                    raise ValueError("这个位置的存储库已更换，请核对 "+str(root))
            if self.matches_install(record):
                self.last_install = f"已更新到 {record['to']}，已核对原存储库。"
            return
        if not self.matches_install(record):
            self.last_install = f"上次更新未完成，当前运行 {self.current}。"
            return
        folder = Path(record["checkpoint"])
        if folder.parent.resolve() != (self.home/"updates").resolve():
            raise ValueError("更新备份位置无效。")
        self.checkpoint = folder
        try:
            actual=update_recovery.identity(root)
            # Old installers may record a Windows 8.3 alias for this same directory.
            if not root.samefile(record["root"]) or any(actual[k]!=record["identity"][k] for k in ("library_id","instance_id")):
                raise ValueError("请选择更新前的存储库："+record["root"])
        except (OSError, ValueError, sqlite3.Error) as e:
            self.recovery_error = str(e)
            raise

    def adopt_linux_checkpoint(self,root):
        # The 1.8.0 Linux launcher preserved its original runtime and database snapshot.
        legacy=self.home/"last-update.json"
        if not legacy.is_file():
            return
        before=json.loads(legacy.read_text(encoding="utf8"))
        if before.get("to")!=self.current or not before.get("from"):
            return
        folders=sorted((self.home/"updates").glob(self.current+"-*"),
                       key=lambda p:p.stat().st_mtime, reverse=True)
        if not (root/"library.sqlite3").is_file():
            return
        current_identity=update_recovery.identity(root)
        for folder in folders:
            dbfile=folder/"library.sqlite3"
            if not dbfile.is_file() or (folder/"checkpoint.json").exists():
                continue
            original=update_recovery.identity(folder)
            if any(original[k]!=current_identity[k] for k in ("library_id","instance_id")):
                continue
            previous=self.base/".lancove-updates"
            candidates=list(previous.glob("v"+before["from"]+"-*"))+[self.base]
            for old in candidates:
                if not (old/"lib"/"assetlibrary"/"__init__.py").is_file():
                    continue
                version_cmd=[sys.executable,"-I","-c","import sys;sys.path.insert(0,sys.argv[1]);"
                             "from assetlibrary import __version__;print(__version__)",str(old/"lib")]
                if subprocess.check_output(version_cmd,timeout=30,text=True).strip()!=before["from"]:
                    continue
                target=Path(tempfile.mkdtemp(prefix=self.current+"-recovery-",dir=folder.parent))
                shutil.copy2(dbfile,target/"library.sqlite3")
                shutil.copy2(old/"start.py",target/"start.py")
                shutil.copytree(old/"lib",target/"lib")
                record=dict(before,status="pending",identity=current_identity,root=str(root),
                            launch=self.launch,checkpoint=str(target))
                update_recovery.atomic_json(target/"checkpoint.json",record)
                update_recovery.atomic_json(self.receipt_path,record)
                return
            raise ValueError("更新前的程序缺失，请用原版本打开存储库。")

    def verify_restart(self, root, port):
        if self.checkpoint:
            try:
                record=json.loads(self.receipt_path.read_text(encoding="utf8"))
                if not self.matches_install(record):
                    raise ValueError("当前程序与目标构建不一致。")
                if record["launch"]["port"]!=port or record["launch"]["host"]!=self.launch["host"]:
                    raise ValueError("原访问地址未就绪，请检查网络和端口后重试。")
                update_recovery.verify(self.checkpoint,Path(root))
                record.update(status="verified", to_build=self.build, to_commit=COMMIT)
                update_recovery.atomic_json(self.receipt_path,record)
                self.last_install=f"已更新到 {self.current}，已核对原存储库、场景和文件。"
                self.checkpoint=None
                self.recovery_error=""
                self.message=""
                self.state="idle"
            except Exception as e:
                self.state="error"
                self.recovery_error=self.message="原存储库未通过更新检查："+str(e)
        if not self.desktop and not self.checkpoint:
            self.receipt_path=self.profile_receipt(Path(root).resolve(),self.launch["host"],port)
        self.launch["port"]=port
        if self.remember_path and not self.recovery_error:
            self.home.mkdir(parents=True,exist_ok=True)
            update_recovery.atomic_json(self.remember_path,update_recovery.identity(Path(root)))

    def recover(self):
        with self.lock:
            if not self.recovery_error or not self.checkpoint or self.recovering:
                raise ValueError("当前没有可恢复的更新，或恢复正在进行。")
            self.recovering=True
            self.message="正在验证原素材并建立独立恢复副本…"
        def worker():
            try:
                destination=update_recovery.open_recovered(self.checkpoint)
                self.message="已打开更新前的程序。恢复的存储库在 "+str(destination)
            except Exception as error:
                self.message="恢复未完成："+str(error)
            finally:
                self.recovering=False
        threading.Thread(target=worker,daemon=True).start()

    def read_install(self):
        try:
            record = json.loads((self.home / "last-update.json").read_text(encoding="utf8"))
            if record["to"] == self.current:
                return f"当前运行 {self.current}；旧版更新记录没有存储库校验结果。"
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
            return dict(current=self.current, current_build=self.build, build_commit=COMMIT,
                        current_label=build_label(self.current, self.build, REVISION),
                        latest_build=r.get("build", 0), latest_digest=r.get("digest"),
                        latest_label=build_label(r.get("version"), r.get("build"), r.get("revision")),
                        development_checkout=DEVELOPMENT_CHECKOUT, latest=r.get("version"), notes=r.get("notes",""),
                        task_id=self.task_id, phase=self.phase, preflight=self.last_preflight,
                        package_ready=bool(self.package_folder and self.package_digest == r.get("digest")),
                        downloaded_bytes=self.downloaded_bytes, total_bytes=self.total_bytes,
                        desktop_window=callable(getattr(self, "open_update_window", None)),
                        state=self.state, message=self.message, checked=self.checked,
                        auto=self.auto, installable=bool(self.base and self.finish),
                        last_install=self.last_install, recovery=bool(self.recovery_error and self.checkpoint), recovering=self.recovering, source=REPOSITORY + "/releases/latest")

    def check(self):
        with self.lock:
            if self.recovery_error or self.state in ("checking", "downloading", "installing", "restarting"):
                return
            self.state, self.message, self.phase = "checking", "", ""
        def worker():
            try:
                r = release_info(sys.platform)
                newer = release_key(r["version"], r.get("build", 0)) > release_key(self.current, self.build)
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
            if environ.get("PATH_INFO") == "/api/updates":
                return app(environ, start_response)
            with self.activity:
                if self.recovery_error:
                    path=environ.get("PATH_INFO","")
                    allowed=path=="/api/updates" or (environ.get("REQUEST_METHOD") in ("GET","HEAD") and
                            (path.startswith("/static/") or path.startswith("/library-ui/")))
                    if not allowed:
                        start_response("503 Service Unavailable",[("Content-Type","text/html; charset=utf-8")])
                        return ['<a href="/library-ui/updates.html">更新未完成，查看恢复选项</a>'.encode()]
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

    def preflight(self):
        result = dict(state="ready", code=0, detail="", owners=[])
        if sys.platform == "win32" and self.base:
            from .update_preflight import inspect_update
            result = inspect_update(self.base / "AssetTeam.exe")
        if self.desktop_busy() and result["state"] == "ready":
            result.update(state="blocked", detail="存储库操作正在进行，请在完成后重新检查。")
        with self.lock:
            self.last_preflight = result
        return result

    def require_ready(self):
        result = self.preflight()
        if result["state"] != "ready":
            names = [f"{owner['name']} (PID {owner['pid']})" for owner in result["owners"] if not owner["managed"]]
            raise ValueError("、".join(names) or result["detail"] or "无法确认安装文件可替换，请重新检查。")

    def validate_target(self, version, digest):
        release = self.release
        if (not release or version != release["version"]
                or release_key(version, release.get("build", 0)) <= release_key(self.current, self.build)
                or (release.get("build") and digest != release["digest"])):
            raise ValueError("版本状态已变化，请重新检查更新。")

    def prepare_package(self, version, digest=None):
        """Download on demand while the library stays online; installation needs a separate action."""
        with self.lock:
            if self.recovery_error or not self.base or not self.finish:
                raise ValueError("请使用正式安装版，或由管理安装目录的管理员更新。")
            retry_download = self.state == "error" and self.phase == "downloading"
            if (self.state not in ("available", "downloading") and not retry_download
                    or not self.release or self.release["version"] != version):
                raise ValueError("版本状态已变化，请重新检查更新。")
            self.validate_target(version, digest)
            release = self.release.copy()
            if self.state == "downloading" or (self.package_folder and self.package_digest == release["digest"]):
                return
            if self.package_folder:
                self.package_folder.cleanup()
                self.package_folder = self.package_digest = None
            self.state = self.phase = "downloading"
            self.message = self.task_id = ""
            self.last_preflight = None
            self.downloaded_bytes, self.total_bytes = 0, release["size"]

        def worker():
            folder = None
            try:
                parent = self.home / "updates"
                parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                if shutil.disk_usage(parent).free < release["size"]:
                    raise ValueError("更新磁盘空间不足，无法保存安装包。")
                folder = tempfile.TemporaryDirectory(prefix="download-", dir=parent, ignore_cleanup_errors=True)
                def progress(count):
                    self.downloaded_bytes = count
                download(release, Path(folder.name), progress)
                with self.lock:
                    self.package_folder, self.package_digest = folder, release["digest"]
                    self.phase, self.state = "downloaded", "available"
            except Exception as exc:
                if folder:
                    folder.cleanup()
                with self.lock:
                    self.state, self.message = "error", f"下载更新未完成：{exc}"
        threading.Thread(target=worker, name="Download release package", daemon=True).start()

    def install(self, version, root, task_id=None, digest=None):
        if task_id is not None and (not isinstance(task_id, str) or not re.fullmatch(r"[0-9a-f]{32}", task_id)):
            raise ValueError("更新任务编号无效。")
        with self.lock:
            if self.recovery_error or not self.base or not self.finish:
                raise ValueError("请使用正式安装版，或由管理安装目录的管理员更新。")
            if self.state != "available" or version != self.release["version"]:
                raise ValueError("版本状态已变化，请重新检查更新。")
            self.validate_target(version, digest)
            release = self.release.copy()
            cached = self.package_folder if self.package_digest == release["digest"] else None
            self.state, self.message = "installing", "正在下载并校验安装包"
            self.task_id = task_id or uuid.uuid4().hex
            self.phase, self.downloaded_bytes, self.total_bytes = "preflight", 0, release["size"]
        def worker():
            try:
                self.require_ready()
                work = self.home / "updates"
                work.mkdir(mode=0o700, parents=True, exist_ok=True)
                needed = release["size"] + (root / "library.sqlite3").stat().st_size
                if sys.platform == "win32":
                    needed += (self.base / "AssetTeam.exe").stat().st_size
                if shutil.disk_usage(work).free < needed:
                    raise ValueError("更新磁盘空间不足，无法保存安装包和原存储库恢复点。")
                directory = Path(tempfile.mkdtemp(prefix=f"{version}-", dir=work))
                if cached:
                    self.phase = "preflight"
                    try:
                        with (Path(cached.name) / release["name"]).open("rb") as package:
                            target = write_package(package, release, directory)
                    except (OSError, ValueError):
                        cached.cleanup()
                        with self.lock:
                            self.package_folder = self.package_digest = None
                        raise
                    self.downloaded_bytes = release["size"]
                else:
                    self.phase = "downloading"
                    def progress(count):
                        self.downloaded_bytes = count
                    target = download(release, directory, progress)
                staged = stage_linux(target,self.base,version) if sys.platform.startswith("linux") else None
                self.phase = "waiting"
                self.message = "正在等待进行中的传输完成"
                deadline = time.monotonic() + 180
                while self.network_busy() or self.desktop_busy():
                    if time.monotonic() >= deadline:
                        raise ValueError("还有传输或存储库操作未完成，请稍后再试。")
                    time.sleep(.25)
                with self.activity:
                    self.draining = True
                    if not self.activity.wait_for(lambda: self.active == 0, timeout=180):
                        raise ValueError("还有传输未完成，请稍后再试。")
                self.phase, self.message = "checkpoint", "正在备份存储库索引和设置"
                with closing(sqlite3.connect((root / "library.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
                    if db.execute("SELECT 1 FROM maintenance_jobs WHERE state IN ('running','pausing') LIMIT 1").fetchone():
                        raise ValueError("请等待存储维护作业完成后再更新。")
                snapshot(root,self.home,directory)
                record = {"from":self.current, "to":version, "started":time.time(), "root":str(root), "task_id":self.task_id,
                          "identity":update_recovery.identity(root), "launch":self.launch,
                          "checkpoint":str(directory), "status":"pending"}
                record.update(from_build=self.build, to_build=release.get("build"),
                              to_commit=release.get("commit"), package_digest=release["digest"])
                update_recovery.save_runtime(self.base,directory)
                update_recovery.atomic_json(directory/"checkpoint.json",record)
                update_recovery.verify(directory,root)
                self.require_ready()
                update_recovery.atomic_json(self.receipt_path,record)
                if staged:
                    link = staged.parent / (staged.name + ".link")
                    link.symlink_to(staged.name, target_is_directory=True)
                    active = staged.parent / "current"
                    previous = active.readlink() if active.is_symlink() else None
                    os.replace(link, active)
                else:
                    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1", LAN_COVE_RESUME=str(self.receipt_path))
                    if task_id:
                        env.update(LAN_COVE_UPDATE_ASSISTANT="1", LAN_COVE_UPDATE_RESULT=str(directory / "installer-result.txt"))
                    subprocess.Popen([str(target), "/S", "/UPDATE"], close_fds=True,
                                     env=env)
                self.phase, self.state = "installing", "restarting"
                if cached:
                    cached.cleanup()
                    with self.lock:
                        self.package_folder = self.package_digest = None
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
