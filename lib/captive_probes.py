"""OS captive-portal probe URLs — must redirect to setup, never pretend to be real internet."""

from microdot import Response

# All of these must 302 to setup_url while in pairing mode.
CAPTIVE_REDIRECT_PATHS = frozenset(
    {
        "/generate_204",
        "/gen_204",
        "/hotspot-detect.html",
        "/library/test/success.html",
        "/ncsi.txt",
        "/connecttest.txt",
        "/redirect",
        "/success.txt",
        "/canonical.html",
        "/mobile/status.php",
        "/check_network_status.txt",
    }
)


def portal_redirect(setup_url: str) -> Response:
    return Response.redirect(setup_url)