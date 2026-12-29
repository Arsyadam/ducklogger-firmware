import asyncio
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from captive_probes import CAPTIVE_REDIRECT_PATHS, portal_redirect  # noqa: E402
from microdot.microdot import Request  # noqa: E402
from api import DuckLoggerAPI  # noqa: E402

SETUP = "http://192.168.4.1/setup"


class CaptiveProbeModuleTests(unittest.TestCase):
    def test_redirect_status_and_location(self):
        res = portal_redirect(SETUP)
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers.get("Location"), SETUP)

    def test_apple_paths_in_redirect_set(self):
        self.assertIn("/hotspot-detect.html", CAPTIVE_REDIRECT_PATHS)
        self.assertIn("/library/test/success.html", CAPTIVE_REDIRECT_PATHS)

    def test_generate_204_in_redirect_set(self):
        self.assertIn("/generate_204", CAPTIVE_REDIRECT_PATHS)


def _make_request(app, path: str, method: str = "GET") -> Request:
    return Request(
        app,
        ("127.0.0.1", 4711),
        method,
        path,
        "1.1",
        {"Host": "192.168.4.1"},
        body=b"",
    )


class CaptiveApiDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.api = DuckLoggerAPI(pairing_mode=True, setup_url=SETUP)

    async def _get(self, path: str):
        req = _make_request(self.api.app, path)
        return await self.api.app.dispatch_request(req)

    async def test_hotspot_detect_redirects_not_success(self):
        res = await self._get("/hotspot-detect.html")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers.get("Location"), SETUP)
        body = res.body if isinstance(res.body, (bytes, str)) else b""
        if isinstance(body, str):
            body = body.encode()
        self.assertNotIn(b"Success", body)

    async def test_generate_204_redirects(self):
        res = await self._get("/generate_204")
        self.assertEqual(res.status_code, 302)
        self.assertNotEqual(res.status_code, 204)

    async def test_root_redirects_to_setup(self):
        res = await self._get("/")
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers.get("Location"), SETUP)

    async def test_windows_redirect_probe(self):
        res = await self._get("/redirect")
        self.assertEqual(res.status_code, 302)

    async def test_setup_returns_html(self):
        res = await self._get("/setup")
        self.assertEqual(res.status_code, 200)
        raw = res.body
        if hasattr(raw, "read"):
            body = raw.read()
        elif isinstance(raw, bytes):
            body = raw
        else:
            body = str(raw).encode()
        self.assertIn(b"Connect", body)


if __name__ == "__main__":
    unittest.main()