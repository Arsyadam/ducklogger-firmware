@echo off
cd /d "%~dp0.."
echo Close Serial Monitor first. COM default COM13.
python scripts\diagnose_keyboard.py %1
exit /b %ERRORLEVEL%