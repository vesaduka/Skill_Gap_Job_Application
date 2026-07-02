$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$BackendUrl = "http://127.0.0.1:8000"
$FrontendUrl = "http://127.0.0.1:5173"
$BackendLog = Join-Path $Root "backend_server.out.log"
$BackendErr = Join-Path $Root "backend_server.err.log"
$FrontendLog = Join-Path $Root "frontend_vite.out.log"
$FrontendErr = Join-Path $Root "frontend_vite.err.log"

function Read-DotEnv {
    $envPath = Join-Path $Root ".env"
    if (-not (Test-Path $envPath)) {
        throw ".env was not found. Copy .env.example to .env and fill in DB_PASSWORD first."
    }
    Get-Content $envPath | ForEach-Object {
        $line = $_.Trim()
        if ($line -and -not $line.StartsWith("#") -and $line.Contains("=")) {
            $parts = $line.Split("=", 2)
            [Environment]::SetEnvironmentVariable($parts[0], $parts[1], "Process")
        }
    }
}

function Test-Http($Url) {
    try {
        Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 3 | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Wait-Http($Url, $Name) {
    for ($i = 0; $i -lt 45; $i++) {
        if (Test-Http $Url) {
            Write-Host "$Name is ready: $Url"
            return
        }
        Start-Sleep -Seconds 1
    }
    throw "$Name did not become ready at $Url"
}

function Ensure-MySQL {
    $service = Get-Service -Name "MYSQL80" -ErrorAction SilentlyContinue
    if ($service -and $service.Status -ne "Running") {
        Write-Host "Starting MySQL service..."
        Start-Service "MYSQL80"
        Start-Sleep -Seconds 3
    }

    $dbName = $env:DB_NAME
    $dbUser = $env:DB_USER
    $dbPassword = $env:DB_PASSWORD
    if (-not $dbName -or -not $dbUser) {
        throw "DB_NAME and DB_USER must be set in .env"
    }

    $env:MYSQL_PWD = $dbPassword
    $showDb = mysql -u $dbUser -e "SHOW DATABASES LIKE '$dbName';"
    if (-not ($showDb -match $dbName)) {
        Write-Host "Creating database schema..."
        Get-Content -Raw (Join-Path $Root "backend/schema.sql") | mysql -u $dbUser
    }
    Remove-Item Env:\MYSQL_PWD -ErrorAction SilentlyContinue
}

function Start-Backend {
    $connections = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        Stop-Process -Id $connection.OwningProcess -Force -ErrorAction SilentlyContinue
    }
    Write-Host "Starting backend..."
    Start-Process -FilePath (Join-Path $Root "venv/Scripts/python.exe") `
        -ArgumentList "-m","uvicorn","backend.main:app","--host","127.0.0.1","--port","8000" `
        -WorkingDirectory $Root `
        -RedirectStandardOutput $BackendLog `
        -RedirectStandardError $BackendErr `
        -WindowStyle Hidden
    Wait-Http "$BackendUrl/health" "Backend"
}

function Start-Frontend {
    if (Test-Http $FrontendUrl) {
        Write-Host "Frontend already running: $FrontendUrl"
        return
    }
    Write-Host "Starting frontend..."
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
    Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c","npm run dev -- --host 127.0.0.1" `
        -WorkingDirectory (Join-Path $Root "frontend") `
        -RedirectStandardOutput $FrontendLog `
        -RedirectStandardError $FrontendErr `
        -WindowStyle Hidden
    Wait-Http $FrontendUrl "Frontend"
}

Set-Location $Root
Read-DotEnv
Ensure-MySQL

Write-Host "Seeding demo data..."
& (Join-Path $Root "venv/Scripts/python.exe") (Join-Path $Root "scripts/seed_demo.py")
if ($LASTEXITCODE -ne 0) {
    throw "Demo seed failed"
}

Start-Backend

Write-Host "Running smoke test..."
& (Join-Path $Root "venv/Scripts/python.exe") (Join-Path $Root "scripts/smoke_test.py")
if ($LASTEXITCODE -ne 0) {
    throw "Smoke test failed"
}

Start-Frontend

Write-Host ""
Write-Host "Demo is ready."
Write-Host "Frontend:  $FrontendUrl"
Write-Host "API docs:  $BackendUrl/docs"
Write-Host ""
Write-Host "Candidate: demo.candidate@example.com / DemoPass123"
Write-Host "Recruiter: demo.recruiter@example.com / DemoPass123"
Write-Host ""
Start-Process $FrontendUrl
