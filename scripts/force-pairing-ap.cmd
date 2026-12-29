@echo off
set PORT=%1
if "%PORT%"=="" set PORT=COM13
echo Reset settings to pairing mode and reboot on %PORT% ...
echo Close serial monitor / other apps using the port first.
python -m mpremote connect %PORT% exec "import json; json.dump({'mode':'ap','ssid':'','password':'','device_id':'','device_secret':'','api_base':'','poll_ms':3000}, open('settings.json','w'))"
if errorlevel 1 goto fail
python -m mpremote connect %PORT% exec "from wifi_radio import ensure_pairing_ap; print('AP', ensure_pairing_ap())"
if errorlevel 1 goto fail
python -m mpremote connect %PORT% reset
echo Done. Wait 10s then join open Wi-Fi duckLogger (capital L).
exit /b 0
:fail
echo Failed. Unplug ESP, replug, retry.
exit /b 1