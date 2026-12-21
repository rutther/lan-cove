"""Local update checkpoints. Recovery opens a new copy and never overwrites a library."""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
import socket
import webbrowser
from urllib.request import urlopen
from contextlib import closing
from pathlib import Path

from .backup import read_snapshot
from .library import Problem, digest_stream
from .storage import mounted


def atomic_json(path, data):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False) as out:
        temp = Path(out.name)
        try:
            json.dump(data, out, ensure_ascii=False)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            out.close()
            temp.unlink(missing_ok=True)
            raise
    os.replace(temp,path)


def readonly(database):
    db = sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True)
    db.row_factory = sqlite3.Row
    return closing(db)


def identity(root):
    if not (root/"library.sqlite3").is_file():
        raise ValueError(f"找不到原存储库 {root}。请连接原磁盘后重试。")
    with readonly(root/"library.sqlite3") as db:
        return dict(db.execute("SELECT library_id,instance_id,name FROM library_identity").fetchone())


def object_directories(db, root):
    paths = [root/"objects"]
    for row in db.execute("SELECT * FROM storage_roots WHERE purpose='managed'"):
        try:
            paths.append(mounted(row)/"objects")
        except Problem:
            continue
    return paths


def find_object(paths, digest):
    for directory in paths:
        path = directory/digest[:2]/digest
        if path.is_file():
            return path
    raise ValueError("无法读取原素材文件 "+digest[:12]+"。请检查存储磁盘。")


def save_runtime(base, folder):
    if sys.platform == "win32":
        shutil.copy2(base/"AssetTeam.exe",folder/"AssetTeam.exe")
    else:
        active = base/".lancove-updates"/"current"
        current = active.resolve() if active.is_dir() else base
        shutil.copytree(current/"lib",folder/"lib")
        shutil.copy2(current/"start.py",folder/"start.py")


def legacy_desktop_checkpoint(home, install, previous, old_version, current):
    """Bridge installers that predate per-library update receipts, before desktop starts."""
    from .updates import Updater, snapshot
    preferences = home/"desktop.json"
    if not preferences.is_file():
        return
    # A stale shortcut is not a live database. Retain the previous executable
    # even when there is no source for a checkpoint. Never touch a replacement.
    from . import known_libraries
    try:
        saved = json.loads(preferences.read_text(encoding="utf-8-sig"))
        if (not isinstance(saved, dict) or not isinstance(saved.get("root"), str)
                or not Path(saved["root"]).is_absolute()):
            raise ValueError
        root = Path(saved["root"]).resolve()
        remembered = known_libraries.at_path(home, root)
        if not remembered:
            raise ValueError
        actual = identity(root)
        if any(row.get(k) and row[k] != actual[k]
               for row in (saved, remembered) for k in ("library_id", "instance_id")):
            raise ValueError
    except (OSError, ValueError, TypeError, sqlite3.Error):
        previous_dir = home / "updates"
        previous_dir.mkdir(parents=True, exist_ok=True)
        retained = Path(tempfile.mkdtemp(prefix="previous-", dir=previous_dir))
        shutil.copy2(previous, retained / "AssetTeam.exe")
        return
    home_updates=home/"updates"
    home_updates.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=f"{current}-",dir=home_updates))
    updater=Updater(home,current)
    updater.base=install.resolve()
    updater.desktop=True
    launch=dict(root=str(root),desktop=True,port=saved.get("port",8786),host=saved.get("bind","127.0.0.1"),
                shared=saved.get("shared",False),lan_browse=saved.get("lan_browse",True))
    record={"from":old_version,"to":current,"to_build":updater.build,"status":"pending","root":str(root),
            "identity":actual,"launch":launch,"checkpoint":str(folder),"started":time.time()}
    snapshot(root,home,folder)
    shutil.copy2(previous,folder/"AssetTeam.exe")
    atomic_json(folder/"checkpoint.json",record)
    verify(folder,root)
    atomic_json(updater.profile_receipt(root,launch["host"],launch["port"]),record)


