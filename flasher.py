#!/usr/bin/env python3
"""
flasher.py - Automates flashing DuckLogger onto a MicroPython board.
Run from the root of the duckLogger directory.
"""

import argparse
import subprocess
import sys
import os
import shutil
import gzip

def mpremote_bin() -> str:
    return f'"{sys.executable}" -m mpremote'


def mpremote_prefix() -> str:
    port = (os.environ.get("MPREMOTE_PORT") or "").strip()
    base = mpremote_bin()
    if port:
        return f"{base} connect {port}"
    return base


def run(cmd, desc=""):
    print(f"  {desc or cmd}")
    r = subprocess.run(cmd, shell=True, text=True)
    if r.returncode != 0:
        print(f"\nFailed: {cmd}")
        sys.exit(1)


def require(tool):
    if shutil.which(tool) is None:
        print(f"'{tool}' not found. Please install it and try again.")
        sys.exit(1)


def compress(src, dst):
    with open(src, "rb") as f_in, gzip.open(dst, "wb") as f_out:
        shutil.copyfileobj(f_in, f_out)


def step(title):
    print(f"\n\033[32m-- {title}\033[0m")


def ensure_board_dir(prefix: str, board_path: str) -> None:
    parts = [p for p in board_path.strip("/").split("/") if p]
    built = ""
    for part in parts:
        built = f"{built}/{part}" if built else part
        subprocess.run(
            f"{prefix} exec \"import os\ntry:\n os.mkdir('/{built}')\nexcept OSError:\n pass\"",
            shell=True,
            check=False,
        )


def copy_dir_to_board(local_dir: str, remote_dir: str) -> None:
    """Copy a local directory tree to the board (Windows-safe; no shell globs)."""
    prefix = mpremote_prefix()
    local_dir = os.path.abspath(local_dir)
    remote_dir = remote_dir.strip("/").replace("\\", "/")
    for root, dirs, files in os.walk(local_dir):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        rel = os.path.relpath(root, local_dir)
        if rel == ".":
            board_path = remote_dir
        else:
            board_path = f"{remote_dir}/{rel.replace(os.sep, '/')}"
        ensure_board_dir(prefix, board_path)
        for name in files:
            if name.endswith(".pyc"):
                continue
            src = os.path.join(root, name)
            dst = f":/{board_path}/{name}"
            run(f'{prefix} cp "{src}" {dst}', f"{src} -> {dst}")


def wait_for_board(non_interactive: bool = False):
    """Try to run a no-op on the board to confirm real MicroPython connection."""
    prefix = mpremote_prefix()
    attempts = 15 if non_interactive else 999_999
    for attempt in range(attempts):
        r = subprocess.run(
            f"{prefix} exec pass",
            shell=True,
            text=True,
            capture_output=True,
        )
        if r.returncode == 0:
            print("  Board ready.")
            return
        if non_interactive:
            if attempt < attempts - 1:
                import time

                time.sleep(1)
                continue
            print(r.stderr or r.stdout or "Board not detected")
            sys.exit(1)
        print("  No board detected. Unplug and replug your board, then press Enter to retry...")
        input()


def main() -> None:
    parser = argparse.ArgumentParser(description="Flash DuckLogger onto MicroPython ESP32-S3")
    parser.add_argument("--port", default="", help="Serial port e.g. COM13 (or set MPREMOTE_PORT)")
    parser.add_argument("--non-interactive", action="store_true", help="Fail instead of prompting for board")
    args = parser.parse_args()
    if args.port:
        os.environ["MPREMOTE_PORT"] = args.port
    prefix = mpremote_prefix()

    step("Install mpremote")
    run(f"{sys.executable} -m pip install mpremote --quiet", "Installing mpremote")
    r = subprocess.run(f"{mpremote_bin()} version", shell=True, capture_output=True, text=True)
    if r.returncode != 0:
        print("'mpremote' module not available after install.")
        sys.exit(1)

    step("Detect board")
    wait_for_board(non_interactive=args.non_interactive)

    step("Install MicroPython packages")
    run(f"{prefix} mip install usb-device", "usb-device")
    run(f"{prefix} mip install usb-device-keyboard", "usb-device-keyboard")
    run(f"{prefix} mip install urequests", "urequests")
    for pkg in ("tls", "urllib.urequest"):
        r = subprocess.run(f"{prefix} mip install {pkg}", shell=True, text=True)
        if r.returncode != 0:
            print(f"  Note: mip {pkg} optional ({r.returncode})")

    step("Compress index.html")
    compress("index.html", "index.html.gz")
    print("  index.html -> index.html.gz")

    step("Copy files to board")
    copy_dir_to_board("lib", "lib")
    run(f'{prefix} cp "index.html.gz" :', "index.html.gz -> /")
    copy_dir_to_board("certs", "certs")
    run(f'{prefix} cp "setup.html" :', "setup.html -> /")
    run(f'{prefix} cp "settings.json" :', "settings.json -> /")
    run(f'{prefix} cp "boot.py" :', "boot.py -> /")
    run(f'{prefix} cp "main.py" :', "main.py -> /")

    step("Cleanup")
    os.remove("index.html.gz")
    print("  Removed index.html.gz")

    step("Reboot board")
    run(f"{prefix} reset", "Resetting board")

    print("\nDone.")


if __name__ == "__main__":
    main()
