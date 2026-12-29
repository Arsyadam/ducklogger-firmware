import asyncio
import os
from microdot import Microdot, send_file, Response
from captive_probes import CAPTIVE_REDIRECT_PATHS, portal_redirect
from microdot.websocket import WebSocketError, with_websocket
from queue import Queue
from json import dump as json_dump

FILE_PATH = "log.txt"

PAIRING_LOCKED_PATHS = frozenset({"/log", "/script", "/kbd", "/settings"})
DIAG_KEYBOARD_PATH = "/diag/keyboard"


def file_exists():
    try:
        os.stat(FILE_PATH)
        return True
    except OSError:
        return False


class DuckLoggerAPI:
    """wraper for microdot, with two public queues:
     - keys:  for storing incoming keys from remote kbd
     - script: for storing incoming duckyscripts
    """
    def __init__(self, pairing_mode: bool = False, setup_url: str = "http://192.168.4.1/setup") -> None:
        self.app = Microdot()
        self.pairing_mode = pairing_mode
        self.setup_url = setup_url
        self.keys = Queue()
        self.scripts = Queue()
        self.script_execution = Queue()
        self.setup_routes()

    def setup_routes(self):
        @self.app.before_request
        async def pairing_only(request):
            if not self.pairing_mode:
                if request.method in ("GET", "HEAD") and request.path in ("/", "/setup"):
                    return Response.redirect("https://ducklogger.apps.grok.bot")
                # LAN debug after cloud pairing (keyboard UART vs cloud upload).
                if request.method == "GET" and request.path == DIAG_KEYBOARD_PATH:
                    return None
                return {"detail": "Use the authenticated server panel after pairing."}, 403
            if request.path in PAIRING_LOCKED_PATHS:
                return {"detail": "Complete setup first."}, 403
            return None

        @self.app.errorhandler(404)
        async def captive_not_found(request):
            if self.pairing_mode and request.method in ("GET", "HEAD"):
                return Response.redirect(self.setup_url)
            return "Not found", 404

        @self.app.route("/")
        async def index(request):
            if self.pairing_mode:
                # OS captive checks expect a redirect, not a 200 "Success" body.
                return Response.redirect(self.setup_url)
            return send_file(
                "index.html.gz",
                content_type="text/html",
                compressed=True
            )

        @self.app.route("/setup", methods=["GET"])
        async def setup_page(request):
            return send_file("setup.html", content_type="text/html")

        for probe_path in sorted(CAPTIVE_REDIRECT_PATHS):
            async def captive_probe(request, _path=probe_path):
                return portal_redirect(self.setup_url)

            self.app.route(probe_path)(captive_probe)

        @self.app.route("/wifi", methods=["GET"])
        async def list_wifi(request):
            from wifi_radio import scan_wifi
            return scan_wifi()

        @self.app.route("/setup", methods=["POST"])
        async def run_setup(request):
            try:
                body = request.json or {}
                from api_base import PROD_API_BASE, normalize_api_base, normalize_pairing_code

                device_name = (body.get("device_name") or "").strip()
                ssid = (body.get("ssid") or "").strip()
                wifi_password = body.get("wifi_password") or ""
                pairing_code = normalize_pairing_code(body.get("pairing_code") or "")

                if not device_name or not ssid or not pairing_code:
                    return {"detail": "Device name, pairing code, and Wi-Fi network are required."}, 400

                try:
                    api_base = normalize_api_base(body.get("api_base") or PROD_API_BASE)
                except ValueError as exc:
                    return {"detail": str(exc)}, 400

                from wifi import WifiNetwork
                from wifi_radio import get_mac_address
                import verified_requests as requests
                import json

                from wifi_radio import ensure_pairing_ap

                wifi = WifiNetwork(ssid=ssid, password=wifi_password)
                ip = await wifi.connect_async(timeout=15)
                if not ip:
                    try:
                        wifi.disconnect()
                    except Exception:
                        pass
                    ensure_pairing_ap()
                    return {"detail": "Could not connect to Wi-Fi. Check the password and try again."}, 400

                setup_payload = {
                    "mac_address": get_mac_address(),
                    "name": device_name,
                    "pairing_code": pairing_code,
                }
                setup_res = requests.post(
                    api_base + "/v1/devices/setup/auto",
                    headers={"Content-Type": "application/json"},
                    data=json.dumps(setup_payload),
                )
                setup_status = setup_res.status_code
                setup_text = setup_res.text
                setup_res.close()
                if setup_status not in (200, 201):
                    detail = "Could not register device with server."
                    try:
                        detail = json.loads(setup_text).get("detail") or detail
                    except Exception:
                        pass
                    try:
                        wifi.disconnect()
                    except Exception:
                        pass
                    ensure_pairing_ap()
                    return {"detail": detail}, setup_status

                dev = json.loads(setup_text)
                settings_data = {
                    "mode": "sta",
                    "ssid": ssid,
                    "password": wifi_password,
                    "device_id": dev["id"],
                    "device_secret": dev["device_secret"],
                    "api_base": api_base,
                    "poll_ms": 3000,
                }
                with open("settings.json", "w") as f:
                    json_dump(settings_data, f)

                async def _delayed_reset():
                    await asyncio.sleep_ms(1500)
                    import machine
                    machine.reset()

                asyncio.create_task(_delayed_reset())
                return {"ok": True, "id": dev["id"], "name": dev.get("name", "")}, 200
            except Exception as exc:
                try:
                    from wifi_radio import ensure_pairing_ap

                    ensure_pairing_ap()
                except Exception:
                    pass
                return {"detail": str(exc)}, 500

        @self.app.route("/reset-pairing", methods=["POST"])
        async def reset_pairing(request):
            from unpair import disconnect_wifi, write_pairing_settings

            write_pairing_settings()
            disconnect_wifi()

            async def _delayed_reset():
                await asyncio.sleep_ms(1000)
                import machine
                machine.reset()

            asyncio.create_task(_delayed_reset())
            return {"ok": True}, 200

        @self.app.route("/diag/keyboard", methods=["GET"])
        async def diag_keyboard(request):
            import keyboard_stats
            from cloud_client import cloud_enabled
            from settings import Settings

            tail = ""
            try:
                with open(FILE_PATH) as f:
                    data = f.read()
                    tail = data[-400:] if len(data) > 400 else data
            except OSError:
                pass
            settings = Settings()
            payload = {
                "cloud_enabled": cloud_enabled(),
                "device_id_prefix": (settings.device_id or "")[:8],
                "api_base": settings.api_base or "",
                "log_tail": tail,
            }
            payload.update(keyboard_stats.snapshot())
            return payload

        @self.app.route("/log", methods=["GET"])
        async def download_log(request):
            if not file_exists():
                return "<h3>404 Not Found</h3>", 404
            # send file as download
            return send_file(
                FILE_PATH,
                content_type="text/plain",
            )

        @self.app.route("/log", methods=["DELETE"])
        async def delete_log(request):
            try:
                os.remove(FILE_PATH)
                return "deleted", 200
            except OSError:
                return "file not found", 404

        @self.app.route("/script", methods=["POST"])
        async def script_upload(request):
            """
            Accepts a duckyscript via POST (raw text)
            and enqueues it for processing.
            """
            script_text = request.body.decode("utf-8")
            # TODO: wil put validation here later
            if not script_text.strip():
                return Response("Empty script", status_code=400)

            self.scripts.enqueue(script_text)

            while self.script_execution.is_empty():
                await asyncio.sleep_ms(50)
            execution_status = self.script_execution.dequeue()
            if execution_status != "Success":
                return Response(execution_status, status_code=400)
            return Response("Script Executed Successfully", status_code=200)

        @self.app.route('/kbd')
        @with_websocket
        async def kbd(request, ws):
            while True:
                try:
                    message = await ws.receive()
                    self.keys.enqueue(message)
                    await ws.send(message)
                except WebSocketError:
                    break

        @self.app.route("/settings", methods=["GET"])
        async def get_settings(request):
            try:
                return send_file(
                    "settings.json",
                    content_type="application/json",
                )
            except:
                return "file not found", 404
        @self.app.route("/settings", methods=["POST"])
        async def update_settings(request):
            try:
                settings = request.json
                with open("settings.json", "w") as f:
                    settings_data = {
                        "mode" : settings["mode"],
                        "ssid" : settings["ssid"],
                        "password" : settings["password"],
                        "device_id": settings.get("device_id", ""),
                        "device_secret": settings.get("device_secret", ""),
                        "api_base": settings.get("api_base", ""),
                        "poll_ms": settings.get("poll_ms", 3000),
                    }
                    json_dump(settings_data, f)
                return "Success", 200
            except:
                return "Invalid Settings", 400

    def start_server(self):
        """returns awaitable coroutine"""
        return self.app.start_server(host="0.0.0.0", port=80)

