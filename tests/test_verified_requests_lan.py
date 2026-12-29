import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from lan_http import is_lan_http_allowed  # noqa: E402


class LanHttpTests(unittest.TestCase):
    def test_private_ips_allowed(self):
        self.assertTrue(is_lan_http_allowed("10.0.0.176"))
        self.assertTrue(is_lan_http_allowed("192.168.4.2"))
        self.assertTrue(is_lan_http_allowed("127.0.0.1"))

    def test_public_host_blocked(self):
        self.assertFalse(is_lan_http_allowed("ducklogger.apps.grok.bot"))
        self.assertFalse(is_lan_http_allowed("8.8.8.8"))


if __name__ == "__main__":
    unittest.main()