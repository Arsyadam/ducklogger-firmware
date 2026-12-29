# Flash DuckLogger app onto ESP32-S3 (MicroPython already installed).
# Close Cursor serial monitor / other apps using the COM port first.
param(
    [string]$Port = "COM13"
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Write-Host "Flashing on $Port ..."
python -m pip install mpremote --quiet
python flasher.py --port $Port --non-interactive
Write-Host "Done. Join Wi-Fi duckLogger and open http://192.168.4.1/setup"
Write-Host "Server URL: https://ducklogger.apps.grok.bot"
Write-Host "Pairing code: generate on https://ducklogger.apps.grok.bot/connect (step 1)"