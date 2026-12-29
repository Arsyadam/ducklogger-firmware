import network
from settings import Settings

AP_DEFAULT_SSID = "duckLogger"
AP_DEFAULT_PASS = ""


def get_mac_address() -> str:
    sta = network.WLAN(network.STA_IF)
    if not sta.active():
        sta.active(True)
    raw = sta.config("mac")
    return ":".join("{:02X}".format(b) for b in raw)


def scan_wifi() -> list:
    sta = network.WLAN(network.STA_IF)
    if not sta.active():
        sta.active(True)
    try:
        sta.disconnect()
    except Exception:
        pass
    seen = {}
    try:
        for row in sta.scan():
            ssid = row[0].decode("utf-8", "ignore").strip()
            if not ssid:
                continue
            rssi = row[3]
            auth = row[4]
            if ssid not in seen or rssi > seen[ssid]["rssi"]:
                seen[ssid] = {"ssid": ssid, "rssi": rssi, "auth": auth}
    except Exception:
        pass
    nets = list(seen.values())
    nets.sort(key=lambda item: item["rssi"], reverse=True)
    return nets


def ap_is_healthy() -> bool:
    ap = network.WLAN(network.AP_IF)
    if not ap.active():
        return False
    ip = ap.ifconfig()[0]
    return bool(ip) and ip != "0.0.0.0"


def ensure_pairing_ap() -> str:
    """Bring up open duckLogger AP (keeps captive portal alive). Returns AP IP."""
    if ap_is_healthy():
        return network.WLAN(network.AP_IF).ifconfig()[0]

    from access_point import AccessPoint

    settings = Settings()
    ap_ssid = settings.ssid if settings.mode == "ap" and settings.ssid else AP_DEFAULT_SSID
    ap = AccessPoint(ssid=ap_ssid, password=AP_DEFAULT_PASS)
    return ap.start()


def start() -> tuple[str, str]:
    settings = Settings()
    # Only join home Wi-Fi when the device is fully paired (has cloud credentials).
    if settings.cloud_enabled() and settings.ssid:
        from wifi import WifiNetwork
        wifi = WifiNetwork(ssid=settings.ssid, password=settings.password)
        ip = wifi.connect(timeout=15)
        if ip:
            ap = network.WLAN(network.AP_IF)
            if ap.active():
                ap.active(False)
            return "sta", ip
        print("STA connection failed, falling back to pairing AP")

    from access_point import AccessPoint
    ap_ssid = settings.ssid if settings.mode == "ap" and settings.ssid else AP_DEFAULT_SSID
    ap_pass = AP_DEFAULT_PASS  # Setup AP is open; STA credentials stay in settings.
    ap = AccessPoint(ssid=ap_ssid, password=ap_pass)
    ip = ap.start()
    return "ap", ip
