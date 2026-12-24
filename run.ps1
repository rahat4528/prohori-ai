# Prohori AI - Unified Windows Stack Launcher (PowerShell 5.1 Safe)
# Default: Binds 127.0.0.1 (loopback only), generates or heals PROHORI_API_KEY in .env,
# installs dependencies, checks busy ports, verifies all 5 services start, and tracks PIDs.
# Usage:
#   .\run.ps1             Start all 5 services on 127.0.0.1
#   .\run.ps1 -Stop       Stop only tracked Prohori processes
#   .\run.ps1 -Lan        Bind 0.0.0.0 instead of 127.0.0.1 (trusted LAN only)
#   .\run.ps1 -Reload     Enable uvicorn --reload for development
#   .\run.ps1 -NoBrowser  Skip opening the browser automatically

[CmdletBinding()]
param(
    [switch]$Stop,
    [switch]$Lan,
    [switch]$Reload,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$scriptDir = $scriptDir.TrimEnd('\').TrimEnd('/')
$pidFile = Join-Path $scriptDir ".prohori.pids.json"
$logDir = Join-Path $env:TEMP "prohori_logs"
Set-Location $scriptDir

function Test-PlaceholderKey {
    param([string]$Value)
    if ([string]::IsNullOrWhiteSpace($Value)) { return $true }
    $clean = $Value.Trim().Trim('"').Trim("'")
    if ([string]::IsNullOrWhiteSpace($clean)) { return $true }
    if ($clean.ToUpper().StartsWith("CHANGE_ME")) { return $true }
    if ($clean.StartsWith("<") -and $clean.EndsWith(">")) { return $true }
    return $false
}

function New-HexSecret {
    param([int]$ByteCount)
    $bytes = New-Object byte[] $ByteCount
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        if ($rng -is [IDisposable]) { $rng.Dispose() }
    }
    return [BitConverter]::ToString($bytes).Replace("-", "").ToLower()
}

function Test-IsProhoriProcess {
    param([int]$ProcessId)
    try {
        $proc = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
        if (-not $proc) { return $false }
        $cim = Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
        if (-not $cim -or [string]::IsNullOrWhiteSpace($cim.CommandLine)) {
            return ($proc.ProcessName -in @("powershell", "pwsh", "python", "node", "cmd"))
        }
        $cmd = $cim.CommandLine.ToLower()
        return (
            $cmd.Contains("app.main:app") -or
            $cmd.Contains("sensors.deception") -or
            $cmd.Contains("sensors.ratelimiter") -or
            $cmd.Contains("sensors.discovery") -or
            $cmd.Contains("prohori") -or
            $cmd.Contains($scriptDir.ToLower())
        )
    } catch {
        return $false
    }
}

function Stop-TrackedProcesses {
    if (-not (Test-Path $pidFile)) {
        Write-Host "[*] No tracked Prohori PIDs found (.prohori.pids.json)." -ForegroundColor Yellow
        return
    }
    try {
        $entries = Get-Content $pidFile -Raw | ConvertFrom-Json
        foreach ($entry in $entries) {
            $pidVal = [int]$entry.pid
            if (Test-IsProhoriProcess -ProcessId $pidVal) {
                Write-Host "[*] Stopping $($entry.name) (PID $pidVal)..." -ForegroundColor Yellow
                & taskkill /PID $pidVal /T /F *> $null
                if ($LASTEXITCODE -ne 0) {
                    Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue
                }
            }
            if ($entry.PSObject.Properties['port'] -and $entry.port) {
                $portListeners = Get-NetTCPConnection -LocalPort ([int]$entry.port) -State Listen -ErrorAction SilentlyContinue
                foreach ($ln in $portListeners) {
                    $childPid = [int]$ln.OwningProcess
                    if ($childPid -gt 0 -and (Test-IsProhoriProcess -ProcessId $childPid)) {
                        Write-Host "[*] Cleaning orphaned $($entry.name) listener on port $($entry.port) (PID $childPid)..." -ForegroundColor Yellow
                        & taskkill /PID $childPid /T /F *> $null
                        if ($LASTEXITCODE -ne 0) {
                            Stop-Process -Id $childPid -Force -ErrorAction SilentlyContinue
                        }
                    }
                }
            }
        }
    } catch {
        Write-Warning "Could not parse $pidFile cleanly: $_"
    }
    Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    Write-Host "[+] Stopped tracked Prohori processes." -ForegroundColor Green
}

function Resolve-PythonRuntime {
    $candidates = @(
        @{ cmd = "py"; args = @("-3.13") },
        @{ cmd = "py"; args = @("-3.12") },
        @{ cmd = "py"; args = @("-3.11") },
        @{ cmd = "python"; args = @() }
    )
    $sawStoreStub = $false
    foreach ($cand in $candidates) {
        $cmdInfo = Get-Command $cand.cmd -ErrorAction SilentlyContinue
        if (-not $cmdInfo) { continue }
        $exePath = $cmdInfo.Source
        if ($cand.cmd -eq "python" -and $exePath -and ($exePath -like "*\Microsoft\WindowsApps\*")) {
            $sawStoreStub = $true
            continue
        }
        $prevEAP = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        try {
            $verArgs = @($cand.args + @("-c", "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}')"))
            $out = & $cand.cmd @verArgs 2>$null
            $rc = $LASTEXITCODE
        } finally {
            $ErrorActionPreference = $prevEAP
        }
        if ($rc -ne 0 -or [string]::IsNullOrWhiteSpace($out)) { continue }
        $parts = ($out | Select-Object -First 1).ToString().Trim().Split(".")
        if ($parts.Length -ge 2) {
            $maj = [int]$parts[0]
            $min = [int]$parts[1]
            if ($maj -eq 3 -and $min -ge 11 -and $min -le 13) {
                return @{ cmd = $cand.cmd; args = $cand.args; version = "$maj.$min"; path = $exePath }
            }
        }
    }
    if ($sawStoreStub) {
        Write-Host "[ERROR] Only the Windows Store python.exe stub was found in PATH." -ForegroundColor Red
        Write-Host "  Install Python 3.12 or 3.13 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH')," -ForegroundColor Yellow
        Write-Host "  and disable App execution aliases for python.exe / python3.exe in Windows Settings." -ForegroundColor Yellow
    } else {
        Write-Host "[ERROR] Python 3.11-3.13 is required (3.10 or older and 3.14+ are unsupported)." -ForegroundColor Red
        Write-Host "  Install from https://www.python.org/downloads/ and tick 'Add python.exe to PATH'." -ForegroundColor Yellow
    }
    exit 1
}

function Test-NodeRuntime {
    if (-not (Get-Command "node" -ErrorAction SilentlyContinue) -or -not (Get-Command "npm" -ErrorAction SilentlyContinue)) {
        Write-Host "[ERROR] Node.js 22 LTS (>=22.12) or >=20.19 and npm are required: https://nodejs.org/" -ForegroundColor Red
        exit 1
    }
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $nodeVerRaw = ((& node --version 2>$null) | Select-Object -First 1).ToString().Trim()
        $nodeRc = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    if ($nodeRc -ne 0 -or -not ($nodeVerRaw -match '^v?(\d+)\.(\d+)\.(\d+)')) {
        Write-Host "[ERROR] Unable to detect Node.js version cleanly (got: $nodeVerRaw)." -ForegroundColor Red
        exit 1
    }
    $maj = [int]$Matches[1]
    $min = [int]$Matches[2]
    $supported = (($maj -eq 20 -and $min -ge 19) -or ($maj -eq 22 -and $min -ge 12) -or ($maj -ge 23))
    if (-not $supported) {
        Write-Host "[ERROR] Node.js 22 LTS (>=22.12) or ^20.19 is required for Vite 8. Found: $nodeVerRaw" -ForegroundColor Red
        exit 1
    }
    return $nodeVerRaw
}

if ($Stop) {
    Stop-TrackedProcesses
    exit 0
}

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "          PROHORI AI - Unified Local Stack Launcher" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Cyan

# 1. Verify Python 3.11-3.13 & Node >= 20.19
$pyRuntime = Resolve-PythonRuntime
Write-Host "[+] Python $($pyRuntime.version) detected ($($pyRuntime.path))." -ForegroundColor Green
$nodeVer = Test-NodeRuntime
Write-Host "[+] Node.js $nodeVer detected." -ForegroundColor Green

# 2. Initialize or self-heal placeholder .env (unless DEMO_MODE=true)
$envPath = Join-Path $scriptDir ".env"
$examplePath = Join-Path $scriptDir ".env.example"
if (-not (Test-Path $envPath)) {
    $generatedKey = New-HexSecret -ByteCount 24
    $pgPass = New-HexSecret -ByteCount 16
    $template = Get-Content $examplePath -Raw -Encoding UTF8
    $content = $template.Replace("PROHORI_API_KEY=CHANGE_ME_GENERATE_RANDOM_KEY", "PROHORI_API_KEY=$generatedKey")
    $content = $content.Replace("POSTGRES_PASSWORD=CHANGE_ME_BEFORE_DOCKER_UP", "POSTGRES_PASSWORD=$pgPass")
    [System.IO.File]::WriteAllText($envPath, $content, [System.Text.UTF8Encoding]::new($false))
    $maskedKey = $generatedKey.Substring(0, 4)
    Write-Host "[+] Created .env with a generated random PROHORI_API_KEY." -ForegroundColor Green
    Write-Host "    PROHORI_API_KEY=$maskedKey... (saved to .env)" -ForegroundColor Yellow
} else {
    $rawLines = Get-Content $envPath -Encoding UTF8
    $isDemoEnv = $false
    foreach ($ln in $rawLines) {
        if ($ln.Trim() -match '^DEMO_MODE\s*=\s*["'']?(1|true|yes)["'']?$') {
            $isDemoEnv = $true
        }
    }
    if (-not $isDemoEnv) {
        $healed = $false
        $hasKeyLine = $false
        $outLines = New-Object System.Collections.Generic.List[string]
        foreach ($ln in $rawLines) {
            if ($ln -match '^PROHORI_API_KEY=(.*)$') {
                $hasKeyLine = $true
                if (Test-PlaceholderKey -Value $Matches[1]) {
                    $newKey = New-HexSecret -ByteCount 24
                    $outLines.Add("PROHORI_API_KEY=$newKey")
                    $healed = $true
                    Write-Host "[+] Replaced placeholder PROHORI_API_KEY in .env with $($newKey.Substring(0,4))... (saved to .env)" -ForegroundColor Yellow
                } else {
                    $outLines.Add($ln)
                }
            } elseif ($ln -match '^POSTGRES_PASSWORD=(.*)$' -and (Test-PlaceholderKey -Value $Matches[1])) {
                $newPg = New-HexSecret -ByteCount 16
                $outLines.Add("POSTGRES_PASSWORD=$newPg")
                $healed = $true
            } else {
                $outLines.Add($ln)
            }
        }
        if (-not $hasKeyLine) {
            $newKey = New-HexSecret -ByteCount 24
            $outLines.Add("PROHORI_API_KEY=$newKey")
            $healed = $true
            Write-Host "[+] Added missing PROHORI_API_KEY to .env: $($newKey.Substring(0,4))... (saved to .env)" -ForegroundColor Yellow
        }
        if ($healed) {
            [System.IO.File]::WriteAllText($envPath, ($outLines -join "`r`n") + "`r`n", [System.Text.UTF8Encoding]::new($false))
        }
    }
}

# 3. Ensure Python .venv & verify required runtime imports
$venvDir = Join-Path $scriptDir ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Host "[*] Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    $venvArgs = @($pyRuntime.args + @("-m", "venv", $venvDir))
    & $pyRuntime.cmd @venvArgs
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPython)) {
        Write-Host "[ERROR] Failed to create Python .venv (exit code $LASTEXITCODE)." -ForegroundColor Red
        exit 1
    }
}

