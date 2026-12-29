# End-to-end captive checks when PC is joined to duckLogger (or routed to 192.168.4.1).
param(
  [string]$ApIp = "192.168.4.1",
  [string]$SetupUrl = "http://192.168.4.1/setup"
)

$ErrorActionPreference = "Stop"
$failed = @()

function Fail($msg) {
  $script:failed += $msg
  Write-Host "FAIL: $msg" -ForegroundColor Red
}

function Pass($msg) {
  Write-Host "OK: $msg" -ForegroundColor Green
}

Write-Host "Captive verify -> $ApIp (PC must be on duckLogger Wi-Fi)" -ForegroundColor Cyan

try {
  $setup = Invoke-WebRequest -Uri "$SetupUrl" -UseBasicParsing -TimeoutSec 8
  if ($setup.StatusCode -ne 200) { Fail "GET /setup status $($setup.StatusCode)" }
  elseif ($setup.Content -notmatch "Connect") { Fail "GET /setup missing setup page content" }
  else { Pass "GET /setup -> 200" }
} catch {
  Fail "GET /setup unreachable ($($_.Exception.Message)). Join Wi-Fi duckLogger or skip this script."
}

$probePaths = @(
  "/hotspot-detect.html",
  "/generate_204",
  "/connecttest.txt"
)

foreach ($p in $probePaths) {
  try {
    $r = Invoke-WebRequest -Uri "http://${ApIp}${p}" -MaximumRedirection 0 -UseBasicParsing -TimeoutSec 8 -ErrorAction SilentlyContinue
  } catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 302) {
      $loc = $_.Exception.Response.Headers.Location
      if ($loc -match "/setup") { Pass "$p -> 302 setup" }
      else { Fail "$p redirect to $loc" }
      continue
    }
    Fail "$p probe: $($_.Exception.Message)"
    continue
  }
  if ($r.StatusCode -eq 302 -and $r.Headers.Location -match "/setup") { Pass "$p -> 302 setup" }
  elseif ($p -eq "/hotspot-detect.html" -and $r.Content -match "Success") { Fail "$p still returns Apple Success body" }
  elseif ($p -eq "/generate_204" -and $r.StatusCode -eq 204) { Fail "$p returned 204 (no captive)" }
  else { Fail "$p unexpected status $($r.StatusCode)" }
}

try {
  $ns = nslookup google.com $ApIp 2>&1 | Out-String
  if ($ns -match "192\.168\.4\.1") { Pass "DNS google.com -> 192.168.4.1" }
  else { Fail "DNS hijack not returning AP IP. Output: $ns" }
} catch {
  Fail "nslookup: $($_.Exception.Message)"
}

if ($failed.Count -gt 0) {
  Write-Host "`n$($failed.Count) check(s) failed." -ForegroundColor Red
  exit 1
}

Write-Host "`nAll captive checks passed." -ForegroundColor Green
exit 0