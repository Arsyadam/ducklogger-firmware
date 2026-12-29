@echo off
setlocal
cd /d "%~dp0.."
echo === 1) Firmware unit tests (keyboard pipeline) ===
python -m unittest discover -s tests -q
if errorlevel 1 exit /b 1

echo.
echo === 2) Scan LAN for ESP /diag/keyboard ===
python scripts\find_esp_ip.py --timeout 0.4
set SCAN=%ERRORLEVEL%

echo.
echo === 3) UART hardware sniff on COM13 (20s — TYPE ON CH9350 NOW) ===
set PORT=COM13
if not "%~1"=="" set PORT=%~1
echo Using %PORT%. Close Serial Monitor first.
python -m mpremote connect %PORT% run scripts\board_uart_sniff.py
set SNIFF=%ERRORLEVEL%

echo.
echo === Summary ===
if %SCAN%==0 (
  echo [OK] ESP found on LAN — run scripts\watch-keyboard.cmd with that IP
) else (
  echo [--] No ESP on LAN ^(paired Wi-Fi? same network as PC?^)
)
if %SNIFF%==0 (
  echo Check output above for PASS_UART_CH9350 or FAIL_NO_UART_DATA
)
exit /b 0