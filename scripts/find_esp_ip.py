#!/usr/bin/env python3
"""Scan local /24 for DuckLogger ESP (GET /diag/keyboard)."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import socket
import sys
import urllib.error
import urllib.request


def local_subnet() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        parts = ip.split(".")
        return ".".join(parts[:3])
    except OSError:
        return "192.168.1"


def probe(ip: str, timeout: float) -> str | None:
    url = f"http://{ip}/diag/keyboard"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            data = json.loads(resp.read(4096).decode())
        if "uart_frames" in data:
            return ip
    except Exception:
        pass
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Find DuckLogger ESP on LAN")
    parser.add_argument("--subnet", default="", help="e.g. 192.168.1 (default: guess from this PC)")
    parser.add_argument("--timeout", type=float, default=0.35, help="Per-host HTTP timeout")
    parser.add_argument("--workers", type=int, default=48)
    args = parser.parse_args()

    subnet = (args.subnet or local_subnet()).strip().rstrip(".")
    print(f"Scanning {subnet}.1–254 for /diag/keyboard …", flush=True)

    found: list[str] = []
    ips = [f"{subnet}.{n}" for n in range(1, 255)]

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(probe, ip, args.timeout): ip for ip in ips}
        for fut in concurrent.futures.as_completed(futures):
            hit = fut.result()
            if hit:
                found.append(hit)
                print(f"  FOUND  http://{hit}/diag/keyboard", flush=True)

    if not found:
        print(
            "\nNo DuckLogger ESP found.\n"
            "- ESP must be paired on home Wi-Fi (not only duckLogger AP).\n"
            "- PC on the same Wi-Fi/LAN.\n"
            "- Or set IP manually from your router DHCP list.\n"
            f"- Retry: python scripts/find_esp_ip.py --subnet {subnet}",
            flush=True,
        )
        return 1

    print("\nRun:", flush=True)
    for ip in sorted(found):
        print(f"  scripts\\watch-keyboard.cmd {ip}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())