"""Fail-closed TLS trust for this device's configured public service."""

import time

SERVER_HOST = "ducklogger.apps.grok.bot"
CA_PATH = "/certs/server-root-ca.der"
_last_sync = None
_context = None
_tls = None


def _load_tls():
    global _tls
    if _tls is not None:
        return _tls
    try:
        import tls

        _tls = tls
        return _tls
    except ImportError:
        pass
    try:
        import ssl

        _tls = ssl
        return _tls
    except ImportError as exc:
        raise OSError(
            "TLS not configured on this firmware. "
            "Reflash with flasher.py (certs/) or use http:// LAN URL for local API."
        ) from exc


def ensure_time():
    global _last_sync
    now = time.ticks_ms()
    if _last_sync is None or time.ticks_diff(now, _last_sync) > 3600000:
        try:
            import ntptime

            ntptime.settime()
        except Exception:
            if time.gmtime()[0] < 2025:
                raise OSError("TLS blocked: synchronize device time first")
        if time.gmtime()[0] < 2025:
            raise OSError("TLS blocked: invalid device clock")
        _last_sync = now


def context_for_host(host):
    global _context
    if host != SERVER_HOST:
        raise ValueError("TLS host is not the configured server")
    ensure_time()
    tls_mod = _load_tls()
    if _context is None:
        proto = getattr(tls_mod, "PROTOCOL_TLS_CLIENT", None)
        if proto is None:
            proto = getattr(tls_mod, "PROTOCOL_TLS", 0)
        context = tls_mod.SSLContext(proto)
        cert_required = getattr(tls_mod, "CERT_REQUIRED", 2)
        context.verify_mode = cert_required
        with open(CA_PATH, "rb") as handle:
            ca = handle.read()
        try:
            context.load_verify_locations(ca)
        except TypeError:
            context.load_verify_locations(cadata=ca)
        _context = context
    return _context