$prevEAP = $ErrorActionPreference
$ErrorActionPreference = "Continue"
try {
    & $venvPython -c "import fastapi, uvicorn, sqlalchemy, aiosqlite, httpx, websockets, pydantic_settings, dotenv" 2>$null
    $impRc = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $prevEAP
}
if ($impRc -ne 0) {
    Write-Host "[*] Installing runtime Python dependencies (requirements.txt)..." -ForegroundColor Yellow
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $venvPython -m pip install -r (Join-Path $scriptDir "requirements.txt")
        $pipRc = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    if ($pipRc -ne 0) {
        Write-Host "[ERROR] pip install failed (exit code $pipRc)." -ForegroundColor Red
        exit 1
    }
    $prevEAP = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $venvPython -c "import fastapi, uvicorn, sqlalchemy, aiosqlite, httpx, websockets, pydantic_settings, dotenv" 2>$null
        $impRc2 = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEAP
    }
    if ($impRc2 -ne 0) {
        Write-Host "[ERROR] Runtime Python imports still fail after install." -ForegroundColor Red
        exit 1
    }
}

# 4. Install frontend dependencies via lockfile inside web\
$viteBin = Join-Path $scriptDir "web\node_modules\.bin\vite.cmd"
if (-not (Test-Path $viteBin)) {
    Write-Host "[*] Installing frontend dependencies (npm ci in web\)..." -ForegroundColor Yellow
    Push-Location (Join-Path $scriptDir "web")
    try {
        if (Test-Path "package-lock.json") {
            & npm.cmd ci
        } else {
            & npm.cmd install
        }
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[ERROR] npm frontend dependency installation failed (exit code $LASTEXITCODE)." -ForegroundColor Red
            exit 1
        }
    } finally {
        Pop-Location
    }
}

