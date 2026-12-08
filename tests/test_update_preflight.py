import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from assetlibrary import update_preflight as preflight


@unittest.skipUnless(os.name == "nt", "Windows Restart Manager integration")
class WindowsPreflightTest(unittest.TestCase):
    def test_real_image_lock_before_and_after_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "temporary host.exe"
            shutil.copy2(os.environ["COMSPEC"], image)
            self.assertEqual(preflight.inspect_update(image)["state"], "ready")
            with subprocess.Popen([str(image), "/D", "/Q"], stdin=subprocess.PIPE,
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                  creationflags=subprocess.CREATE_NO_WINDOW) as process:
                try:
                    found = preflight.inspect_update(image)
                    self.assertEqual(found["state"], "blocked", found)
                    self.assertIn(process.pid, [owner["pid"] for owner in found["owners"]])
                    self.assertTrue(all(not owner["managed"] for owner in found["owners"]))
                    allowed = preflight.inspect_update(image, managed_pids=[process.pid])
                    self.assertEqual(allowed["state"], "ready", allowed)
                finally:
                    process.communicate(b"exit\r\n", timeout=10)
            self.assertEqual(preflight.inspect_update(image)["state"], "ready")
            self.assertEqual(preflight.inspect_update(image.parent / "absent")["state"], "unknown")

    def test_port_and_library_metadata_from_a_real_local_listener(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/api/v1/info":
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"library_name": "Fixture", "instance_id": "abc"}).encode())

            def log_message(self, *args):
                pass

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            worker = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .03})
            worker.start()
            try:
                self.assertIn(server.server_address, preflight._listeners()[os.getpid()])
                self.assertEqual(preflight._library_at(*server.server_address),
                                 {"library_name": "Fixture", "instance_id": "abc"})
            finally:
                server.shutdown()
                worker.join()
