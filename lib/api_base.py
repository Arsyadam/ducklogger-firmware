from lan_http import is_lan_http_allowed

PROD_API_BASE = "https://ducklogger.apps.grok.bot"
PROD_HOST = "ducklogger.apps.grok.bot"


def normalize_pairing_code(raw: str) -> str:
    return (raw or "").strip().upper().replace(" ", "").replace("-", "")


def normalize_api_base(raw: str) -> str:
    """Force canonical production URL; allow HTTP only on LAN lab IPs."""
    api_base = (raw or "").strip().rstrip("/")
    lower = api_base.lower()
    if PROD_HOST in lower:
        return PROD_API_BASE

    if lower.startswith("https://"):
        return api_base

    if lower.startswith("http://"):
        try:
            hostport = lower.split("://", 1)[1].split("/", 1)[0]
            host = hostport.split(":")[0]
        except IndexError:
            host = ""
        if is_lan_http_allowed(host):
            return api_base
        raise ValueError(
            "Use https://ducklogger.apps.grok.bot for production. "
            "http:// is only for LAN lab APIs."
        )

    if api_base:
        raise ValueError("Server URL must start with https:// (or http:// LAN IP for lab).")
    return api_base