param([string]$Python='python',[string]$Chrome,[string]$Screenshots)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$tmp=Join-Path ([IO.Path]::GetTempPath()) ('sentinel-'+[Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $tmp | Out-Null
$env:DATABASE_URL='sqlite:///'+(Join-Path $tmp 'test.db').Replace('\','/')
$env:DEMO_MODE='1'
$env:DEMO_ADMIN_PASSWORD=[Guid]::NewGuid().ToString('N')
$env:DEMO_ANALYST_PASSWORD=[Guid]::NewGuid().ToString('N')
$env:DEMO_AUDITOR_PASSWORD=[Guid]::NewGuid().ToString('N')
if ($Chrome) { $env:CHROME_PATH=$Chrome }
if ($Screenshots) { $env:SCREENSHOT_DIR=$Screenshots }
$port=18347
$env:BASE_URL="http://127.0.0.1:$port"
Push-Location (Join-Path $root 'backend')
try {
    & $Python -m alembic upgrade head
    if ($LASTEXITCODE) { throw 'Migration failed' }
    & $Python -m app.seed
    if ($LASTEXITCODE) { throw 'Synthetic initialization failed' }
    $server=Start-Process -FilePath $Python -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port',$port -RedirectStandardError (Join-Path $tmp 'server.log') -RedirectStandardOutput (Join-Path $tmp 'requests.log') -WindowStyle Hidden -PassThru
    for ($attempt=0;$attempt -lt 40;$attempt++) {
        if ($server.HasExited) { throw (Get-Content (Join-Path $tmp 'server.log') -Raw) }
        try { Invoke-RestMethod "$env:BASE_URL/openapi.json" | Out-Null; break } catch { Start-Sleep -Milliseconds 500 }
    }
    node (Join-Path $root 'frontend/tests/journey.mjs')
    if ($LASTEXITCODE) { throw 'Browser journey failed' }
} finally {
    if ($server -and !$server.HasExited) { Stop-Process -Id $server.Id }
    Pop-Location
}

