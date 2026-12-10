param([string]$Python='python',[int]$Port=8000)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if (!(Test-Path (Join-Path $root 'frontend/dist/index.html'))) { throw 'Build frontend first. See README.md.' }
if (!(Test-Path (Join-Path $root '.env'))) { & (Join-Path $PSScriptRoot 'setup-env.ps1') }
foreach($line in Get-Content (Join-Path $root '.env')) {
    if($line -match '^(DEMO_(?:ADMIN|ANALYST|AUDITOR)_PASSWORD)=(.+)$') {
        [Environment]::SetEnvironmentVariable($matches[1],$matches[2],'Process')
    }
}
$env:DEMO_MODE='1'
$env:DATABASE_URL='sqlite:///sentinel.db'
Push-Location (Join-Path $root 'backend')
try {
    & $Python -m alembic upgrade head
    if($LASTEXITCODE){throw 'Migration failed'}
    & $Python -m app.seed
    if($LASTEXITCODE){throw 'Demo initialization failed'}
    & $Python -m uvicorn app.main:app --host 127.0.0.1 --port $Port
} finally {Pop-Location}

