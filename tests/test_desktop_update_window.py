"""Regression coverage for the desktop update assistant and per-installation handoff."""

import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

try:
    import tkinter as tk
except ImportError:
    tk = None

from assetlibrary import desktop_update_window as ui


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.updater = SimpleNamespace(
            home=self.home,
            base=self.home / "program",
            current="1.8.4",
            receipt_path=self.home / "update-desktop.json",
        )
        self.path = ui._session_file(self.updater)
        self.path.parent.mkdir(parents=True)
        self.task = {
            "id": "a" * 32,
            "version": "1.8.4",
            "root": str(self.home / "Original library"),
            "receipt": str(self.updater.receipt_path),
            "started": time.time() - 60,
        }

    def receipt(self, **changes):
        checkpoint = self.home / "updates" / "candidate"
        checkpoint.mkdir(parents=True, exist_ok=True)
        record = {
            "task_id": self.task["id"],
            "to": "1.8.4",
            "root": self.task["root"],
            "checkpoint": str(checkpoint),
            "status": "pending",
        }
        record.update(changes)
        ui.atomic_json(self.updater.receipt_path, record)
        return checkpoint

    def test_scoped_evidence_and_installer_result(self):
        folder = self.receipt()
        for encoding in ("ascii", "utf-16", "utf-16-le"):
            with self.subTest(encoding=encoding):
                (folder / "installer-result.txt").write_bytes("32\r\n".encode(encoding))
                record, code, result_at = ui._evidence(self.task)
                self.assertIsInstance(result_at, float)
                self.assertEqual(code, 32)
                self.assertEqual(ui._view({}, {}, self.task, record, code, False), "failed")
        self.receipt(task_id="b" * 32)
        self.assertEqual(ui._evidence(self.task), ({}, None, None))
        self.receipt(checkpoint=str(self.home / "other-project"))
        self.assertEqual(ui._evidence(self.task), ({}, None, None))
        self.receipt(root="different library")
        self.assertEqual(ui._evidence(self.task), ({}, None, None))

    def test_outcomes_without_service(self):
        for data, code, expected in (
            ({}, None, "progress"),
            ({"status": "pending"}, 0, "verifying"),
            ({"status": "verified"}, 0, "verified"),
            ({}, 3010, "reboot"),
        ):
            self.assertEqual(ui._view({}, {}, self.task, data, code, False), expected)
        self.task["started"] -= 601
        self.assertEqual(ui._view({"state": "restarting"}, {}, self.task, {}, None, False), "unconfirmed")

    def test_only_a_verified_download_enters_preflight(self):
        found = {"state": "available", "installable": True}
        self.assertEqual(ui._view(found, {"state": "ready"}, {}, {}, None, True), "download")
        self.assertEqual(ui._view(dict(found, package_ready=True), {}, {}, {}, None, True), "precheck")
        self.assertEqual(ui._view({"state": "error", "phase": "downloading"}, {}, {}, {}, None, True), "download_error")

    def test_verification_wait_starts_at_successful_installer_exit(self):
        self.task["started"] = 500
        folder = self.receipt()
        result = folder / "installer-result.txt"
        result.write_text("0", encoding="ascii")
        os.utime(result, (6000, 6000))
        record, code, result_at = ui._evidence(self.task)
        self.assertEqual(result_at, 6000)

        def view(seconds, status=None):
            return ui._view(
                status or {},
                {},
                self.task,
                record,
                code,
                bool(status),
                now=6000 + seconds,
                result_at=result_at,
            )

        self.assertEqual(view(0), "verifying")
        self.assertEqual(view(ui.VERIFY_WAIT_SECONDS - 1), "verifying")
        self.assertEqual(view(ui.VERIFY_WAIT_SECONDS), "partial")
        self.assertEqual(view(1, {"recovery": True, "current": self.task["version"]}), "partial")
        record["status"] = "verified"
        self.assertEqual(view(2), "verified")

    def test_retry_only_matching_pending_target_once(self):
        ui.atomic_json(self.path.with_name("task.json"), self.task)
        self.receipt()

        def retry(identity):
            ui.atomic_json(self.path.with_name("retry.json"), {"id": identity})
            return ui.consume_assistant_retry(self.updater)

        self.assertFalse(retry("b" * 32))
        self.assertTrue(retry(self.task["id"]))
        self.assertFalse(ui.consume_assistant_retry(self.updater))
        self.receipt(status="verified")
        self.assertFalse(retry(self.task["id"]))

    def test_same_install_owned_once_distinct_installs_independent(self):
        other = ui._session_file(SimpleNamespace(home=self.home, base=self.home / "second")).parent
        other.mkdir(parents=True)
        with (
            ui._single_instance(self.path.parent) as first,
            ui._single_instance(self.path.parent) as second,
            ui._single_instance(other) as distinct,
        ):
            self.assertEqual((first, second, distinct), (True, False, True))
        with ui._single_instance(self.path.parent) as released:
            self.assertTrue(released)

    def test_stage_executable_outside_installation(self):
        program = self.home / "program" / "AssetTeam.exe"
        program.parent.mkdir()
        program.write_bytes(b"test executable")
        command = ui._command(self.path.parent, program)
        helper = Path(command[0])
        self.assertFalse(helper.is_relative_to(program.parent))
        self.assertEqual(helper.read_bytes(), program.read_bytes())
        self.assertEqual(ui._command(self.path.parent, program), command)

    def test_transport_never_writes_to_network_or_wrong_library(self):
        for address in (
            "https://example.org/",
            "http://127.0.0.1:81@localhost/",
            "http://127.0.0.1:80/other",
            "file:///temp",
        ):
            with self.subTest(address=address), self.assertRaises((OSError, ValueError)):
                ui._request({"url": address}, "check")
        events = []

        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send_json(self, value, status=200):
                raw = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                events.append(self.path)
                self.send_json({"error": "Recovery is required"}, 503)

            def do_POST(self):
                data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                identity = self.headers.get("X-Library-Instance")
                events.append((self.path, self.headers["X-Library-Request"], identity, data["action"]))
                if identity != "correct":
                    self.send_json({"error": "Library identity changed"}, 409)
                    return
                self.send_json({"state": data["action"]})

        server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        config = {"url": f"http://127.0.0.1:{server.server_port}/", "instance": "other"}
        with self.assertRaisesRegex(ValueError, "identity"):
            ui._request(config, "install", version="1.8.4")
        self.assertEqual(events, [("/api/updates", "1", "other", "install")])
        config["instance"] = "correct"
        for action in ("check", "verify", "recover"):
            self.assertEqual(ui._request(config, action), {"state": action})
            self.assertEqual(events[-1], ("/api/updates", "1", "correct", action))
        self.assertNotIn("/api/v1/info", events)

    @unittest.skipIf(tk is None, "Tk is unavailable")
    def test_native_window_transitions_and_offline_result(self):
        try:
            win = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(win.destroy)
        config = {
            "language": "zh-CN",
            "url": "http://127.0.0.1:1/",
            "current": "1.8.3",
            "name": "MediaLibrary",
            "root": self.task["root"],
            "receipt": self.task["receipt"],
            "status": {},
        }
        ui.atomic_json(self.path, config)
        window = ui.Assistant(win, self.path)
        for scheduled in win.tk.call("after", "info"):
            win.after_cancel(scheduled)
        # Deterministic rendering with the real Tk geometry, widgets and keyboard focus.
        window.status = {"current": "1.8.3", "state": "checking"}
        window.draw()
        win.update()
        self.assertEqual(window.head["text"], "正在检查更新…")
        self.assertFalse(window.track_frame.winfo_ismapped())
        self.assertFalse(window.primary.winfo_ismapped())
        self.assertNotIn("MediaLibrary", window.copy.get("1.0", "end"))
        window.status = {"current": "1.8.3", "state": "available", "latest": "1.8.4", "installable": True, "package_ready": True}
        window.preflight = {
            "state": "blocked",
            "owners": [
                {
                    "pid": 22,
                    "name": "AssetTeam",
                    "managed": False,
                    "services": [{"library_name": "饮料产线数字工厂", "host": "127.0.0.1", "port": 18936}],
                }
            ],
        }
        window.draw()
        win.update()
        self.assertIn("饮料产线数字工厂", window.head["text"])
        self.assertEqual(window.primary["text"], "重新检查")
        self.assertIn("18936", window.copy.get("1.0", "end"))
        self.assertGreater(window.primary.winfo_width(), 50)
        self.assertLessEqual(
            window.primary.winfo_rootx() + window.primary.winfo_width(), win.winfo_rootx() + win.winfo_width()
        )
        with patch.object(window, "submit") as submit:
            window.primary.invoke()
            submit.assert_called_once_with("preflight")
        # A response captured from the previous library cannot arm the install button.
        window.status = dict(window.status, package_ready=False)
        window.config["instance"] = "new-library"
        window.config["name"] = "New library"
        window.inbox.put(("preflight", dict(window.status, package_ready=True, preflight={"state": "ready"}),
                          {}, None, {"instance": "previous-library"}))
        window.next_config = time.monotonic() + 100
        with patch.object(window, "submit"):
            window.tick()
        for cb in win.tk.splitlist(win.tk.call("after", "info")):
            win.after_cancel(cb)
        self.assertEqual(window.view, "download")
        self.assertNotIn("New library", window.copy.get("1.0", "end"))
        self.assertFalse(window.track_frame.winfo_ismapped())

        window.task = self.task
        window.online = False
        window.code = 0
        window.result_at = time.time() - ui.VERIFY_WAIT_SECONDS - 1
        window.lang = "en"
        window.draw()
        self.assertEqual(window.primary["text"], "Retry opening library")
        self.assertIn(window.task["root"], window.copy.get("1.0", "end"))
        window.record = {"status": "verified"}
        window.draw()
        self.assertEqual(window.primary["text"], "Done")
        self.assertNotEqual(window.later.winfo_manager(), "pack")

    def test_expired_or_changed_install_permit_cannot_launch(self):
        config = dict(instance="source-id", root=self.task["root"], url="http://127.0.0.1:1/")
        version = "1.8.5"
        with patch.object(ui.time, "time", return_value=2000):
            request_id = ui._publish_show(self.path, config, version)
            request = ui._read(self.path.with_name("show.json"))
            self.assertEqual(request["id"], request_id)
        with patch.object(ui.time, "time", return_value=2100):
            self.assertIsNone(ui._take_intent(self.path, request, config))
        for change in ({"instance": "next"}, {"root": "other"}, {"url": "http://127.0.0.1:2/"}):
            ui._publish_show(self.path, config, version)
            request = ui._read(self.path.with_name("show.json"))
            self.assertIsNone(ui._take_intent(self.path, request, dict(config, **change)))
            self.assertIsNone(ui._take_intent(self.path, request, config))

    @unittest.skipIf(tk is None, "Tk is unavailable")
    def test_explicit_panel_install_requires_live_matching_preflight_once(self):
        config = dict(instance="source-id", root=self.task["root"], current="1.8.4",
                      receipt=self.task["receipt"], url="http://127.0.0.1:1/", language="zh-CN")
        available = dict(state="available", latest="1.8.5", installable=True, package_ready=True)
        config["status"] = available
        ui.atomic_json(self.path, config)
        cases = (
            ("cold", {}, "ready", True), ("warm", {}, "ready", True), ("old-receipt", {}, "ready", True),
            ("restart", {}, "ready", False), ("blocked", {}, "blocked", False),
            ("unstaged", {"package_ready": False}, "ready", False),
            ("different-version", {"latest": "1.8.6"}, "ready", False),
            ("switched", {}, "ready", False), ("normal-open", {}, "ready", False),
        )
        for case, state, result, should_install in cases:
            with self.subTest(case):
                ui.atomic_json(self.path, config)
                self.path.with_name("task.json").unlink(missing_ok=True)
                self.path.with_name("show.json").unlink(missing_ok=True)
                if case == "old-receipt":
                    ui.atomic_json(self.path.with_name("task.json"), self.task)
                    self.receipt(status="verified")
                version = None if case == "normal-open" else "1.8.5"
                request_id = None if case == "warm" else ui._publish_show(self.path, config, version)
                try:
                    win = tk.Tk()
                except tk.TclError as exc:
                    self.skipTest(str(exc))
                requests = []
                def serve(candidate, action=None, **fields):
                    requests.append((action, candidate["instance"], fields))
                    live = dict(available, **state)
                    if action == "preflight":
                        if case == "switched":
                            ui.atomic_json(self.path, dict(config, instance="other"))
                        return dict(live, preflight={"state": result})
                    if action == "install":
                        return dict(live, state="installing", task_id=fields["task_id"])
                    return live
                try:
                    with patch.object(ui, "_request", side_effect=serve):
                        helper = ui.Assistant(win, self.path, launch_request=None if case == "restart" else request_id)
                        if case == "warm":
                            ui._publish_show(self.path, config, version)
                        def advance(condition):
                            limit = time.monotonic() + 5
                            while time.monotonic() < limit:
                                win.update()
                                if condition():
                                    return
                                time.sleep(.01)
                            self.fail(f"{case}: timed out; requests={requests}, view={helper.view}")
                        if should_install:
                            advance(lambda: helper.view == "progress" and not helper.busy and helper.task.get("version") == version)
                        else:
                            advance(lambda: any(action=="preflight" for action, *_ in requests) and not helper.busy)
                        installs = [fields for action, instance, fields in requests if action=="install" and instance=="source-id"]
                        self.assertEqual(len(installs), int(should_install))
                        if installs:
                            self.assertEqual(next(a for a, *_ in requests if a), "preflight")
                            self.assertEqual(installs[0]["version"], version)
                            self.assertTrue(installs[0]["require_prepared"])
                            self.assertIsNone(ui._take_intent(self.path, ui._read(self.path.with_name("show.json")), config))
                        helper.language_buttons["en"].invoke()
                        self.assertEqual(helper.lang, "en")
                        helper.language_buttons["zh-CN"].invoke()
                        self.assertEqual(helper.lang, "zh-CN")
                finally:
                    for callback in win.tk.splitlist(win.tk.call("after", "info")):
                        win.after_cancel(callback)
                    win.destroy()

    @unittest.skipIf(tk is None, "Tk is unavailable")
    def test_download_then_install_through_blocker_to_verified_receipt(self):
        try:
            win = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(win.destroy)
        config = {
            "language": "en",
            "url": "http://127.0.0.1:1/",
            "current": "1.8.3",
            "root": self.task["root"],
            "receipt": self.task["receipt"],
            "status": {"current": "1.8.3", "state": "available", "installable": True, "latest": "1.8.4"},
        }
        ui.atomic_json(self.path, config)
        staged = False
        ready = False
        offline = False
        calls = []

        def serve(config_used, action=None, **fields):
            nonlocal staged
            calls.append(action)
            if offline:
                raise ConnectionError("Service offline")
            if action == "download":
                self.assertEqual(fields, {"version": "1.8.4"})
                staged = True
                return dict(config["status"], state="downloading", phase="downloading", downloaded_bytes=1024, total_bytes=2048)
            result = dict(config["status"], package_ready=staged)
            if action == "preflight":
                result["preflight"] = {"state": "ready" if ready else "blocked", "owners": []}
            if action == "install":
                result.update(state="installing", task_id=fields["task_id"])
            return result

        def wait(condition):
            deadline = time.monotonic() + 6
            while not condition() and time.monotonic() < deadline:
                win.update()
                time.sleep(0.02)
            self.assertTrue(condition())

        with patch.object(ui, "_request", side_effect=serve):
            window = ui.Assistant(win, self.path)
            wait(lambda: window.view == "download" and not window.busy)
            self.assertNotIn("preflight", calls)
            self.assertEqual(window.primary["text"], "Download 1.8.4")
            window.primary.invoke()
            wait(lambda: window.view == "downloading")
            self.assertIn("50%", window.copy.get("1.0", "end"))
            self.assertEqual(str(window.track[0][0]["bg"]), "#214fd2")
            self.assertFalse(self.path.with_name("task.json").exists())
            wait(lambda: window.view == "blocked" and not window.busy)
            self.assertNotIn("install", calls)
            ready = True
            window.primary.invoke()
            wait(lambda: window.view == "ready" and not window.busy)
            self.assertEqual(window.primary["text"], "Install and reopen library")
            self.assertEqual(str(window.track[1][0]["bg"]), "#214fd2")
            window.primary.invoke()
            wait(lambda: window.view == "progress" and bool(window.task))
            self.assertEqual(calls.count("install"), 1)
            self.assertEqual(calls.count("download"), 1)
            self.task = ui._read(self.path.with_name("task.json"))
            folder = self.receipt()
            (folder / "installer-result.txt").write_bytes(b"0")
            window.task["started"] -= 1800
            offline = True
            wait(lambda: window.view == "verifying" and not window.online)
            self.assertEqual(str(window.track[3][0]["bg"]), "#214fd2")
            installed_at = time.time() - ui.VERIFY_WAIT_SECONDS - 1
            os.utime(folder / "installer-result.txt", (installed_at, installed_at))
            wait(lambda: window.view == "partial" and not window.online)
            window.primary.invoke()
            wait(lambda: ui._read(self.path.with_name("retry.json")).get("id") == self.task["id"])
            self.receipt(status="verified")
            wait(lambda: window.view == "verified")
            self.assertEqual(window.primary["text"], "Done")
            for scheduled in win.tk.splitlist(win.tk.call("after", "info")):
                win.after_cancel(scheduled)


if __name__ == "__main__":
    unittest.main()
