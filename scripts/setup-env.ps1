$ErrorActionPreference = 'Stop'
$target = Join-Path $PSScriptRoot '../.env'
if (Test-Path $target) { throw 'An .env file already exists. Edit it to change settings.' }
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $lines = foreach ($key in 'POSTGRES_PASSWORD','DEMO_ADMIN_PASSWORD','DEMO_ANALYST_PASSWORD','DEMO_AUDITOR_PASSWORD') {
        $bytes = New-Object byte[] 24
        $rng.GetBytes($bytes)
        $key + '=' + ([BitConverter]::ToString($bytes) -replace '-','')
    }
    [IO.File]::WriteAllLines($target, [string[]]$lines)
} finally { $rng.Dispose() }
Write-Host 'Created .env. Use the corresponding DEMO password to sign in as admin, analyst or auditor.'

