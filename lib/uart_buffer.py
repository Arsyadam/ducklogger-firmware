import asyncio

# CH9350: state 2/3/4 uses 57 AB 01 + 8 bytes HID.
# State 0/1 uses 57 AB 88|83 + LEN + (SER + 8-byte HID + SN + CHK) or similar.


def _keyboard_ser(ser: int) -> bool:
    return (ser & 0x30) == 0x10


def _pack_keyboard_hid(eight: bytes) -> bytearray:
    frame = bytearray(11)
    frame[0] = 0x57
    frame[1] = 0xAB
    frame[2] = 0x01
    frame[3:11] = eight[:8]
    return frame


def _hid_from_state01_payload(length: int, payload: bytes) -> bytearray | None:
    if length < 0x0B or len(payload) < length:
        return None
    ser = payload[0]
    if not _keyboard_ser(ser):
        return None
    if length == 0x0B:
        return _pack_keyboard_hid(payload[1:9])
    if length >= 0x0C:
        return _pack_keyboard_hid(payload[2:10])
    return None


class UARTBuffer:
    def __init__(self, uart) -> None:
        self.uart = uart
        self._pending = bytearray()
        self.stats = {"cmd01": 0, "cmd88": 0, "cmd83": 0, "cmd82": 0, "other": 0, "keys": 0, "drop_ser": 0}

    async def _read_more(self) -> None:
        while not self.uart.any():
            await asyncio.sleep(0)
        self._pending.extend(self.uart.read(self.uart.any()))

    async def get_frame(self) -> bytearray:
        while True:
            while len(self._pending) < 3:
                await self._read_more()

            # Resync to 57 AB
            for drop in range(len(self._pending) - 2):
                if self._pending[drop] == 0x57 and self._pending[drop + 1] == 0xAB:
                    if drop:
                        self._pending = self._pending[drop:]
                    break
            else:
                self._pending = self._pending[-1:]
                continue

            cmd = self._pending[2]

            if cmd == 0x01:
                while len(self._pending) < 11:
                    await self._read_more()
                frame = bytearray(self._pending[:11])
                self._pending = self._pending[11:]
                self.stats["cmd01"] += 1
                self.stats["keys"] += 1
                return frame

            if cmd in (0x83, 0x88):
                while len(self._pending) < 4:
                    await self._read_more()
                length = self._pending[3]
                need = 4 + length
                while len(self._pending) < need:
                    await self._read_more()
                payload = bytes(self._pending[4:need])
                self._pending = self._pending[need:]
                self.stats["cmd88" if cmd == 0x88 else "cmd83"] += 1
                packed = _hid_from_state01_payload(length, payload)
                if packed:
                    self.stats["keys"] += 1
                    return packed
                self.stats["drop_ser"] += 1
                continue

            if cmd == 0x82:
                # Heartbeat: 57 AB 82 IO
                skip = 4 if len(self._pending) >= 4 else len(self._pending)
                self._pending = self._pending[skip:]
                self.stats["cmd82"] += 1
                continue

            if cmd in (0x86, 0x89, 0x87):
                self._pending = self._pending[3:]
                continue

            if cmd == 0x81:
                while len(self._pending) < 6:
                    await self._read_more()
                pay_len = self._pending[4] | (self._pending[5] << 8)
                need = 6 + pay_len + 3
                while len(self._pending) < need:
                    await self._read_more()
                self._pending = self._pending[need:]
                continue

            # Unknown — drop header byte and resync
            self._pending = self._pending[1:]