#!/usr/bin/env python3
"""Direct ESP keyboard diagnose. Writes NDJSON to the debug log."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = Path(r"D:\Code\Home\.cursor\debug-08975a.log")
SESSION = "08975a"


def log(hypothesis_id: str, location: str, message: str, data: dict, run_id: str = "pre-fix") -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "sessionId": SESSION,
        "id": f"log_{int(time.time() * 1000)}",
        "timestamp": int(time.time() * 1000),
        "location": location,
        "message": message,
        "data": data,
        "runId": run_id,
        "hypothesisId": hypothesis_id,
    }
    with LOG.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")


def mpremote(port: str, *args: str, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    cmd = [sys.executable, "-m", "mpremote", "connect", port, *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def main() -> int:
    port = sys.argv[1] if len(sys.argv) > 1 else "COM13"
    print("Diagnose keyboard on", port)
    ping = mpremote(port, "exec", "print('BOARD_OK')", timeout=25)
    out = (ping.stdout or "") + (ping.stderr or "")
    log("B", "diagnose_keyboard.py:ping", "board repl", {"rc": ping.returncode, "out": out[-400:]})
    if ping.returncode != 0 or "BOARD_OK" not in out:
        print("FAIL: COM port not talking to MicroPython.")
        print(out)
        print("Unplug ESP USB, plug back in, close Serial Monitor, retry.")
        return 1

    copy = mpremote(port, "cp", str(ROOT / "lib" / "uart_buffer.py"), ":lib/uart_buffer.py", timeout=30)
    log("B", "diagnose_keyboard.py:copy", "copy uart_buffer", {"rc": copy.returncode, "err": (copy.stderr or "")[-200:]})

    print("\nPhase 1/2: 8s UART listen. Typing NOT required.")
    sniff = r"""
from machine import Pin, UART
import time
uart = UART(1, baudrate=115200, tx=Pin(2), rx=Pin(1))
cmds = {}
n = 0
end = time.ticks_add(time.ticks_ms(), 8000)
last = b''
while time.ticks_diff(end, time.ticks_ms()) > 0:
    if uart.any():
        chunk = uart.read(uart.any()) or b''
        n += len(chunk)
        last = chunk[-12:]
        i = 0
        while i < len(chunk) - 2:
            if chunk[i] == 0x57 and chunk[i+1] == 0xAB:
                c = chunk[i+2]
                cmds[c] = cmds.get(c, 0) + 1
                i += 3
            else:
                i += 1
    else:
        time.sleep_ms(20)
print('BYTES', n)
print('CMDS', cmds)
print('LAST', last.hex() if last else '')
"""
    phase1 = mpremote(port, "exec", sniff, timeout=25)
    p1 = (phase1.stdout or "") + (phase1.stderr or "")
    print(p1)
    log("A", "diagnose_keyboard.py:phase1", "uart cmds idle", {"rc": phase1.returncode, "out": p1[-800:]})

    print("\nPhase 2/2: 20s. TYPE letters on the keyboard plugged into CH9350 (not the laptop keyboard).")
    print("Keep typing until the script finishes.")
    phase2 = mpremote(port, "run", str(ROOT / "scripts" / "board_keyboard_test.py"), timeout=45)
    p2 = (phase2.stdout or "") + (phase2.stderr or "")
    print(p2)
    log("A", "diagnose_keyboard.py:phase2", "keyboard type window", {"rc": phase2.returncode, "out": p2[-1200:]})
    log("D", "diagnose_keyboard.py:phase2", "log result", {"pass": "PASS_KEYBOARD_LOG" in p2, "fail": "FAIL_NO_FRAMES" in p2})

    if "PASS_KEYBOARD_LOG" in p2:
        print("\nRESULT: keyboard log appeared on ESP.")
        return 0
    print("\nRESULT: keyboard log did not appear. See output above.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())