# Stop only previously tracked Prohori PIDs before checking ports
Stop-TrackedProcesses

# 5. Pre-launch busy-port detection across all 5 service ports
$portChecks = @(
    @{ port = 8000; name = "Event API" },
    @{ port = 8081; name = "Deception Honeypot" },
    @{ port = 8082; name = "API Abuse Guard" },
    @{ port = 8083; name = "Discovery Sensor" },
    @{ port = 3000; name = "Web Console" }
)
foreach ($pc in $portChecks) {
    $listening = Get-NetTCPConnection -LocalPort $pc.port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listening) {
        Write-Host "[ERROR] Port $($pc.port) ($($pc.name)) is already in use by PID $($listening.OwningProcess)." -ForegroundColor Red
        Write-Host "  Run .\run.ps1 -Stop or stop that PID before launching." -ForegroundColor Yellow
        exit 1
    }
}

$bindHost = if ($Lan) { "0.0.0.0" } else { "127.0.0.1" }
$reloadFlag = if ($Reload) { "--reload" } else { "" }

# 6. Load non-placeholder .env settings into current process & export to child service windows
$envVarsToPropagate = @{
    "PYTHONPATH" = "$scriptDir\api;$scriptDir"
}
$allowedKeys = @(
    "PROHORI_API_KEY",
    "DEMO_MODE",
    "ENABLE_LAN_SCAN",
    "PROHORI_DATA_DIR",
    "API_RATE_LIMIT_MAX_REQUESTS",
    "API_RATE_LIMIT_WINDOW_SECONDS"
)
$configuredApiKey = ""
if (Test-Path $envPath) {
    foreach ($rawLine in (Get-Content $envPath -Encoding UTF8)) {
        $line = $rawLine.Trim()
        if ([string]::IsNullOrWhiteSpace($line) -or $line.StartsWith("#") -or -not $line.Contains("=")) { continue }
        $eqIdx = $line.IndexOf("=")
        $key = $line.Substring(0, $eqIdx).Trim()
        $value = $line.Substring($eqIdx + 1).Trim().Trim('"').Trim("'")
        if ($allowedKeys -contains $key) {
            if ($key -eq "PROHORI_API_KEY" -and (Test-PlaceholderKey -Value $value)) {
                continue
            }
            if (-not [string]::IsNullOrWhiteSpace($value)) {
                Set-Item "Env:$key" $value
                $envVarsToPropagate[$key] = $value
                if ($key -eq "PROHORI_API_KEY") { $configuredApiKey = $value }
            }
        }
    }
}