def verify(folder, root):
    record=json.loads((folder/"checkpoint.json").read_text(encoding="utf8"))
    current_identity = identity(root)
    if not root.samefile(record["root"]) or any(current_identity[k]!=record["identity"][k]
                                                              for k in ("library_id","instance_id")):
        raise ValueError("当前存储库与更新前不同。请打开 "+record["root"])
    with readonly(root/"library.sqlite3") as db, readonly(folder/"library.sqlite3") as old:
        if db.execute("PRAGMA quick_check").fetchone()[0]!="ok":
            raise ValueError("存储库索引校验失败。")
        paths=object_directories(db,root)
        # Check each old version/file by stable identity, not just aggregate counts.
        previous = list(old.execute("SELECT version,ordinal,digest,size FROM files"))
        current = {tuple(row) for row in db.execute("SELECT version,ordinal,digest,size FROM files")}
        if any(tuple(row) not in current for row in previous):
            raise ValueError("原版本或附件记录不完整。")
        for digest,size in {(r["digest"],r["size"]) for r in previous}:
            if find_object(paths,digest).stat().st_size!=size:
                raise ValueError("素材文件大小与原记录不符。")
        for table in ("assets","works","versions","work_versions"):
            before={r[0] for r in old.execute("SELECT id FROM "+table)}
            after={r[0] for r in db.execute("SELECT id FROM "+table)}
            if not before<=after:
                raise ValueError("原资产、作品或版本记录不完整。")
        for row in old.execute("""SELECT f.digest FROM files f JOIN versions v ON f.version=v.id
                                  JOIN media m ON v.asset=m.asset WHERE m.kind='scene' AND f.ordinal=0"""):
            data=find_object(paths,row[0]).read_bytes()
            if hashlib.sha256(data).hexdigest()!=row[0]:
                raise ValueError("原场景清单校验失败。")
            for item in json.loads(data)["instances"]:
                if not db.execute("SELECT 1 FROM files f JOIN versions v ON f.version=v.id "
                                  "WHERE v.asset=? AND f.version=? AND f.ordinal=?",
                                  (item["asset"],item["version"],item["ordinal"])).fetchone():
                    raise ValueError("原场景引用的模型版本缺失。")
        if previous:
            sample=min(previous,key=lambda file:file["size"])
            with find_object(paths,sample["digest"]).open("rb") as stream:
                if digest_stream(stream)[0]!=sample["digest"]:
                    raise ValueError("原素材读取校验失败。")


def recover(folder):
    record=json.loads((folder/"checkpoint.json").read_text(encoding="utf8"))
    keys=read_snapshot(folder/"library.sqlite3")
    target=folder/"恢复的存储库"
    if target.exists():
        raise ValueError("恢复副本已经存在，请打开 "+str(target))
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        staged=Path(temporary)/"library"
        staged.mkdir()
        shutil.copy2(folder/"library.sqlite3",staged/"library.sqlite3")
        with readonly(staged/"library.sqlite3") as db:
            paths=object_directories(db,Path(record["root"]))
        for digest in keys:
            dest=staged/"objects"/digest[:2]/digest
            dest.parent.mkdir(parents=True,exist_ok=True)
            with find_object(paths,digest).open("rb") as src, dest.open("xb") as out:
                if digest_stream(src,out)[0]!=digest:
                    raise ValueError("素材校验失败，恢复未完成。")
        with closing(sqlite3.connect(staged/"library.sqlite3")) as db:
            db.execute("UPDATE storage_roots SET location=NULL,enabled=0")
            db.execute("UPDATE library_identity SET instance_id=?,name=name||' · 更新前副本'",(uuid.uuid4().hex,))
            db.execute("UPDATE maintenance_jobs SET state='cancelled' WHERE state IN ('running','pausing','paused')")
            db.execute("DELETE FROM write_barrier")
            db.commit()
        staged.rename(target)
    return target


def recovery_running(url,target,version):
    try:
        with urlopen(url+"/api/v1/info",timeout=1) as response:
            info=json.load(response)
        return info.get("version")==version and Path(info["root"]).resolve()==target.resolve()
    except (OSError,ValueError,KeyError,TypeError):
        return False


def open_recovered(folder):
    target=folder/"恢复的存储库"
    if not target.is_dir():
        target=recover(folder)
    command=([str(folder/"AssetTeam.exe")] if sys.platform=="win32" else
             [sys.executable,"-I",str(folder/"start.py")])
    version=json.loads((folder/"checkpoint.json").read_text(encoding="utf8"))["from"]
    session=folder/"recovered-port.json"
    if session.is_file():
        port=json.loads(session.read_text(encoding="utf8"))["port"]
        url=f"http://127.0.0.1:{int(port)}"
        if recovery_running(url,target,version):
            webbrowser.open(url+"/library/")
            return target
    with socket.socket() as probe:
        probe.bind(("127.0.0.1",0))
        port=probe.getsockname()[1]
    url=f"http://127.0.0.1:{port}"
    child=subprocess.Popen(command+["serve","--no-browser","--data-dir",str(target),
                                    "--host","127.0.0.1","--port",str(port)],
                           env=dict(os.environ,PYINSTALLER_RESET_ENVIRONMENT="1"),close_fds=True)
    atomic_json(session,{"port":port,"pid":child.pid})
    deadline=time.monotonic()+45
    while child.poll() is None and time.monotonic()<deadline:
        if recovery_running(url,target,version):
            webbrowser.open(url+"/library/")
            return target
        time.sleep(.25)
    raise ValueError("恢复副本已保存，但旧程序未确认启动："+str(target))
