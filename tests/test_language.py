import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from assetlibrary.desktop_language import LanguagePreference
from assetlibrary.updates import Updater
from assetlibrary.web import create_app


class LanguageTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.preference = LanguagePreference(self.root)
        self.preference.set("zh-CN")
        self.updater = Updater(self.root)
        self.updater.language_preferences = self.preference
        self.updater.open_settings = lambda: None

    def test_local_owner_and_persistence(self):
        client = create_app(self.root / "library", updater=self.updater).test_client()
        endpoint = "http://127.0.0.1/api/v1/desktop/language"
        self.assertEqual(client.get(endpoint).json, {"language": "zh-CN"})
        headers = {"X-Library-Request": "1", "Origin": "http://127.0.0.1"}
        self.assertEqual(client.post(endpoint, json={"language": "en"}, headers=headers).json, {"language": "en"})
        self.assertEqual(LanguagePreference(self.root).language, "en")
        self.assertEqual(client.post(endpoint, json={"language": "fr"}, headers=headers).status_code, 400)
        self.assertEqual(self.preference.language, "en")
        with patch("assetlibrary.desktop_language.os.replace", side_effect=PermissionError):
            response = client.post(endpoint, json={"language":"zh-CN"}, headers=headers)
        self.assertGreaterEqual(response.status_code, 400)
        self.assertEqual(LanguagePreference(self.root).language, "en")
        self.assertEqual(self.preference.language, "en")

    def test_guest_cannot_change_host_language(self):
        client = create_app(self.root / "shared", shared=True, host="192.168.1.2", lan_browse=True, updater=self.updater).test_client()
        response = client.post("/api/v1/desktop/language", base_url="http://192.168.1.2",
                               environ_base={"REMOTE_ADDR":"192.168.1.3"},
                               headers={"X-Library-Request":"1"},json={"language":"en"})
        self.assertEqual(response.status_code,403)
        self.assertEqual(self.preference.language,"zh-CN")

    def test_web_errors_use_preference_and_keep_protocol_fields(self):
        client = create_app(self.root / "library", updater=self.updater).test_client()
        route = "/api/v1/assets/missing"
        english = client.get(route, headers={"Accept-Language":"en"})
        self.assertEqual(english.status_code,404)
        self.assertEqual(english.json["error"],"Asset not found.")
        client.set_cookie("lancove_language","zh-CN")
        chinese = client.get(route, headers={"Accept-Language":"en"})
        self.assertEqual(chinese.status_code,english.status_code)
        self.assertEqual(chinese.json["error"],"找不到这件素材。")
        self.assertEqual(set(chinese.json),set(english.json))
