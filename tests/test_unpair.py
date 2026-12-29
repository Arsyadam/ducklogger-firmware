import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from unpair import PAIRING_SETTINGS, write_pairing_settings  # noqa: E402


class UnpairTests(unittest.TestCase):
    def test_write_pairing_settings_clears_cloud_and_wifi(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
            json.dump(
                {
                    "mode": "sta",
                    "ssid": "Rumah",
                    "password": "secret",
                    "device_id": "abc",
                    "device_secret": "xyz",
                    "api_base": "https://example.test",
                    "poll_ms": 1500,
                },
                handle,
            )
            path = handle.name
        write_pairing_settings(path)
        with open(path, encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(saved, PAIRING_SETTINGS)
        self.assertEqual(saved["device_id"], "")
        self.assertEqual(saved["ssid"], "")
        self.assertEqual(saved["mode"], "ap")


if __name__ == "__main__":
    unittest.main()
