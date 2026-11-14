<#
    Reset the demo database so a demonstration always starts from a clean state.

    Why this exists: the progress rule is "one attempt plus one retry", so after
    a demo the first question is already solved.  Running this before recording
    makes every run identical.
#>

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$db = Join-Path $root 'backend/data/ppdk.db'

if (Test-Path $db) {
    Remove-Item $db -Force
    Write-Host "removed $db"
} else {
    Write-Host 'database already clean'
}

Write-Host 'Restart the backend (uvicorn) so the schema and demo users are recreated.'
