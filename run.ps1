# Prohori AI - Unified Windows Stack Launcher
# Default: Binds 127.0.0.1 (loopback only), generates a unique local PROHORI_API_KEY,
# installs pinned/lockfile dependencies, and tracks spawned PIDs in .prohori.pids.json.
# Usage:
#   .\run.ps1           Start all services on 127.0.0.1
#   .\run.ps1 -Stop     Stop only processes launched by run.ps1
#   .\run.ps1 -Lan      Bind 0.0.0.0 instead of 127.0.0.1 (trusted LAN only)
#   .\run.ps1 -Reload   Enable uvicorn --reload for development

[CmdletBinding()]
param(
    [switch]$Stop,
    [switch]$Lan,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$scriptDir = $scriptDir.TrimEnd('\').TrimEnd('/')
$pidFile = Join-Path $scriptDir ".prohori.pids.json"
Set-Location $scriptDir

function Stop-TrackedProcesses {
    if (-not (Test-Path $pidFile)) {
        Write-Host "[*] No tracked Prohori PIDs found (.prohori.pids.json)." -ForegroundColor Yellow
        return
    }
    try {
        $entries = Get-Content $pidFile -Raw | ConvertFrom-Json
        foreach ($entry in $entries) {
            $proc = Get-Process -Id $entry.pid -ErrorAction SilentlyContinue
            if ($proc) {
                Write-Host "[*] Stopping $($entry.name) (PID $($entry.pid))..." -ForegroundColor Yellow
                Stop-Process -Id $entry.pid -Force -ErrorAction SilentlyContinue
            }
        }
    } catch {
        Write-Warning "Could not parse $pidFile cleanly: $_"
    }
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    Write-Host "[+] Stopped tracked Prohori processes." -ForegroundColor Green
}

if ($Stop) {
    Stop-TrackedProcesses
    exit 0
}

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "          PROHORI AI - Unified Local Stack Launcher" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan

# 1. Verify Python & Node
$pythonCmd = $null
foreach ($candidate in @("python", "py")) {
    try {
        if ($candidate -eq "py") {
            & py -3 --version *> $null
            if ($LASTEXITCODE -eq 0) { $pythonCmd = "py -3"; break }
        } else {
            & python --version *> $null
            if ($LASTEXITCODE -eq 0) { $pythonCmd = "python"; break }
        }
    } catch {}
}
if (-not $pythonCmd) {
    Write-Error "Python 3.11+ is required in PATH (https://www.python.org/)."
    exit 1
}

try {
    $nodeVer = & node --version 2>&1
    Write-Host "[+] Node.js detected: $nodeVer" -ForegroundColor Green
} catch {
    Write-Error "Node.js 18+ and npm are required in PATH (https://nodejs.org/)."
    exit 1
}

# 2. Initialize .env with freshly generated random secret if missing
$envPath = Join-Path $scriptDir ".env"
$generatedKey = $null
if (-not (Test-Path $envPath)) {
    $bytes = New-Object byte[] 24
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $generatedKey = [BitConverter]::ToString($bytes).Replace("-", "").ToLower()

    $pgBytes = New-Object byte[] 16
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($pgBytes)
    $pgPass = [BitConverter]::ToString($pgBytes).Replace("-", "").ToLower()

    $template = Get-Content (Join-Path $scriptDir ".env.example") -Raw
    $content = $template.Replace("PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY", "PROHORI_API_KEY=$generatedKey")
    $content = $content.Replace("POSTGRES_PASSWORD=CHANGE_ME_BEFORE_DOCKER_UP", "POSTGRES_PASSWORD=$pgPass")
    [System.IO.File]::WriteAllText($envPath, $content, [System.Text.UTF8Encoding]::new($false))
    $maskedKey = $generatedKey.Substring(0, [Math]::Min(4, $generatedKey.Length))
    Write-Host "[+] Created .env with a generated random PROHORI_API_KEY." -ForegroundColor Green
    Write-Host "    PROHORI_API_KEY=$maskedKey… (saved to .env)" -ForegroundColor Yellow
}

# 3. Ensure Python .venv & dependencies
$venvPython = Join-Path $scriptDir ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "[*] Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    if ($pythonCmd -eq "py -3") { & py -3 -m venv (Join-Path $scriptDir ".venv") } else { & python -m venv (Join-Path $scriptDir ".venv") }
}

if (-not (Test-Path (Join-Path $scriptDir ".venv\Lib\site-packages\uvicorn"))) {
    Write-Host "[*] Installing runtime Python dependencies..." -ForegroundColor Yellow
    & $venvPython -m pip install -r (Join-Path $scriptDir "requirements.txt")
}

# 4. Install frontend dependencies via lockfile when missing
if (-not (Test-Path (Join-Path $scriptDir "web\node_modules\vite"))) {
    Write-Host "[*] Installing frontend dependencies (npm ci)..." -ForegroundColor Yellow
    if (Test-Path (Join-Path $scriptDir "web\package-lock.json")) {
        npm --prefix (Join-Path $scriptDir "web") ci
    } else {
        npm --prefix (Join-Path $scriptDir "web") install
    }
}

# Stop only previously tracked Prohori PIDs cleanly before restarting
Stop-TrackedProcesses

$bindHost = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }
$reloadFlag = if ($Reload) { "--reload" } else { "" }

