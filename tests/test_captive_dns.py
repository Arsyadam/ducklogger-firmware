import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from captive_dns import build_dns_response  # noqa: E402


def _query_for(name: str) -> bytes:
    tid = b"\xaa\xbb"
    flags = b"\x01\x00"
    counts = b"\x00\x01\x00\x00\x00\x00\x00\x00"
    parts = name.strip(".").split(".")
    qname = b"".join(bytes([len(p)]) + p.encode() for p in parts) + b"\x00"
    return tid + flags + counts + qname + b"\x00\x01\x00\x01"


class CaptiveDnsTests(unittest.TestCase):
    def test_answer_contains_ap_ip(self):
        query = _query_for("captive.apple.com")
        resp = build_dns_response(query, "192.168.4.1")
        self.assertGreaterEqual(len(resp), 12)
        self.assertTrue(resp.startswith(b"\xaa\xbb"))
        self.assertIn(bytes([192, 168, 4, 1]), resp[-4:])

    def test_short_query_returns_empty(self):
        self.assertEqual(build_dns_response(b"\x00\x01", "192.168.4.1"), b"")


if __name__ == "__main__":
    unittest.main()