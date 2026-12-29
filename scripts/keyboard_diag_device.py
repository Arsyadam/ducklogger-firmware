#!/usr/bin/env python3
"""Read ESP keyboard path without panel: /diag/keyboard + log.txt via mpremote."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.request

EXEC = r"""
import json, network
try:
    import urequests as requests
    r = requests.get('http://127.0.0.1/diag/keyboard')
    print('DIAG', r.text)
    r.close()
except Exception as e:
    print('DIAG_ERR', e)
try:
    f = open('log.txt')
    t = f.read()
    f.close()
    print('LOG_TAIL', t[-300:] if len(t) > 300 else t)
except Exception as e:
    print('LOG_ERR', e)
s = json.load(open('settings.json'))
print('SETTINGS', json.dumps({'cloud': bool(s.get('device_id') and s.get('api_base')), 'id': (s.get('device_id') or '')[:8]}))
ap = network.WLAN(network.AP_IF)
sta = network.WLAN(network.STA_IF)
print('WIFI', 'sta', sta.isconnected(), sta.ifconfig() if sta.active() else None)
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", default="COM13")
    parser.add_argument("--lan-ip", default="", help="ESP STA IP on your LAN (e.g. from router); fetches /diag/keyboard over HTTP")
    args = parser.parse_args()

    if args.lan_ip:
        url = f"http://{args.lan_ip.strip('/')}/diag/keyboard"
        print("GET", url)
        try:
            with urllib.request.urlopen(url, timeout=8) as resp:
                data = json.loads(resp.read().decode())
            print(json.dumps(data, indent=2))
            if data.get("uart_frames", 0) == 0:
                print("\n>>> uart_frames=0 — CH9350 tidak kirim frame (57 AB 01). Cek kabel RX=GPIO1 TX=GPIO2.")
            elif data.get("logged_chars", 0) == 0:
                print("\n>>> UART ada frame tapi tidak ada karakter log — coba ketik huruf di keyboard CH9350.")
            else:
                print("\n>>> Keyboard OK di ESP. Kalau panel kosong: cloud/TLS/api_base.")
        except Exception as exc:
            print("FAIL", exc)
            return 1
        return 0

    cmd = [sys.executable, "-m", "mpremote", "connect", args.port, "exec", EXEC]
    print("On-board diag (device HTTP to 127.0.0.1)...")
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    print(proc.stdout or proc.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())