New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$sharedEnvLines = New-Object System.Collections.Generic.List[string]
foreach ($k in $envVarsToPropagate.Keys) {
    $escaped = $envVarsToPropagate[$k].Replace("'", "''")
    $sharedEnvLines.Add("`$env:$k = '$escaped'")
}
$sharedEnvPrefix = ($sharedEnvLines -join "; ")

$services = @(
    @{
        name = "Event API"
        port = 8000
        url = "http://127.0.0.1:8000/healthz"
        log = (Join-Path $logDir "api.log")
        cmd = "Set-Location -LiteralPath '$($scriptDir.Replace("'","''"))'; $sharedEnvPrefix; & '$($venvPython.Replace("'","''"))' -m uvicorn app.main:app --host $bindHost --port 8000 --no-proxy-headers $reloadFlag 2>&1 | Tee-Object -FilePath '$(Join-Path $logDir "api.log")'"
    },
    @{
        name = "Deception Honeypot"
        port = 8081
        url = "http://127.0.0.1:8081/healthz"
        log = (Join-Path $logDir "deception.log")
        cmd = "Set-Location -LiteralPath '$($scriptDir.Replace("'","''"))'; $sharedEnvPrefix; `$env:EVENT_API_URL = 'http://127.0.0.1:8000'; & '$($venvPython.Replace("'","''"))' -m uvicorn sensors.deception.main:app --host $bindHost --port 8081 --no-proxy-headers $reloadFlag 2>&1 | Tee-Object -FilePath '$(Join-Path $logDir "deception.log")'"
    },
    @{
        name = "API Abuse Guard"
        port = 8082
        url = "http://127.0.0.1:8082/healthz"
        log = (Join-Path $logDir "ratelimiter.log")
        cmd = "Set-Location -LiteralPath '$($scriptDir.Replace("'","''"))'; $sharedEnvPrefix; `$env:UPSTREAM_URL = 'http://127.0.0.1:8000'; `$env:EVENT_API_URL = 'http://127.0.0.1:8000'; & '$($venvPython.Replace("'","''"))' -m uvicorn sensors.ratelimiter.main:app --host $bindHost --port 8082 --no-proxy-headers $reloadFlag 2>&1 | Tee-Object -FilePath '$(Join-Path $logDir "ratelimiter.log")'"
    },
    @{
        name = "Discovery Sensor"
        port = 8083
        url = "http://127.0.0.1:8083/healthz"
        log = (Join-Path $logDir "discovery.log")
        cmd = "Set-Location -LiteralPath '$($scriptDir.Replace("'","''"))'; $sharedEnvPrefix; `$env:EVENT_API_URL = 'http://127.0.0.1:8000'; & '$($venvPython.Replace("'","''"))' -m uvicorn sensors.discovery.main:app --host $bindHost --port 8083 --no-proxy-headers $reloadFlag 2>&1 | Tee-Object -FilePath '$(Join-Path $logDir "discovery.log")'"
    },
    @{
        name = "Web Console"
        port = 3000
        url = "http://127.0.0.1:3000/"
        log = (Join-Path $logDir "web.log")
        cmd = "Set-Location -LiteralPath '$(Join-Path $scriptDir "web" | ForEach-Object { $_.Replace("'","''") })'; `$env:VITE_HOST = '$bindHost'; & npm.cmd run dev 2>&1 | Tee-Object -FilePath '$(Join-Path $logDir "web.log")'"
    }
)

$spawned = @()
foreach ($svc in $services) {
    Remove-Item $svc.log -Force -ErrorAction SilentlyContinue
    $proc = Start-Process powershell -PassThru -ArgumentList @("-NoProfile", "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $svc.cmd)
    $spawned += @{ name = $svc.name; port = $svc.port; pid = $proc.Id; url = $svc.url; log = $svc.log }
}
$spawned | ConvertTo-Json | Set-Content $pidFile -Encoding UTF8

# 7. Poll readiness of all 5 services (60s timeout); tear down on failure with log tail
Write-Host "[*] Waiting for all 5 services to become ready (up to 60s)..." -ForegroundColor Yellow
$readyMap = @{}
$deadline = (Get-Date).AddSeconds(60)
while ((Get-Date) -lt $deadline -and $readyMap.Count -lt $services.Count) {
    foreach ($svc in $services) {
        if ($readyMap.ContainsKey($svc.name)) { continue }
        try {
            $resp = Invoke-WebRequest -Uri $svc.url -UseBasicParsing -TimeoutSec 5
            if ($resp.StatusCode -eq 200) {
                $readyMap[$svc.name] = $true
            }
        } catch {}
    }
    if ($readyMap.Count -lt $services.Count) {
        Start-Sleep -Milliseconds 500
    }
}

if ($readyMap.Count -lt $services.Count) {
    Write-Host "[ERROR] One or more services failed readiness checks within 60s:" -ForegroundColor Red
    foreach ($svc in $services) {
        if (-not $readyMap.ContainsKey($svc.name)) {
            Write-Host "  - $($svc.name) ($($svc.url)) NOT READY. Tail of $($svc.log):" -ForegroundColor Yellow
            if (Test-Path $svc.log) {
                Get-Content $svc.log -Tail 20 | ForEach-Object { Write-Host "    $_" }
            }
        }
    }
    Stop-TrackedProcesses
    exit 1
}

Write-Host "`n[+] All 5 Prohori services are ready and bound to $bindHost (tracked in .prohori.pids.json)." -ForegroundColor Green
Write-Host "  Console: http://127.0.0.1:3000  |  API Docs: http://127.0.0.1:8000/docs" -ForegroundColor White
Write-Host "  Stop cleanly later with: .\start_all.bat -Stop  (or .\run.ps1 -Stop)" -ForegroundColor Cyan
if ($configuredApiKey) {
    $masked = $configuredApiKey.Substring(0, [Math]::Min(4, $configuredApiKey.Length))
    $copiedNote = ""
    if (-not $NoBrowser -and -not $env:PROHORI_NO_BROWSER) {
        try {
            Set-Clipboard -Value $configuredApiKey
            $copiedNote = " (copied to clipboard - press Ctrl+V in Operator Sign-In)"
        } catch {}
    }
    Write-Host "  Operator Sign-In: PROHORI_API_KEY=$masked...$copiedNote" -ForegroundColor Yellow
    Write-Host "    (Saved in .env if you ever need to copy it again.)" -ForegroundColor DarkGray
} else {
    Write-Host "  DEMO_MODE=true active (unprotected local demo mode)." -ForegroundColor Yellow
}

if (-not $NoBrowser -and -not $env:PROHORI_NO_BROWSER) {
    try {
        Start-Process "http://127.0.0.1:3000"
    } catch {}
}