# Propagate local .env auth/scan settings cleanly to all spawned child processes
$envLines = Get-Content $envPath -ErrorAction SilentlyContinue
$configuredApiKey = ""
$configuredDemoMode = ""
$configuredLanScan = ""
foreach ($line in $envLines) {
    if ($line -match '^PROHORI_API_KEY=(.*)$') {
        $configuredApiKey = $Matches[1].Trim().Trim('"').Trim("'")
    } elseif ($line -match '^DEMO_MODE=(.*)$') {
        $configuredDemoMode = $Matches[1].Trim().Trim('"').Trim("'")
    } elseif ($line -match '^ENABLE_LAN_SCAN=(.*)$') {
        $configuredLanScan = $Matches[1].Trim().Trim('"').Trim("'")
    }
}
$escKey = $configuredApiKey.Replace("'", "''")
$escDemo = $configuredDemoMode.Replace("'", "''")
$escLan = $configuredLanScan.Replace("'", "''")
$sharedEnvExports = "`$env:PYTHONPATH='$scriptDir\api;$scriptDir'; "
if ($configuredApiKey -and ($configuredApiKey -ne "CHANGE_ME_GENERATE_RANDOM_KEY")) {
    $sharedEnvExports += "`$env:PROHORI_API_KEY='$escKey'; "
}
if ($configuredDemoMode) {
    $sharedEnvExports += "`$env:DEMO_MODE='$escDemo'; "
}
if ($configuredLanScan) {
    $sharedEnvExports += "`$env:ENABLE_LAN_SCAN='$escLan'; "
}

$spawned = @()
$services = @(
    @{ name = "Event API"; cmd = "Set-Location '$scriptDir'; $sharedEnvExports & '$venvPython' -m uvicorn app.main:app --host $bindHost --port 8000 $reloadFlag" },
    @{ name = "Deception Honeypot"; cmd = "Set-Location '$scriptDir'; $sharedEnvExports `$env:EVENT_API_URL='http://127.0.0.1:8000'; & '$venvPython' -m uvicorn sensors.deception.main:app --host $bindHost --port 8081 $reloadFlag" },
    @{ name = "API Abuse Guard"; cmd = "Set-Location '$scriptDir'; $sharedEnvExports `$env:UPSTREAM_URL='http://127.0.0.1:8000'; `$env:EVENT_API_URL='http://127.0.0.1:8000'; & '$venvPython' -m uvicorn sensors.ratelimiter.main:app --host $bindHost --port 8082 $reloadFlag" },
    @{ name = "Discovery Sensor"; cmd = "Set-Location '$scriptDir'; $sharedEnvExports `$env:EVENT_API_URL='http://127.0.0.1:8000'; & '$venvPython' -m uvicorn sensors.discovery.main:app --host $bindHost --port 8083 $reloadFlag" },
    @{ name = "Web Console"; cmd = "Set-Location '$scriptDir'; `$env:VITE_HOST='$bindHost'; npm --prefix web run dev" }
)

foreach ($svc in $services) {
    $proc = Start-Process powershell -PassThru -ArgumentList "-NoExit", "-Command", $svc.cmd
    $spawned += @{ name = $svc.name; pid = $proc.Id }
}

$spawned | ConvertTo-Json | Set-Content $pidFile -Encoding UTF8

Write-Host "`n[+] Launched 5 Prohori services bound to $bindHost (tracked in .prohori.pids.json)." -ForegroundColor Green
Write-Host "  Console: http://127.0.0.1:3000  |  API: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "  Stop cleanly later with: .\run.ps1 -Stop" -ForegroundColor Cyan
if ($configuredApiKey -and ($configuredApiKey -ne "CHANGE_ME_GENERATE_RANDOM_KEY")) {
    Write-Host "  API Key active in .env (use Operator Sign-In in Web Console)." -ForegroundColor Yellow
}

$deadline = (Get-Date).AddSeconds(25)
while ((Get-Date) -lt $deadline) {
    try {
        $apiResp = Invoke-WebRequest -Uri "http://127.0.0.1:8000/healthz" -UseBasicParsing -TimeoutSec 2
        $webResp = Invoke-WebRequest -Uri "http://127.0.0.1:3000/" -UseBasicParsing -TimeoutSec 2
        if ($apiResp.StatusCode -eq 200 -and $webResp.StatusCode -eq 200) { break }
    } catch {}
    Start-Sleep -Milliseconds 500
}
try {
    Start-Process "http://127.0.0.1:3000"
} catch {}
