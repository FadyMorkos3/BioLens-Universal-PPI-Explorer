$ErrorActionPreference = 'Stop'
$root = (Resolve-Path $PSScriptRoot).Path
$runtime = Join-Path $root '.runtime'
New-Item -ItemType Directory -Force -Path $runtime | Out-Null
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Project Python environment is missing. Install requirements.txt first.' }
$node = (Get-Command node -ErrorAction Stop).Source
$vite = Join-Path $root 'frontend\node_modules\vite\bin\vite.js'
if (-not (Test-Path $vite)) { throw 'Frontend packages are missing. Install frontend package.json dependencies first.' }
$rollupPrep = Join-Path $root 'frontend\prepare-rollup.cjs'
$null = & $node $rollupPrep
if ($LASTEXITCODE -ne 0) { throw 'Could not prepare the frontend bundler.' }
$apiOut = Join-Path $runtime 'api.stdout.log'
$apiErr = Join-Path $runtime 'api.stderr.log'
$webOut = Join-Path $runtime 'web.stdout.log'
$webErr = Join-Path $runtime 'web.stderr.log'
$api = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if (-not $api) {
    Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $root -WindowStyle Hidden -RedirectStandardOutput $apiOut -RedirectStandardError $apiErr | Out-Null
}
$web = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if (-not $web) {
    Start-Process -FilePath $node -ArgumentList @($vite,'--config',(Join-Path $root 'frontend\vite.config.ts'),'--host','127.0.0.1') -WorkingDirectory (Join-Path $root 'frontend') -WindowStyle Hidden -RedirectStandardOutput $webOut -RedirectStandardError $webErr | Out-Null
}
Write-Output 'Universal PPI Explorer is starting at http://127.0.0.1:5173'
