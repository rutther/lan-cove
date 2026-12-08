"""Regression coverage for the desktop update assistant and per-installation handoff."""
import json
import os
import tempfile
import threading
import time
import tkinter as tk
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from assetlibrary import desktop_update_window as ui


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.updater = SimpleNamespace(home=self.home, base=self.home/"program", current="1.8.4",
                                       receipt_path=self.home/"update-desktop.json")
        self.path = ui._session_file(self.updater)
        self.path.parent.mkdir(parents=True)
        self.task = dict(id="a"*32, version="1.8.4", root=str(self.home/"Original library"),
                         receipt=str(self.updater.receipt_path), started=time.time()-60)

    def receipt(self, **changes):
        checkpoint=self.home/"updates"/"candidate"
        checkpoint.mkdir(parents=True,exist_ok=True)
        record=dict(task_id=self.task["id"],to="1.8.4",root=self.task["root"],
                    checkpoint=str(checkpoint),status="pending")
        record.update(changes)
        ui.atomic_json(self.updater.receipt_path,record)
        return checkpoint

    def test_scoped_evidence_and_installer_result(self):
        folder=self.receipt()
        for encoding in ("ascii","utf-16","utf-16-le"):
            with self.subTest(encoding=encoding):
                (folder/"installer-result.txt").write_bytes("32\r\n".encode(encoding))
                record,code=ui._evidence(self.task)
                self.assertEqual(code,32)
                self.assertEqual(ui._view({}, {}, self.task, record, code, False),"failed")
        self.receipt(task_id="b"*32)
        self.assertEqual(ui._evidence(self.task),({},None))
        self.receipt(checkpoint=str(self.home/"other-project"))
        self.assertEqual(ui._evidence(self.task),({},None))
        self.receipt(root="different library")
        self.assertEqual(ui._evidence(self.task),({},None))

    def test_outcomes_without_service(self):
        for data,code,expected in (({},None,"progress"),({"status":"pending"},0,"partial"),
                                    ({"status":"verified"},0,"verified"),({},3010,"reboot")):
            self.assertEqual(ui._view({}, {}, self.task, data, code, False),expected)
        self.task["started"]-=601
        self.assertEqual(ui._view({"state":"restarting"}, {}, self.task, {}, None,False),"unconfirmed")

    def test_retry_only_matching_pending_target_once(self):
        ui.atomic_json(self.path.with_name("task.json"),self.task)
        self.receipt()
        def retry(identity):
            ui.atomic_json(self.path.with_name("retry.json"),{"id":identity})
            return ui.consume_assistant_retry(self.updater)
        self.assertFalse(retry("b"*32))
        self.assertTrue(retry(self.task["id"]))
        self.assertFalse(ui.consume_assistant_retry(self.updater))
        self.receipt(status="verified")
        self.assertFalse(retry(self.task["id"]))

    def test_same_install_owned_once_distinct_installs_independent(self):
        other=ui._session_file(SimpleNamespace(home=self.home,base=self.home/"second")).parent
        other.mkdir(parents=True)
        with ui._single_instance(self.path.parent) as first:
            with ui._single_instance(self.path.parent) as second, ui._single_instance(other) as distinct:
                self.assertEqual((first,second,distinct),(True,False,True))
        with ui._single_instance(self.path.parent) as released:
            self.assertTrue(released)

    def test_stage_executable_outside_installation(self):
        program=self.home/"program"/"AssetTeam.exe"
        program.parent.mkdir()
        program.write_bytes(b"test executable")
        command=ui._command(self.path.parent,program)
        helper=Path(command[0])
        self.assertFalse(helper.is_relative_to(program.parent))
        self.assertEqual(helper.read_bytes(),program.read_bytes())
        self.assertEqual(ui._command(self.path.parent,program),command)

    def test_transport_never_writes_to_network_or_wrong_library(self):
        for address in ("https://example.org/", "http://127.0.0.1:81@localhost/",
                        "http://127.0.0.1:80/other","file:///temp"):
            with self.subTest(address=address), self.assertRaises((OSError, ValueError)):
                ui._request({"url":address},"check")
        events=[]
        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def send_json(self,value):
                raw=json.dumps(value).encode()
                self.send_response(200)
                self.send_header("Content-Type","application/json")
                self.send_header("Content-Length",str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            def do_GET(self):
                events.append(self.path)
                self.send_json({"instance_id":"correct"})
            def do_POST(self):
                events.append((self.path,self.headers["X-Library-Request"],
                               json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self.send_json({"state":"checking"})
        server=ThreadingHTTPServer(("127.0.0.1",0),Endpoint)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        config={"url":f"http://127.0.0.1:{server.server_port}/","instance":"other"}
        with self.assertRaisesRegex(ValueError,"identity"):
            ui._request(config,"install",version="1.8.4")
        self.assertEqual(events,["/api/v1/info"])
        config["instance"]="correct"
        self.assertEqual(ui._request(config,"check"),{"state":"checking"})
        self.assertEqual(events[-1],("/api/updates","1",{"action":"check"}))

    def test_native_window_transitions_and_offline_result(self):
        try:
            win=tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.addCleanup(win.destroy)
        config=dict(language="zh-CN",url="http://127.0.0.1:1/",current="1.8.3",name="MediaLibrary",
                    root=self.task["root"],receipt=self.task["receipt"],status={})
        ui.atomic_json(self.path,config)
        window=ui.Assistant(win,self.path)
        for scheduled in win.tk.call("after","info"):
            win.after_cancel(scheduled)
        # Deterministic rendering with the real Tk geometry, widgets and keyboard focus.
        window.status={"current":"1.8.3","state":"available","latest":"1.8.4","installable":True}
        window.preflight={"state":"blocked","owners":[{"pid":22,"name":"AssetTeam","managed":False,
                          "services":[{"library_name":"饮料产线数字工厂","host":"127.0.0.1","port":18936}]}]}
        window.draw()
        win.update()
        self.assertIn("饮料产线数字工厂",window.head["text"])
        self.assertEqual(window.primary["text"],"重新检查")
        self.assertIn("18936",window.copy.get("1.0","end"))
        self.assertGreater(window.primary.winfo_width(),50)
        self.assertLessEqual(window.primary.winfo_rootx()+window.primary.winfo_width(),
                             win.winfo_rootx()+win.winfo_width())
        with patch.object(window,"submit") as submit:
            window.primary.invoke()
            submit.assert_called_once_with("preflight")
        window.task=self.task
        window.online=False
        window.code=0
        window.lang="en"
        window.draw()
        self.assertEqual(window.primary["text"],"Retry opening library")
        self.assertIn(window.task["root"],window.copy.get("1.0","end"))
        window.record={"status":"verified"}
        window.draw()
        self.assertEqual(window.primary["text"],"Done")
        self.assertNotEqual(window.later.winfo_manager(),"pack")


if __name__=="__main__":
    unittest.main()
