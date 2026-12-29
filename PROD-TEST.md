# Production test (ducklogger.apps.grok.bot)

Based on [Itsmmdoha/duckLogger](https://github.com/Itsmmdoha/duckLogger) hardware flow + DuckLogger cloud pairing.

## 1. Flash ESP

```powershell
cd D:\Code\Home\ducklogger-firmware
python flasher.py --port COM13 --non-interactive
```

Close Serial Monitor so COM13 is free.

## 2. Panel

1. Open **https://ducklogger.apps.grok.bot** and sign in.
2. **Connect** → step 1 → **Generate code**.
3. Copy pairing code and confirm server URL shows **https://ducklogger.apps.grok.bot**.

## 3. Captive portal

1. Forget old **duckLogger** Wi‑Fi on phone/PC.
2. Join **duckLogger** (open).
3. Open **http://192.168.4.1/setup** if no popup.
4. Enter: device name → pairing code → **Server URL = https://ducklogger.apps.grok.bot** → home Wi‑Fi → **Connect**.

## 4. Finish

1. Connect step 2 → device **Online**.
2. **Continue setup** for logger / RustDesk on `/devices/{id}/setup`.
3. Logger: type on the **PC keyboard** (USB host), not the browser. Panel should show chunks within ~1–3s.

## 5. If panel shows 0 chunks (ESP debug)

1. On the same Wi‑Fi as the ESP, open **`http://<esp-lan-ip>/diag/keyboard`** — check `logged_chars` and `log_tail`.
2. On the board (USB serial REPL): `open("cloud_push.err").read()` for failed `POST /logs` status codes.
3. REPL smoke test: `from settings import Settings; from cloud_client import push_log; push_log(Settings(), "REPL-TEST", 99999)`.

Prod API expects pairing code (401 without it). ESP uses verified HTTPS + `/certs/server-root-ca.der` to prod only.