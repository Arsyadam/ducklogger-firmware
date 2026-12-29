param([string]$Port = "COM13", [int]$MaxWaitSec = 600)
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$deadline = (Get-Date).AddSeconds($MaxWaitSec)
Write-Host "Waiting for $Port (up to $MaxWaitSec s). Close Serial Monitor / unplug-replug if stuck."
while ((Get-Date) -lt $deadline) {
    $r = python -m mpremote connect $Port exec pass 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Port open. Flashing..."
        python flasher.py --port $Port --non-interactive
        exit $LASTEXITCODE
    }
    Write-Host "$(Get-Date -Format 'HH:mm:ss') still locked..."
    Start-Sleep -Seconds 5
}
Write-Host "Timeout: could not open $Port"
exit 1