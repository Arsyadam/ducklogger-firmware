"""Host test: CH9350 frame bytes -> keys -> log string (no hardware)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))


class FakeCaps:
    caps_lock = False


class KeyboardPipelineTests(unittest.TestCase):
    def test_frame_to_log_letter(self):
        from logger import Log

        log = Log(1000, FakeCaps())
        frame = bytearray([0x57, 0xAB, 0x01, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00])
        keys = [k for k in frame[5:11] if k != 0]
        press = log.add([], keys)
        self.assertEqual(press, "a")

    def test_state01_space_key_packet(self):
        from uart_buffer import _hid_from_state01_payload, _pack_keyboard_hid

        # ElectroDragon wiki: space pressed — 57 AB 88 0B 10 00 00 2C ...
        payload = bytes([0x10, 0x00, 0x00, 0x2C, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x2C])
        frame = _hid_from_state01_payload(0x0B, payload)
        self.assertIsNotNone(frame)
        self.assertEqual(frame[5], 0x2C)

    def test_pack_hid(self):
        from uart_buffer import _pack_keyboard_hid

        f = _pack_keyboard_hid(bytes([0, 0, 4, 0, 0, 0, 0, 0]))
        self.assertEqual(f[2], 0x01)
        self.assertEqual(f[5], 4)


if __name__ == "__main__":
    unittest.main()