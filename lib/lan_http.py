def is_lan_http_allowed(host: str) -> bool:
    """HTTP to the API is allowed only on local/private networks (lab)."""
    h = host.lower().strip()
    if h in ("localhost", "127.0.0.1", "::1"):
        return True
    parts = h.split(".")
    if len(parts) != 4:
        return False
    try:
        a, b, _c, _d = (int(x) for x in parts)
    except ValueError:
        return False
    if a == 10:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    if a == 192 and b == 168:
        return True
    if a == 127:
        return True
    return False