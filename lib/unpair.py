"""Clear cloud pairing and return the ESP to the duckLogger setup AP."""

from json import dump as json_dump

PAIRING_SETTINGS = {
    "mode": "ap",
    "ssid": "",
    "password": "",
    "device_id": "",
    "device_secret": "",
    "api_base": "",
    "poll_ms": 3000,
}


def write_pairing_settings(path="settings.json"):
    with open(path, "w") as handle:
        json_dump(PAIRING_SETTINGS, handle)


def disconnect_wifi():
    try:
        import network

        sta = network.WLAN(network.STA_IF)
        if sta.active():
            try:
                sta.disconnect()
            except Exception:
                pass
            sta.active(False)
    except Exception:
        pass


def unpair_and_reboot():
    write_pairing_settings()
    disconnect_wifi()
    import machine

    machine.reset()
