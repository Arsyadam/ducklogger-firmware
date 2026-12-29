#!/usr/bin/env python3
"""ESP virtual: klien PC yang memakai protokol device DuckLogger."""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HEARTBEAT_S = 15


def load_settings(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    device_id = str(data.get("device_id") or "").strip()
    secret = str(data.get("device_secret") or "").strip()
    api_base = str(data.get("api_base") or "").strip().rstrip("/")
    if not device_id or not secret or not api_base:
        raise SystemExit(
            "settings.json belum berisi device_id, device_secret, dan api_base. "
            "Unduh dari panel Hubungkan, lalu taruh di folder ini."
        )
    return {
        "device_id": device_id,
        "device_secret": secret,
        "api_base": api_base,
        "poll_ms": int(data.get("poll_ms") or 3000),
    }


def call(settings: dict, method: str, path: str, body: dict | None = None) -> tuple[int, str]:
    payload = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        settings["api_base"] + path,
        data=payload,
        method=method,
        headers={
            "Authorization": f"Device {settings['device_id']}:{settings['device_secret']}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode("utf-8")


def heartbeat_loop(settings: dict, started: float, stop: threading.Event) -> None:
    device_id = settings["device_id"]
    while not stop.is_set():
        status, _ = call(
            settings,
            "POST",
            f"/v1/devices/{device_id}/heartbeat",
            {
                "fw_version": "virtual-esp",
                "uptime_s": int(time.time() - started),
                "mode": "virtual",
            },
        )
        print(f"heartbeat {status}", flush=True)
        stop.wait(HEARTBEAT_S)


def push_log(settings: dict, text: str, seq: int) -> int:
    status, _ = call(
        settings,
        "POST",
        f"/v1/devices/{settings['device_id']}/logs",
        {"seq": seq, "text": text},
    )
    return status


def poll_once(settings: dict) -> None:
    status, raw = call(settings, "GET", f"/v1/devices/{settings['device_id']}/commands/next")
    if status != 200 or not raw:
        return
    command = json.loads(raw)
    print(f"perintah {command.get('type')}: {command.get('body')}", flush=True)
    ack_status, _ = call(
        settings,
        "POST",
        f"/v1/devices/{settings['device_id']}/commands/{command['command_id']}/ack",
        {"status": "done", "message": "virtual-esp"},
    )
    print(f"ack {ack_status}", flush=True)


def pair_via_setup(
    api_base: str,
    email: str,
    password: str,
    mac_address: str,
    name: str,
    out_path: Path,
    auto_join: bool = False,
    pairing_code: str = "",
) -> dict:
    base = api_base.rstrip("/")
    payload: dict[str, str] = {"mac_address": mac_address}
    if name:
        payload["name"] = name
    if pairing_code:
        payload["pairing_code"] = pairing_code

    if auto_join:
        setup_req = urllib.request.Request(
            base + "/v1/devices/setup/auto",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
    else:
        login_req = urllib.request.Request(
            base + "/v1/auth/login",
            data=json.dumps({"email": email, "password": password}).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(login_req, timeout=10) as res:
                token = json.loads(res.read().decode("utf-8"))["access_token"]
        except urllib.error.HTTPError as err:
            raise SystemExit(f"Login failed ({err.code}): {err.read().decode('utf-8')}")

        setup_req = urllib.request.Request(
            base + "/v1/devices/setup",
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
        )

    try:
        with urllib.request.urlopen(setup_req, timeout=10) as res:
            dev = json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        raise SystemExit(f"Device setup failed ({err.code}): {err.read().decode('utf-8')}")

    settings_data = {
        "mode": "sta",
        "ssid": "virtual",
        "password": "",
        "device_id": dev["id"],
        "device_secret": dev["device_secret"],
        "api_base": base,
        "poll_ms": 3000,
    }
    out_path.write_text(json.dumps(settings_data, indent=2), encoding="utf-8")
    print(f"Registered automatically: {dev['name']} ({dev['mac_address']}) -> {out_path}", flush=True)
    return load_settings(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run virtual DuckLogger ESP")
    parser.add_argument("--settings", default="settings.json")
    parser.add_argument("--api", default="", help="Override api_base, e.g. http://localhost:8000")
    parser.add_argument("--log", default="", help="Send one log then stay online")
    parser.add_argument("--setup", action="store_true", help="Register automatically via setup API")
    parser.add_argument("--auto-join", action="store_true", help="Use /v1/devices/setup/auto without email/password")
    parser.add_argument("--pairing-code", default="", help="Pairing code for /v1/devices/setup/auto")
    parser.add_argument("--email", default="", help="Panel email for --setup")
    parser.add_argument("--password", default="", help="Panel password for --setup")
    parser.add_argument("--mac", default="AA:BB:CC:DD:EE:01", help="Virtual MAC for --setup")
    parser.add_argument("--name", default="", help="Optional device name for --setup")
    parser.add_argument("--once", action="store_true", help="Send 1 heartbeat (+ log if provided) then exit")
    args = parser.parse_args()

    settings_path = Path(args.settings)
    if args.setup or args.auto_join:
        if not args.api:
            raise SystemExit("Setup mode requires --api.")
        if not args.auto_join and (not args.email or not args.password):
            raise SystemExit("Mode --setup requires --email and --password (or use --auto-join).")
        settings = pair_via_setup(
            api_base=args.api,
            email=args.email,
            password=args.password,
            mac_address=args.mac,
            name=args.name,
            out_path=settings_path,
            auto_join=args.auto_join,
            pairing_code=args.pairing_code,
        )
    else:
        settings = load_settings(settings_path)
        if args.api:
            settings["api_base"] = args.api.rstrip("/")

    print(f"ESP virtual -> {settings['api_base']} device {settings['device_id']}", flush=True)
    started = time.time()
    if args.once:
        status, _ = call(
            settings,
            "POST",
            f"/v1/devices/{settings['device_id']}/heartbeat",
            {"fw_version": "virtual-esp", "uptime_s": 0, "mode": "virtual"},
        )
        print(f"heartbeat {status}", flush=True)
        if args.log:
            print(f"log {push_log(settings, args.log, 1)}", flush=True)
        return

    stop = threading.Event()
    thread = threading.Thread(target=heartbeat_loop, args=(settings, started, stop), daemon=True)
    thread.start()

    seq = 1
    if args.log:
        print(f"log {push_log(settings, args.log, seq)}", flush=True)
        seq += 1

    print("Ketik teks lalu Enter untuk kirim log. Ctrl+C untuk berhenti.", flush=True)
    try:
        while True:
            poll_once(settings)
            if sys.stdin and sys.stdin.isatty():
                # Non-blocking-ish: poll commands even while waiting for a log line.
                line = _read_line_timeout(settings["poll_ms"] / 1000)
                if line:
                    print(f"log {push_log(settings, line, seq)}", flush=True)
                    seq += 1
            else:
                time.sleep(settings["poll_ms"] / 1000)
    except KeyboardInterrupt:
        stop.set()
        print("ESP virtual berhenti.", flush=True)


def _read_line_timeout(timeout_s: float) -> str:
    try:
        import msvcrt
    except ImportError:
        time.sleep(timeout_s)
        return ""

    buffer: list[str] = []
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if msvcrt.kbhit():
            char = msvcrt.getwch()
            if char in ("\r", "\n"):
                print()
                return "".join(buffer).strip()
            if char == "\003":
                raise KeyboardInterrupt
            buffer.append(char)
            print(char, end="", flush=True)
        else:
            time.sleep(0.05)
    return ""


if __name__ == "__main__":
    main()
