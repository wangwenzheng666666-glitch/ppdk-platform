<#
    Start the PPDK prototype for development or a demonstration.

    Usage:
        .\deploy\run-dev.ps1

    It starts the FastAPI backend on :8000 and the Vite frontend on :5173,
    waits for both to answer, then prints the URLs and keeps running.

    Python selection, in order:
      1. .venv\Scripts\python.exe, if a virtual environment exists
      2. a Python given in the PPDK_PYTHON environment variable
      3. python / py on PATH, if it is 3.11 or newer
      4. a known installation location (Anaconda, Miniconda, python.org)

    Why the order matters: on Windows the name "python" often resolves to the
    Microsoft Store placeholder, which prints nothing and exits, and a shared
    interpreter can lose transitive packages. The virtual environment is the
    reproducible choice; step 4 exists because a machine can have a perfectly
    good Python that simply is not on PATH.
#>

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host '=== PPDK prototype ===' -ForegroundColor Cyan

function Test-Python($exe) {
    if (-not $exe -or -not (Test-Path $exe)) { return $false }
    try {
        $v = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        return ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9]|[2-9][0-9])$')
    } catch { return $false }
}

# Places a real Python hides when it never made it onto PATH.
# A bounded scan: a handful of directories per fixed drive, no recursion.
function Find-InstalledPython {
    $names = @('anaconda3', 'anaconda', 'miniconda3', 'miniconda')
    $guesses = @(
        "$env:USERPROFILE\anaconda3\python.exe",
        "$env:USERPROFILE\miniconda3\python.exe",
        "$env:USERPROFILE\.conda\base\python.exe",
        "$env:USERPROFILE\AppData\Local\anaconda3\python.exe",
        "$env:USERPROFILE\AppData\Local\miniconda3\python.exe"
    )

    # Local fixed drives only. Get-PSDrive also lists mapped and cloud drives,
    # and Test-Path against an unreachable one blocks for a long time - which
    # looked exactly like "the script hangs".
    $drives = @()
    try {
        $drives = Get-CimInstance Win32_LogicalDisk -Filter 'DriveType=3' -ErrorAction Stop |
            Select-Object -ExpandProperty DeviceID
    } catch {
        $drives = @('C:')
    }

    foreach ($driveLetter in $drives) {
        $rootPath = "$driveLetter\"
        if (-not (Test-Path $rootPath)) { continue }
        foreach ($name in $names) {
            foreach ($prefix in @('', 'software\', 'Software\', 'Program Files\', 'ProgramData\', 'tools\')) {
                $guesses += (Join-Path $rootPath "$prefix$name\python.exe")
            }
        }
        # python.org installs land in a versioned folder
        foreach ($container in @('', 'software\', 'Software\', 'Program Files\', 'tools\')) {
            $dir = if ($container) { Join-Path $rootPath $container } else { $rootPath }
            if (-not (Test-Path $dir)) { continue }
            Get-ChildItem $dir -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue |
                ForEach-Object { $guesses += (Join-Path $_.FullName 'python.exe') }
        }
    }

    # the base environment of whatever conda is on PATH
    $conda = Get-Command conda -ErrorAction SilentlyContinue
    if ($conda) {
        $base = Split-Path -Parent (Split-Path -Parent $conda.Source)
        $guesses += (Join-Path $base 'python.exe')
    }

    return $guesses | Where-Object { Test-Python $_ } | Select-Object -First 1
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

if (-not $python -and $env:PPDK_PYTHON -and (Test-Python $env:PPDK_PYTHON)) {
    $python = $env:PPDK_PYTHON
    Write-Host "python : $python (from PPDK_PYTHON)"
}

if (-not $python) {
    foreach ($candidate in @('python', 'py')) {
        if (-not (Get-Command $candidate -ErrorAction SilentlyContinue)) { continue }
        $v = & $candidate -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9]|[2-9][0-9])$') {
            $python = $candidate
            Write-Host "python : $candidate ($v, from PATH)"
            break
        }
    }
}

if (-not $python) {
    $found = Find-InstalledPython
    if ($found) {
        $python = $found
        Write-Host "python : $found (found on this machine, not on PATH)"
    }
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

# ---------- project virtual environment ----------
# The interpreter is used to *create* an environment, not to serve the app.
# Running against a machine-wide Python looked fine until a request arrived and
# a half-installed package elsewhere on the machine broke the import. An
# environment of our own is the only deterministic option for a handed-over copy.
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $venvPython)) {
    Write-Host 'creating the project virtual environment (.venv) ...'
    & $python -m venv (Join-Path $root '.venv')
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPython)) {
        Write-Host 'could not create .venv. Install Python 3.11+ and try again.' -ForegroundColor Red
        exit 1
    }
    Write-Host 'installing backend dependencies ...'
    & $venvPython -m pip install --quiet --disable-pip-version-check --upgrade pip
    & $venvPython -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'dependency install failed; see the messages above.' -ForegroundColor Red
        exit 1
    }
}
$python = $venvPython
Write-Host 'python : .venv\Scripts\python.exe'

& $python -c "import fastapi, uvicorn, pydantic" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'installing backend dependencies from requirements.txt ...'
    & $python -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'dependency install failed; see the messages above.' -ForegroundColor Red
        exit 1
    }
}

# ---------- frontend tooling ----------
# "npm" can resolve to npm.ps1, and Start-Process against that shim hangs
# instead of running. Prefer the .cmd, which Start-Process handles.
$npmExe = $null
foreach ($candidate in @('npm.cmd', 'npm.bat')) {
    $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
    if ($cmd) { $npmExe = $cmd.Source; break }
}
if (-not $npmExe) {
    $cmd = Get-Command 'npm' -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -match '\.(cmd|bat|exe)$') { $npmExe = $cmd.Source }
}
if (-not $npmExe) {
    Write-Host 'Node.js / npm not found. Install it from https://nodejs.org/ and reopen the terminal.' -ForegroundColor Red
    exit 1
}
Write-Host "npm    : $npmExe"

# ---------- frontend dependencies ----------
if (-not (Test-Path 'frontend/node_modules')) {
    Write-Host 'installing frontend dependencies (first run only)...'
    Push-Location frontend
    & $npmExe install --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {
        Pop-Location
        Write-Host 'frontend dependency install failed; see the messages above.' -ForegroundColor Red
        exit 1
    }
    Pop-Location
}

# ---------- start ----------
Write-Host 'starting backend on http://127.0.0.1:8000 ...'
$backend = Start-Process -FilePath $python `
    -ArgumentList '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000' `
    -PassThru -WindowStyle Minimized

Write-Host 'starting frontend on http://127.0.0.1:5173 ...'
$frontend = Start-Process -FilePath $npmExe -ArgumentList 'run', 'dev' `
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
