@echo off
cd /d "%~dp0.."
python scripts\find_esp_ip.py %*
exit /b %ERRORLEVEL%