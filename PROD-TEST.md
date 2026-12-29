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

Prod API expects pairing code (401 without it). ESP uses verified HTTPS + `/certs/server-root-ca.der` to prod only.