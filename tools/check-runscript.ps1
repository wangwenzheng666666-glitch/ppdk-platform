# Check that run-dev.ps1 parses, and that its Python search finds the interpreter
# on this machine even though "python" on PATH is the Microsoft Store stub.
$ErrorActionPreference = 'Stop'
$script = 'ppdk-platform/deploy/run-dev.ps1'

$tokens = $null
$errors = $null
[void][System.Management.Automation.Language.Parser]::ParseFile(
    (Resolve-Path $script), [ref]$tokens, [ref]$errors)
if ($errors.Count -gt 0) {
    Write-Host "parse errors: $($errors.Count)" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host "  $($_.Message)" }
} else {
    Write-Host 'parse: OK'
}

function Test-Python($exe) {
    if (-not $exe -or -not (Test-Path $exe)) { return $false }
    try {
        $v = & $exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        return ($LASTEXITCODE -eq 0 -and $v -match '^3\.(1[1-9]|[2-9][0-9])$')
    } catch { return $false }
}

# Same bounded scan the script performs.
$names = @('anaconda3', 'anaconda', 'miniconda3', 'miniconda')
$guesses = @(
    "$env:USERPROFILE\anaconda3\python.exe",
    "$env:USERPROFILE\miniconda3\python.exe",
    "$env:USERPROFILE\.conda\base\python.exe"
)
foreach ($drive in Get-PSDrive -PSProvider FileSystem -ErrorAction SilentlyContinue) {
    $rootPath = "$($drive.Root)"
    if (-not (Test-Path $rootPath)) { continue }
    foreach ($name in $names) {
        foreach ($prefix in @('', 'software\', 'Software\', 'Program Files\', 'ProgramData\', 'tools\')) {
            $guesses += (Join-Path $rootPath "$prefix$name\python.exe")
        }
    }
    foreach ($container in @('', 'software\', 'Software\', 'Program Files\', 'tools\')) {
        $dir = if ($container) { Join-Path $rootPath $container } else { $rootPath }
        if (-not (Test-Path $dir)) { continue }
        Get-ChildItem $dir -Directory -Filter 'Python3*' -ErrorAction SilentlyContinue |
            ForEach-Object { $guesses += (Join-Path $_.FullName 'python.exe') }
    }
}

$existing = $guesses | Select-Object -Unique | Where-Object { Test-Path $_ }
Write-Host ''
Write-Host "candidates examined : $($guesses.Count)"
Write-Host "existing python.exe : $($existing.Count)"
$existing | Select-Object -First 6 | ForEach-Object { Write-Host "  $_" }

$hit = $existing | Where-Object { Test-Python $_ } | Select-Object -First 1
Write-Host ''
if ($hit) {
    Write-Host "SELECTED: $hit" -ForegroundColor Green
} else {
    Write-Host 'no usable Python found' -ForegroundColor Red
    exit 1
}
