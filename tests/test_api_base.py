import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from api_base import PROD_API_BASE, normalize_api_base, normalize_pairing_code  # noqa: E402


class ApiBaseTests(unittest.TestCase):
    def test_prod_aliases(self):
        self.assertEqual(normalize_api_base("https://ducklogger.apps.grok.bot"), PROD_API_BASE)
        self.assertEqual(normalize_api_base("http://ducklogger.apps.grok.bot"), PROD_API_BASE)
        self.assertEqual(normalize_api_base("ducklogger.apps.grok.bot"), PROD_API_BASE)

    def test_pairing_code(self):
        self.assertEqual(normalize_pairing_code(" ab-12 cd "), "AB12CD")

    def test_lan_http_unchanged(self):
        self.assertEqual(normalize_api_base("http://10.0.0.1:8001"), "http://10.0.0.1:8001")


if __name__ == "__main__":
    unittest.main()