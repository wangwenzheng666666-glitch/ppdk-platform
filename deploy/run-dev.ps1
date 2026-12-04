<#
    Start the PPDK prototype for development or a demonstration.

    Usage:
        .\deploy\run-dev.ps1

    It starts the FastAPI backend on :8000 and the Vite frontend on :5173,
    waits for both to answer, then prints the URLs and keeps running.

    Python selection, in order:
      1. .venv\Scripts\python.exe, if a virtual environment exists
      2. python / py on PATH, if it is 3.11 or newer
      3. a Python given in the PPDK_PYTHON environment variable

    Why the order matters: on Windows the name "python" often resolves to the
    Microsoft Store placeholder, which prints nothing and exits, and a shared
    interpreter can lose transitive packages. The virtual environment is the
    reproducible choice.
#>

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host '=== PPDK prototype ===' -ForegroundColor Cyan

function Test-Python($exe) {
    try {
        $v = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        return ($LASTEXITCODE -eq 0 -and $v)
    } catch { return $false }
}

# ---------- locate a working Python ----------
$python = $null

$venv = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path $venv) {
    if (Test-Python $venv) {
        $python = $venv
        Write-Host 'python : .venv (project virtual environment)'
    }
}

if (-not $python) {
    foreach ($candidate in @('python', 'py')) {
        if (-not (Get-Command $candidate -ErrorAction SilentlyContinue)) { continue }
        $v = & $candidate -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9]|[2-9][0-9])$') {
            $python = $candidate
            Write-Host "python : $candidate ($v)"
            break
        }
    }
}

if (-not $python -and $env:PPDK_PYTHON -and (Test-Python $env:PPDK_PYTHON)) {
    $python = $env:PPDK_PYTHON
    Write-Host "python : $python (from PPDK_PYTHON)"
}

if (-not $python) {
    Write-Host 'No usable Python 3.11+ found.' -ForegroundColor Red
    Write-Host 'Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH",'
    Write-Host 'or create the project environment once:'
    Write-Host '    python -m venv .venv'
    Write-Host '    .venv\Scripts\python -m pip install -r requirements.txt'
    Write-Host 'Note: the Microsoft Store placeholder named "python" prints nothing and is not usable.'
    exit 1
}

# ---------- backend dependencies ----------
& $python -c "import fastapi, uvicorn, pydantic" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'installing backend dependencies from requirements.txt ...'
    & $python -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'dependency install failed; see the messages above.' -ForegroundColor Red
        exit 1
    }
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
    -ArgumentList '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000' `
    -PassThru -WindowStyle Minimized

Write-Host 'starting frontend on http://127.0.0.1:5173 ...'
$frontend = Start-Process -FilePath 'npm' -ArgumentList 'run', 'dev' `
    -WorkingDirectory (Join-Path $root 'frontend') -PassThru -WindowStyle Minimized

Start-Sleep -Seconds 6

$ok = $false
$health = $null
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
    Write-Host ''
    Write-Host 'Demo accounts'
    Write-Host '  children : Adi, Mei Ling, Farah, Daniel, Kavitha, Zhi Hao (tap a photograph)'
    Write-Host '  teacher  : admin / admin123   (padlock button, top-left corner)'
    Write-Host ''
    Write-Host 'Press Ctrl+C in this window to stop both processes.'
} else {
    Write-Host 'Services did not come up. Check the backend and frontend windows.' -ForegroundColor Red
}

try {
    Wait-Process -Id $backend.Id
} finally {
    if ($frontend -and -not $frontend.HasExited) { Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue }
}
