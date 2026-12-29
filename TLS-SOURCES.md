The HTTP implementation in verified_requests.py derives from micropython-lib requests, MIT licensed:
https://github.com/micropython/micropython-lib/tree/master/python-ecosys/requests

Changes: trusted SSLContext with CERT_REQUIRED, allow-listed host, NTP clock initialization, HTTPS-only, default request timeout and refusal to follow redirects. Keep these requirements when updating the upstream client.

server-root-ca.der was obtained from the system-verified TLS chain of ducklogger.apps.grok.bot, not from an unverified connection. See trust-report.json for root and leaf identity and expiry. Update this public CA certificate if the service changes its trust chain. Do not disable certificate verification to handle expiry or CA rotation.
