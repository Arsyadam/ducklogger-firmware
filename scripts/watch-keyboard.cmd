@echo off
setlocal
cd /d "%~dp0.."

if "%~1"=="" (
  echo Usage: watch-keyboard.cmd ESP_LAN_IP
  echo Example: watch-keyboard.cmd 192.168.1.50
  echo Do NOT use 192.168.x.x — that is a placeholder.
  echo.
  echo To find ESP IP:  scripts\find-esp.cmd
  echo.
  set /p ESP_IP="ESP IP on your Wi-Fi: "
) else (
  set ESP_IP=%~1
)

if "%ESP_IP%"=="" (
  echo No IP given.
  exit /b 1
)

python scripts\watch_keyboard.py --esp-ip %ESP_IP%
exit /b %ERRORLEVEL%