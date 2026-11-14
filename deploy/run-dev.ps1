<#
    Start the PPDK prototype for development or a demonstration.

    Usage:
        .\deploy\run-dev.ps1

    It starts the FastAPI backend on :8000 and the Vite frontend on :5173,
    waits for both to answer, then prints the URLs and keeps running.
#>

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host '=== PPDK prototype ===' -ForegroundColor Cyan

# ---------- locate a working Python ----------
$python = $null
foreach ($candidate in @('python', 'py')) {
    try {
        $version = & $candidate -c "import sys; print(sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $version -match '\(3, 1[1-9]\)') { $python = $candidate; break }
    } catch { }
}
if (-not $python) {
    Write-Host 'No usable Python 3.11+ found on PATH.' -ForegroundColor Red
    Write-Host 'Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".'
    Write-Host 'Note: the Microsoft Store placeholder named "python" does not work.'
    exit 1
}
Write-Host "python : $python"

# ---------- backend dependencies ----------
& $python -c "import fastapi, uvicorn" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'installing backend dependencies...'
    & $python -m pip install --quiet --disable-pip-version-check fastapi uvicorn pytest httpx
}

# ---------- frontend dependencies ----------
if (-not (Test-Path 'frontend/node_modules')) {
    Write-Host 'installing frontend dependencies (first run only)...'
    Push-Location frontend
    npm install --no-audit --no-fund
    Pop-Location
}

# ---------- start ----------
Write-Host 'starting backend on http://127.0.0.1:8000 ...'
$backend = Start-Process -FilePath $python `
    -ArgumentList '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000', '--reload' `
    -PassThru -WindowStyle Minimized

Write-Host 'starting frontend on http://127.0.0.1:5173 ...'
$frontend = Start-Process -FilePath 'npm' -ArgumentList 'run', 'dev' `
    -WorkingDirectory (Join-Path $root 'frontend') -PassThru -WindowStyle Minimized

Start-Sleep -Seconds 6

$ok = $false
for ($i = 0; $i -lt 20; $i++) {
    try {
        $health = Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2
        $page = Invoke-WebRequest 'http://127.0.0.1:5173/' -UseBasicParsing -TimeoutSec 2
        if ($health.status -eq 'ok' -and $page.StatusCode -eq 200) { $ok = $true; break }
    } catch { Start-Sleep -Milliseconds 700 }
}

if ($ok) {
    Write-Host ''
    Write-Host '  App      http://127.0.0.1:5173' -ForegroundColor Green
    Write-Host '  API      http://127.0.0.1:8000/api/health' -ForegroundColor Green
    Write-Host '  API docs http://127.0.0.1:8000/docs' -ForegroundColor Green
    Write-Host ''
    Write-Host "lessons loaded: $($health.lessons)   max retries: $($health.max_retries)"
    Write-Host 'Press Ctrl+C in this window to stop both processes.'
    Write-Host ''
    Write-Host 'Demo accounts: Aiman (child), Mei Ling (child), Cikgu Nurul (teacher)'
} else {
    Write-Host 'Services did not come up. Check the backend and frontend windows.' -ForegroundColor Red
}

try {
    Wait-Process -Id $backend.Id
} finally {
    if ($frontend -and -not $frontend.HasExited) { Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue }
}
