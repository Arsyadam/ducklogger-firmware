# mpremote connect COM13 run scripts/board_keyboard_test.py
# Needs typing on the CH9350 keyboard during the window.
import time
from machine import Pin, UART

from logger import Log
from uart_buffer import _hid_from_state01_payload, _pack_keyboard_hid


class _Led:
    caps_lock = False


def parse_available(buf: bytearray, stats: dict):
    frames = []
    i = 0
    while i < len(buf) - 2:
        if buf[i] != 0x57 or buf[i + 1] != 0xAB:
            i += 1
            continue
        cmd = buf[i + 2]
        if cmd == 0x82:
            if i + 4 > len(buf):
                break
            stats["cmd82"] += 1
            i += 4
            continue
        if cmd == 0x01:
            if i + 11 > len(buf):
                break
            stats["cmd01"] += 1
            frames.append(bytearray(buf[i : i + 11]))
            i += 11
            continue
        if cmd in (0x83, 0x88):
            if i + 4 > len(buf):
                break
            length = buf[i + 3]
            need = 4 + length
            if i + need > len(buf):
                break
            payload = bytes(buf[i + 4 : i + need])
            stats["cmd88" if cmd == 0x88 else "cmd83"] += 1
            packed = _hid_from_state01_payload(length, payload)
            print("DBG keypkt", hex(cmd), length, payload.hex(), packed is not None)
            if packed:
                frames.append(packed)
            else:
                stats["drop_ser"] += 1
            i += need
            continue
        stats["other"] += 1
        i += 3
    if i:
        buf[:] = buf[i:]
    return frames


def main():
    uart = UART(1, baudrate=115200, tx=Pin(2), rx=Pin(1))
    log = Log(500, _Led())
    stats = {"cmd01": 0, "cmd88": 0, "cmd83": 0, "cmd82": 0, "other": 0, "keys": 0, "drop_ser": 0, "bytes": 0}
    pending = bytearray()
    print("Keyboard test 20s — TYPE ON CH9350 NOW")
    frames = 0
    chars = 0
    end = time.ticks_add(time.ticks_ms(), 20_000)
    while time.ticks_diff(end, time.ticks_ms()) > 0:
        if uart.any():
            chunk = uart.read(uart.any()) or b""
            stats["bytes"] += len(chunk)
            pending.extend(chunk)
            for frame in parse_available(pending, stats):
                frames += 1
                stats["keys"] += 1
                keys = [k for k in frame[5:11] if k]
                press = log.add([], keys)
                print("FRAME", bytes(frame).hex(), "keys", keys, "press", press)
                if press:
                    chars += len(press)
                    print("KEY", press)
        else:
            time.sleep_ms(20)
    log.flush_if_pending()
    try:
        tail = open("log.txt").read()[-80:]
    except OSError:
        tail = ""
    print("STATS", stats)
    print("SUMMARY frames=%d chars=%d log_tail=%r" % (frames, chars, tail))
    if chars > 0:
        print("PASS_KEYBOARD_LOG")
    elif frames > 0:
        print("WARN_FRAMES_NO_CHARS")
    elif stats["bytes"] > 0:
        print("FAIL_NO_KEY_FRAMES_UART_ALIVE")
    else:
        print("FAIL_NO_FRAMES")


main()