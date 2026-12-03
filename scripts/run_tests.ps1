# scripts/run_tests.ps1
# Runs the whole Component A verification suite against the rebuilt database and
# prints PASS/FAIL counts per file. Exit code 1 if anything failed.
#   powershell -ExecutionPolicy Bypass -File scripts\run_tests.ps1
param(
    [string]$Container = 'advdb-postgres',
    [string]$Db        = 'socialnet',
    [string]$User      = 'student',
    [switch]$SkipConcurrency
)

$project = Split-Path $PSScriptRoot -Parent

# fresh copy of the tests (cmd /c merges stderr into stdout: psql NOTICEs go to stderr)
docker exec $Container rm -rf /tmp/tests
docker cp "$project\tests" "${Container}:/tmp/tests" | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host 'Could not copy tests/ into the container' -ForegroundColor Red; exit 1 }

$suite = @(
    'step1_check.sql', 'step2_check.sql', 'step3_check.sql', 'step4_check.sql',
    'step5_check.sql', 'step6_check.sql', 'step7_check.sql', 'verify.sql'
)

$totalPass = 0
$totalFail = 0
$failLines = @()

Write-Host "`n== Test suite on database '$Db'" -ForegroundColor Cyan

foreach ($f in $suite) {
    $out  = cmd /c "docker exec $Container psql -U $User -d $Db -f /tmp/tests/$f 2>&1"
    $pass = @($out | Select-String -Pattern '\bPASS\b').Count
    $bad  = @($out | Select-String -Pattern '\bFAIL\b|ERROR:|FATAL')
    $totalPass += $pass
    $totalFail += $bad.Count
    $failLines += $bad | ForEach-Object { "$f : $($_.Line)" }
    $color = if ($bad.Count -eq 0) { 'Green' } else { 'Red' }
    Write-Host ("{0,-20} PASS {1,3}   FAIL {2,3}" -f $f, $pass, $bad.Count) -ForegroundColor $color
}

if (-not $SkipConcurrency) {
    Write-Host "`n== Two-session concurrency proof (about 15 s)" -ForegroundColor Cyan
    $out  = cmd /c "docker exec $Container bash /tmp/tests/concurrency_test.sh 2>&1"
    $out | ForEach-Object { Write-Host "   $_" }
    $pass = @($out | Select-String -Pattern '\bPASS\b').Count
    $bad  = @($out | Select-String -Pattern '\bFAIL\b|ERROR:|FATAL')
    $totalPass += $pass
    $totalFail += $bad.Count
    $failLines += $bad | ForEach-Object { "concurrency_test.sh : $($_.Line)" }
}

Write-Host "`nTOTAL  PASS $totalPass   FAIL $totalFail"
if ($totalFail -gt 0) {
    Write-Host "`nFailing lines:" -ForegroundColor Red
    $failLines | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    exit 1
}
Write-Host 'ALL TESTS PASSED' -ForegroundColor Green
exit 0
