import network


def _essid_str(ap: network.WLAN) -> str:
    try:
        raw = ap.config("essid")
        if isinstance(raw, bytes):
            return raw.decode("utf-8", "ignore")
        return str(raw) if raw is not None else ""
    except Exception:
        return ""


class AccessPoint:
    def __init__(self, ssid: str, password: str = ""):
        self.ssid = ssid
        self.password = password
        self.ap = network.WLAN(network.AP_IF)

    def start(self):
        sta = network.WLAN(network.STA_IF)
        if sta.isconnected():
            try:
                sta.disconnect()
            except Exception:
                pass

        if not self.ap.active():
            self.ap.active(True)

        if _essid_str(self.ap) != self.ssid:
            if self.password:
                self.ap.config(essid=self.ssid, password=self.password, authmode=3)
            else:
                self.ap.config(essid=self.ssid, authmode=0, password="")

        ip = self.ap.ifconfig()[0]
        if not ip or ip == "0.0.0.0":
            self.ap.ifconfig(("192.168.4.1", "255.255.255.0", "192.168.4.1", "192.168.4.1"))
            ip = self.ap.ifconfig()[0]

        from dhcp_dns import advertise_ap_dns

        advertise_ap_dns(ip)

        print("AP started")
        print("SSID:", self.ssid)
        print("Mode:", "OPEN" if not self.password else "WPA2")
        print("IP:", ip)

        return ip

    def stop(self):
        if self.ap.active():
            self.ap.active(False)
            print("AP stopped")