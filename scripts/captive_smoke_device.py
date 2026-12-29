#!/usr/bin/env python3
"""On-device captive smoke test via mpremote (HTTP /setup, DNS hijack, AP state)."""

from __future__ import annotations

import argparse
import subprocess
import sys

SMOKE = r"""
import json, network, socket

def fail(msg):
    print("FAIL:", msg)
    raise SystemExit(1)

def ok(msg):
    print("OK:", msg)

s = json.load(open("settings.json"))
if s.get("device_id"):
    fail("device_id should be empty in pairing mode, got %r" % s.get("device_id"))
ok("settings pairing (no device_id)")

ap = network.WLAN(network.AP_IF)
if not ap.active():
    fail("AP interface not active")
ip = ap.ifconfig()[0]
if not ip or ip == "0.0.0.0":
    fail("AP has no IP: %r" % (ap.ifconfig(),))
ok("AP active ip=%s" % ip)

# TCP GET /setup
try:
    sock = socket.socket()
    sock.settimeout(5)
    addr = socket.getaddrinfo(ip, 80)[0][-1]
    sock.connect(addr)
    sock.send(b"GET /setup HTTP/1.0\r\nHost: %s\r\nConnection: close\r\n\r\n" % ip.encode())
    resp = sock.read(512) if hasattr(sock, "read") else sock.recv(512)
    sock.close()
    if not resp or b"200" not in resp[:32]:
        fail("GET /setup expected 200, got: %r" % (resp[:80],))
    ok("HTTP GET /setup -> 200")
except Exception as e:
    fail("HTTP /setup: %s" % e)

# DNS A query -> same AP IP
try:
    q = b"\xaa\xbb\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    q += b"\x07captive\x05apple\x03com\x00\x00\x01\x00\x01"
    usock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    usock.settimeout(3)
    usock.sendto(q, (ip, 53))
    data, _ = usock.recvfrom(512)
    usock.close()
    octets = tuple(data[-4:])
    want = tuple(int(x) for x in ip.split("."))
    if octets != want:
        fail("DNS answer %s want %s" % (octets, want))
    ok("DNS hijack -> %s" % ip)
except Exception as e:
    fail("DNS: %s" % e)

print("SMOKE_PASS")
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Captive portal smoke test on ESP via mpremote")
    parser.add_argument("--port", default="COM13", help="Serial port (default COM13)")
    args = parser.parse_args()

    cmd = [sys.executable, "-m", "mpremote", "connect", args.port, "exec", SMOKE]
    print("Running on-device smoke on", args.port, "...")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        print("FAIL: mpremote timeout (close Serial Monitor, retry)")
        return 1

    out = (proc.stdout or "") + (proc.stderr or "")
    print(out)
    if proc.returncode != 0:
        return proc.returncode
    if "SMOKE_PASS" not in out:
        print("FAIL: incomplete smoke output")
        return 1
    print("Device smoke: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())