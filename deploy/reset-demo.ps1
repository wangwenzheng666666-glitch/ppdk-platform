<#
    Put the prototype back to a clean state before a demonstration.

    Usage:
        .\deploy\reset-demo.ps1            # clear answers, points, tests
        .\deploy\reset-demo.ps1 -Hard      # delete the database entirely

    The default path uses the same endpoint the teacher dashboard uses, so the
    backend keeps running and the accounts survive - only what the children did
    is removed. -Hard deletes the file, which needs the backend restarted before
    the schema and demo users come back.
#>

param(
    [switch]$Hard
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$db = Join-Path $root 'backend/data/ppdk.db'

if ($Hard) {
    if (Test-Path $db) {
        Remove-Item $db -Force
        Write-Host "removed $db"
    } else {
        Write-Host 'database already absent'
    }
    Write-Host 'Restart the backend (uvicorn) so the schema and demo users are recreated.' -ForegroundColor Yellow
    exit 0
}

$base = 'http://127.0.0.1:8000'

try {
    $health = Invoke-RestMethod "$base/api/health" -TimeoutSec 3
} catch {
    Write-Host "The backend is not answering on $base. Start it with .\deploy\run-dev.ps1 first." -ForegroundColor Red
    exit 1
}

$login = Invoke-RestMethod "$base/api/login/teacher" -Method Post -TimeoutSec 5 `
    -ContentType 'application/json' `
    -Body (@{ username = 'admin'; password = 'admin123' } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($login.token)" }

$result = Invoke-RestMethod "$base/api/dashboard/reset" -Method Post -TimeoutSec 10 `
    -Headers $headers -ContentType 'application/json' `
    -Body (@{ child_id = $null; confirm = $true } | ConvertTo-Json)

Write-Host ''
Write-Host 'cleared:' -ForegroundColor Cyan
Write-Host "  answers        $($result.answers_deleted)"
Write-Host "  point totals   $($result.rewards_deleted)"
Write-Host "  reward records $($result.reward_events_deleted)"
Write-Host "  tests          $($result.tests_deleted)"

$report = Invoke-RestMethod "$base/api/dashboard/reports" -TimeoutSec 10 -Headers $headers
Write-Host ''
Write-Host "children $($report.totals.children)   tests $($report.totals.tests)   points $($report.totals.points_awarded)"
foreach ($row in $report.children) {
    Write-Host ("  {0,-9} {1,3} pts  {2}/{3}" -f $row.name, $row.points, $row.solved_items, $row.total_items)
}
Write-Host ''
Write-Host 'The app is at zero. Sign in as a child to begin the demonstration.' -ForegroundColor Green
