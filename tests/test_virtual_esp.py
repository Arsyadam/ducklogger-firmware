import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from virtual_esp import load_settings  # noqa: E402


class VirtualEspSettingsTests(unittest.TestCase):
    def test_rejects_empty_credentials(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump({"device_id": "", "device_secret": "", "api_base": ""}, handle)
            path = Path(handle.name)
        with self.assertRaises(SystemExit):
            load_settings(path)

    def test_loads_real_fields(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
            json.dump(
                {
                    "device_id": "abc",
                    "device_secret": "secret",
                    "api_base": "http://localhost:8000/",
                    "poll_ms": 1500,
                },
                handle,
            )
            path = Path(handle.name)
        settings = load_settings(path)
        self.assertEqual(settings["api_base"], "http://localhost:8000")
        self.assertEqual(settings["poll_ms"], 1500)


if __name__ == "__main__":
    unittest.main()
