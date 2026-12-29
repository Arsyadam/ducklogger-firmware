import time

import verified_requests as requests

try:
    import ujson as json
except ImportError:
    import json

from settings import Settings

HEARTBEAT_MS = 60_000
# Long DuckyScript payloads (for example the RustDesk install line) need more than 30s to type.
SCRIPT_WAIT_MS = 120_000


def cloud_enabled():
    return Settings().cloud_enabled()


def _headers(settings):
    return {
        "Authorization": "Device {}:{}".format(settings.device_id, settings.device_secret),
        "Content-Type": "application/json",
    }


def _request(method, url, settings, body=None):
    payload = None if body is None else json.dumps(body)
    if method == "GET":
        response = requests.get(url, headers=_headers(settings))
    else:
        response = requests.post(url, headers=_headers(settings), data=payload)
    try:
        status = response.status_code
        text = response.text
    finally:
        response.close()
    return status, text


def _revoked(status):
    return status in (401, 404)


def _unpair_if_revoked(status):
    if _revoked(status):
        from unpair import unpair_and_reboot

        unpair_and_reboot()


def send_heartbeat(settings, uptime_s):
    url = "{}/v1/devices/{}/heartbeat".format(settings.api_base, settings.device_id)
    status, _ = _request(
        "POST",
        url,
        settings,
        {"fw_version": "0.2-cloud", "uptime_s": uptime_s, "mode": "sta"},
    )
    _unpair_if_revoked(status)
    return status == 204


def _log_push_fail(status, detail, chunk):
    try:
        preview = (chunk or "")[:48]
        with open("cloud_push.err", "a") as handle:
            handle.write("st={} {!r} chunk={!r}\n".format(status, detail, preview))
    except OSError:
        pass


def _load_seq():
    try:
        with open("cloud_seq.txt") as handle:
            value = int(handle.read().strip())
            return value if value > 0 else 1
    except (OSError, ValueError):
        return 1


def _save_seq(seq):
    try:
        with open("cloud_seq.txt", "w") as handle:
            handle.write(str(seq))
    except OSError:
        pass


def push_log(settings, text, seq):
    url = "{}/v1/devices/{}/logs".format(settings.api_base, settings.device_id)
    try:
        status, body = _request("POST", url, settings, {"seq": seq, "text": text})
    except Exception as exc:
        _log_push_fail("exc", str(exc), text)
        raise
    _unpair_if_revoked(status)
    if status in (200, 202):
        return True
    # Older panels returned 409 on duplicate seq after re-pair; treat as uploaded.
    if status == 409:
        return True
    _log_push_fail(status, body, text)
    return False


def poll_command(settings):
    url = "{}/v1/devices/{}/commands/next".format(settings.api_base, settings.device_id)
    status, text = _request("GET", url, settings)
    _unpair_if_revoked(status)
    if status == 204 or not text:
        return None
    if status != 200:
        return None
    return json.loads(text)


def ack_command(settings, command_id, status, message=None):
    url = "{}/v1/devices/{}/commands/{}/ack".format(
        settings.api_base, settings.device_id, command_id
    )
    body = {"status": status}
    if message:
        body["message"] = message
    code, _ = _request("POST", url, settings, body)
    return code == 204


async def cloud_loop(log, scripts, script_execution):
    import asyncio

    settings = Settings()
    if not settings.cloud_enabled():
        return

    seq = _load_seq()
    last_heartbeat = 0
    backoff_ms = 1000
    started = time.ticks_ms()

    while True:
        try:
            now = time.ticks_ms()
            if time.ticks_diff(now, last_heartbeat) >= HEARTBEAT_MS or last_heartbeat == 0:
                uptime_s = time.ticks_diff(now, started) // 1000
                if send_heartbeat(settings, uptime_s):
                    last_heartbeat = now

            if log.cloud_queue is not None and not log.cloud_queue.is_empty():
                chunk = log.cloud_queue.dequeue()
                try:
                    if push_log(settings, chunk, seq):
                        seq += 1
                        _save_seq(seq)
                    else:
                        log.cloud_queue.enqueue(chunk)
                        await asyncio.sleep_ms(backoff_ms)
                        backoff_ms = min(backoff_ms * 2, 60_000)
                        continue
                except Exception as exc:
                    log.cloud_queue.enqueue(chunk)
                    _log_push_fail("loop", str(exc), chunk)
                    await asyncio.sleep_ms(backoff_ms)
                    backoff_ms = min(backoff_ms * 2, 60_000)
                    continue

            command = poll_command(settings)
            if command and command.get("type") == "unpair":
                ack_command(settings, command.get("command_id"), "done", "unpaired")
                from unpair import unpair_and_reboot

                unpair_and_reboot()
            if command and command.get("type") == "duckyscript":
                scripts.enqueue(command.get("body") or "")
                result = "failed"
                message = "timeout"
                waited = 0
                while script_execution.is_empty() and waited < SCRIPT_WAIT_MS:
                    await asyncio.sleep_ms(50)
                    waited += 50
                if not script_execution.is_empty():
                    message = script_execution.dequeue()
                    result = "done" if message == "Success" else "failed"
                ack_command(settings, command.get("command_id"), result, message)

            backoff_ms = 1000
            await asyncio.sleep_ms(settings.poll_ms)
        except Exception:
            await asyncio.sleep_ms(backoff_ms)
            backoff_ms = min(backoff_ms * 2, 60_000)
