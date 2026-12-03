# scripts/rebuild.ps1
# Clean rebuild of the Component A database in the course lab PostgreSQL container.
#   powershell -ExecutionPolicy Bypass -File scripts\rebuild.ps1
# Drops and recreates ONLY the "socialnet" database (the lab volume and the other
# chapters' databases are never touched), then runs 01..07 and the reference seed
# in order, then the test suite. Stops at the first error.
param(
    [string]$LabPath   = 'C:\Users\PC\Desktop\advdb-lab',
    [string]$Container = 'advdb-postgres',
    [string]$Db        = 'socialnet',
    [string]$User      = 'student',
    [switch]$SkipTests
)

$project = Split-Path $PSScriptRoot -Parent

function Step([string]$text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Check([string]$what) {
    if ($LASTEXITCODE -ne 0) { throw "FAILED: $what (exit code $LASTEXITCODE)" }
}

Step 'Docker engine'
$null = cmd /c "docker info >nul 2>&1"
if ($LASTEXITCODE -ne 0) { throw 'Docker engine is not running. Start Docker Desktop and retry.' }

Step 'Start lab PostgreSQL (compose profile "sql")'
Push-Location $LabPath
docker compose --profile sql up -d postgres
$rc = $LASTEXITCODE
Pop-Location
if ($rc -ne 0) { throw 'docker compose failed' }

Step 'Wait until PostgreSQL accepts connections'
$ready = $false
for ($i = 0; $i -lt 60; $i++) {
    $null = cmd /c "docker exec $Container pg_isready -U $User -d postgres >nul 2>&1"
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 2
}
if (-not $ready) { throw 'PostgreSQL did not become ready in 120 s' }

Step "Drop and recreate database $Db"
docker exec $Container psql -U $User -d postgres -v ON_ERROR_STOP=1 -q `
    -c "DROP DATABASE IF EXISTS $Db WITH (FORCE);" -c "CREATE DATABASE $Db;"
Check 'drop/create database'

Step 'Copy scripts into the container'
docker exec $Container rm -rf /tmp/postgres /tmp/tests
docker cp "$project\postgres" "${Container}:/tmp/postgres"
Check 'copy postgres/'
docker cp "$project\tests" "${Container}:/tmp/tests"
Check 'copy tests/'

Step 'Run scripts in dependency order'
$files = @(
    'postgres/01_types.sql',
    'postgres/02_schema.sql',
    'postgres/03_functions.sql',
    'postgres/04_triggers.sql',
    'postgres/05_procedures.sql',
    'postgres/06_views.sql',
    'postgres/07_security.sql',
    'postgres/seeds/01_reference_data.sql'
)
foreach ($f in $files) {
    docker exec $Container psql -U $User -d $Db -v ON_ERROR_STOP=1 -q -f "/tmp/$f"
    Check $f
    Write-Host "   [ok] $f" -ForegroundColor Green
}

if (-not $SkipTests) {
    & "$PSScriptRoot\run_tests.ps1" -Container $Container -Db $Db -User $User
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
Write-Host "`nRebuild complete: database '$Db' is ready." -ForegroundColor Green
