$ErrorActionPreference = "Stop"

$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$BackendUrl = "http://127.0.0.1:8000"
$FrontendUrl = "http://127.0.0.1:5173"
$BackendLog = Join-Path $Root "backend_server.out.log"
$BackendErr = Join-Path $Root "backend_server.err.log"
$FrontendLog = Join-Path $Root "frontend_vite.out.log"
$FrontendErr = Join-Path $Root "frontend_vite.err.log"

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

function Stop-Port($Port) {
    $connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    foreach ($connection in $connections) {
        Stop-Process -Id $connection.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

function Stop-Command($Pattern) {
    $processes = Get-CimInstance Win32_Process | Where-Object {
        $_.CommandLine -match $Pattern -and $_.CommandLine -notmatch "Get-CimInstance"
    }
    foreach ($process in $processes) {
        Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
    }
}

function Start-Backend {
    Stop-Command "uvicorn backend.main"
    Stop-Port 8000
    Start-Sleep -Seconds 1
    $mysql = Get-Service -Name "MYSQL80" -ErrorAction SilentlyContinue
    if ($mysql -and $mysql.Status -ne "Running") {
        Write-Host "Starting MySQL..."
        Start-Service -Name "MYSQL80"
    }
    Write-Host "Starting backend..."
    Start-Process -FilePath (Join-Path $Root "venv/Scripts/python.exe") `
        -ArgumentList "-m","uvicorn","backend.main:app","--host","127.0.0.1","--port","8000" `
        -WorkingDirectory $Root `
        -RedirectStandardOutput $BackendLog `
        -RedirectStandardError $BackendErr `
        -WindowStyle Hidden
    Wait-Http "$BackendUrl/health" "Backend"
    Wait-Http "$BackendUrl/health/db" "Database"
}

function Start-Frontend {
    Stop-Command "vite --host 127.0.0.1"
    Stop-Port 5173
    Start-Sleep -Seconds 1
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
Start-Backend
Start-Frontend

Write-Host ""
Write-Host "App is running."
Write-Host "Frontend: $FrontendUrl"
Write-Host "Backend:  $BackendUrl"
Start-Process $FrontendUrl
