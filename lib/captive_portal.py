"""Start captive DNS once while the duckLogger AP is up."""

_dns_started = False


def ensure_captive_dns(ip: str, create_task) -> None:
    global _dns_started
    if _dns_started:
        return
    import captive_dns

    create_task(captive_dns.run(ip))
    _dns_started = True