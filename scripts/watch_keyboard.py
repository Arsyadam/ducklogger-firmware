#!/usr/bin/env python3
"""
Watch DuckLogger keyboard logs from the ESP (no panel).

  python scripts/watch_keyboard.py --esp-ip 192.168.1.50
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import time
import urllib.error
import urllib.request


def parse_esp_host(raw: str) -> str:
    host = raw.strip()
    if "x" in host.lower() or host.endswith(".x"):
        raise SystemExit(
            "192.168.x.x is only an example. Use the real ESP IP.\n"
            "Find it:  cd D:\\Code\\Home\\ducklogger-firmware\n"
            "           scripts\\find-esp.cmd"
        )
    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise SystemExit(f"Not a valid IP address: {host!r} ({exc})") from exc
    return host


def fetch_json(url: str, timeout: float) -> dict | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        print(f"[HTTP {exc.code}] {url}", flush=True)
        return None
    except urllib.error.URLError as exc:
        print(f"[ERROR] {exc.reason} — {url}", flush=True)
        return None
    except json.JSONDecodeError as exc:
        print(f"[JSON] {exc} — {url}", flush=True)
        return None


def fetch_text(url: str, timeout: float) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except (urllib.error.HTTPError, urllib.error.URLError) as exc:
        print(f"[ERROR] {exc}", flush=True)
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Watch ESP keyboard diag/log over HTTP")
    parser.add_argument("--esp-ip", required=True, help="ESP IP on home Wi-Fi (e.g. 192.168.1.50)")
    parser.add_argument("--interval", type=float, default=2.0, help="Poll seconds (default 2)")
    parser.add_argument("--timeout", type=float, default=6.0, help="HTTP timeout")
    args = parser.parse_args()
    esp_ip = parse_esp_host(args.esp_ip)

    base = f"http://{esp_ip}"
    diag_url = f"{base}/diag/keyboard"
    log_url = f"{base}/log"

    print(f"Watching {diag_url}", flush=True)
    print("Type on the keyboard connected to CH9350. Ctrl+C to stop.\n", flush=True)

    last_frames = -1
    last_chars = -1
    last_tail = ""
    last_log = ""

    while True:
        diag = fetch_json(diag_url, args.timeout)
        if diag:
            frames = int(diag.get("uart_frames") or 0)
            chars = int(diag.get("logged_chars") or 0)
            press = diag.get("last_press") or ""
            tail = diag.get("log_tail") or ""
            cloud = diag.get("cloud_enabled")

            if frames != last_frames or chars != last_chars or tail != last_tail:
                print(
                    f"[diag] frames={frames} logged_chars={chars} cloud={cloud} last_press={press!r}",
                    flush=True,
                )
                if tail and tail != last_tail:
                    snippet = tail[-120:].replace("\n", "\\n")
                    print(f"       log_tail …{snippet}", flush=True)
                if frames == 0:
                    print("       >>> uart_frames=0 — CH9350/UART (GPIO1 RX, GPIO2 TX, 115200)", flush=True)
                elif chars == 0:
                    print("       >>> UART OK but no keys logged — type letters on CH9350 keyboard", flush=True)
                else:
                    print("       >>> Keyboard logging OK on ESP", flush=True)
                last_frames, last_chars, last_tail = frames, chars, tail

        log_text = fetch_text(log_url, args.timeout)
        if log_text is not None and log_text != last_log:
            if log_text:
                new_part = log_text[len(last_log) :] if log_text.startswith(last_log) else log_text
                if new_part.strip():
                    print(f"[log.txt +] {new_part!r}", flush=True)
            last_log = log_text

        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nStopped.", flush=True)
        raise SystemExit(0)