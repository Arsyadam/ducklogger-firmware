import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from settings import Settings  # noqa: E402


class SettingsTests(unittest.TestCase):
    def test_cloud_fields_default_empty(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump({"ssid": "lab", "password": "x", "mode": "sta"}, handle)
            path = handle.name
        settings = Settings(path)
        self.assertEqual(settings.device_id, "")
        self.assertFalse(settings.cloud_enabled())

    def test_cloud_enabled_when_credentials_present(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(
                {
                    "ssid": "lab",
                    "password": "x",
                    "mode": "sta",
                    "device_id": "abc",
                    "device_secret": "secret",
                    "api_base": "http://192.168.1.10:8000/",
                    "poll_ms": 1500,
                },
                handle,
            )
            path = handle.name
        settings = Settings(path)
        self.assertTrue(settings.cloud_enabled())
        self.assertEqual(settings.api_base, "http://192.168.1.10:8000")
        self.assertEqual(settings.poll_ms, 1500)


if __name__ == "__main__":
    unittest.main()
