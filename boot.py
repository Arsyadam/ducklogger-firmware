"""Bring up duckLogger AP before main.py when device is not cloud-paired."""

try:
    import json

    with open("settings.json", "r") as f:
        settings = json.load(f)
    paired = bool(
        (settings.get("api_base") or "").strip()
        and (settings.get("device_id") or "").strip()
        and (settings.get("device_secret") or "").strip()
    )
    if not paired:
        from wifi_radio import ensure_pairing_ap

        ensure_pairing_ap()
except Exception as exc:
    print("boot.py:", exc)