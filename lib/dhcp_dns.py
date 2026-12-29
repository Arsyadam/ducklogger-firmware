"""Ask DHCP clients to use the AP as DNS (needed for captive portal popups)."""


def advertise_ap_dns(ip: str) -> None:
    try:
        octets = tuple(int(part) for part in ip.split("."))
        if len(octets) != 4:
            return
        payload = bytes(octets)
        import esp

        if hasattr(esp, "dhcp_server_option"):
            # DHCP option 6 = DNS servers (RFC 2132)
            esp.dhcp_server_option(6, payload)
            print("DHCP DNS option ->", ip)
    except Exception as exc:
        print("DHCP DNS advertise skipped:", exc)