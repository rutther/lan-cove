"""Private, inherited-pipe connection to the Windows settings window."""

import json
import logging
import queue
import subprocess
import sys
import threading
from pathlib import Path

from .library import Problem

LOG = logging.getLogger(__name__)
_MAX_MESSAGE = 64 * 1024


class NativeSettings:
    def __init__(self, workspace, executable=None):
        self.workspace = workspace
        self.executable = executable or Path(__file__).with_name("static") / "LanCoveSettings.exe"
        if executable is None and not getattr(sys, "frozen", False) and not self.executable.is_file():
            self.executable = Path(__file__).resolve().parents[1] / "build" / "windows" / "settings" / self.executable.name
        self.requests = queue.SimpleQueue()
        self.process = None

    @property
    def available(self):
        return self.executable.is_file()

    @property
    def open(self):
        return self.process is not None and self.process.poll() is None

    def show(self, page=None):
        if self.open:
            self._send({"event": "show", "page": page})
            return
        self.close()
        args = [str(self.executable), "--private-pipe"]
        if page in ("updates", "libraries"):
            args.append(page)
        process = subprocess.Popen(
            args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="strict",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.process = process
        threading.Thread(target=self._read, args=(process,), name="LAN-COVE settings messages", daemon=True).start()

    def _read(self, process):
        try:
            for line in iter(lambda: process.stdout.readline(_MAX_MESSAGE + 1), ""):
                if len(line) > _MAX_MESSAGE or not line.endswith("\n"):
                    LOG.warning("Desktop settings sent an oversized message")
                    break
                message = json.loads(line)
                if isinstance(message, dict) and type(message.get("id")) is int:
                    self.requests.put((process, message))
        except (OSError, ValueError):
            LOG.warning("Desktop settings connection closed", exc_info=True)
        finally:
            process.stdout.close()

    def _send(self, message):
        try:
            process = self.process
            if process is not None and process.poll() is None:
                process.stdin.write(json.dumps(message, ensure_ascii=False, allow_nan=False) + "\n")
                process.stdin.flush()
        except (BrokenPipeError, OSError):
            LOG.info("Desktop settings window has closed")

    def drain(self):
        # Called only from the tray's UI loop. A closed window cannot apply a request.
        for _ in range(12):
            try:
                process, message = self.requests.get_nowait()
            except queue.Empty:
                return
            if process is not self.process or process.poll() is not None:
                continue
            request_id = message["id"]
            try:
                operation, body = message.get("operation"), message.get("body", {})
                if not isinstance(operation, str) or not isinstance(body, dict):
                    raise Problem("桌面请求格式无效。", 400)
                result = self.workspace.dispatch(operation, body)
                response = {"id": request_id, "result": result}
            except (Problem, OSError, ValueError) as exc:
                response = {"id": request_id, "error": self.workspace.preference.text(str(exc))}
            except Exception:
                LOG.exception("Desktop settings action failed")
                response = {"id": request_id, "error": self.workspace.preference.text("无法完成操作。")}
            self._send(response)

    def close(self):
        process, self.process = self.process, None
        if process is None:
            return
        process.stdin.close()
        if process.poll() is None:
            try:
                process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                process.terminate()
