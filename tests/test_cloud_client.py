"""Host tests for cloud log upload edge cases."""

import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))


class CloudClientPushTests(unittest.TestCase):
    def test_push_log_accepts_409_duplicate(self):
        import cloud_client

        settings = mock.Mock(device_id="id", device_secret="sec", api_base="https://example.test")
        with mock.patch.object(cloud_client, "_request", return_value=(409, "Duplicate seq")):
            self.assertTrue(cloud_client.push_log(settings, "hi", 1))

    def test_push_log_rejects_other_errors(self):
        import cloud_client

        settings = mock.Mock(device_id="id", device_secret="sec", api_base="https://example.test")
        with mock.patch.object(cloud_client, "_request", return_value=(500, "boom")):
            self.assertFalse(cloud_client.push_log(settings, "hi", 1))


if __name__ == "__main__":
    unittest.main()