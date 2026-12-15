[CmdletBinding()]
param(
    [ValidateSet('gemini_api', 'local_adk', 'agent_engine', 'offline')]
    [string]$Mode = 'gemini_api',
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root '.venv\Scripts\python.exe'
$Npm = (Get-Command npm -ErrorAction Stop).Source

if (-not (Test-Path $Python)) {
    throw "Python virtual environment not found at $Python. See docs/LOCAL_SETUP.md."
}
if (-not (Test-Path (Join-Path $Root 'frontend\node_modules'))) {
    if ($SkipInstall) { throw 'frontend/node_modules missing; remove -SkipInstall to install packages.' }
    Push-Location (Join-Path $Root 'frontend')
    try { & $Npm install; if ($LASTEXITCODE -ne 0) { throw 'npm install failed' } }
    finally { Pop-Location }
}

$env:PAINT_APP_MODE = $Mode
if ($Mode -eq 'gemini_api' -and -not $env:GOOGLE_API_KEY -and -not (Test-Path (Join-Path $Root '.env'))) {
    Write-Warning 'GOOGLE_API_KEY is not set and .env was not found. Structured catalog/planning tools will run, but chat will return 503 until GOOGLE_API_KEY is configured.'
}

$Backend = Start-Process -FilePath $Python -ArgumentList @('-m','uvicorn','backend.main:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $Root -PassThru
$Frontend = $null
try {
    Push-Location (Join-Path $Root 'frontend')
    $Frontend = Start-Process -FilePath $Npm -ArgumentList @('run','dev') -WorkingDirectory (Join-Path $Root 'frontend') -PassThru -NoNewWindow
    Write-Host "Mode: $Mode"
    Write-Host "Backend PID $($Backend.Id) at http://127.0.0.1:8000"
    Write-Host "Frontend PID $($Frontend.Id) at http://127.0.0.1:5173"
    Write-Host 'Press Ctrl+C to stop this launcher; child processes may need to be closed from Task Manager.'
    Wait-Process -Id $Frontend.Id
}
finally {
    Pop-Location
    if ($Backend -and -not $Backend.HasExited) { Stop-Process -Id $Backend.Id -Force }
    if ($Frontend -and -not $Frontend.HasExited) { Stop-Process -Id $Frontend.Id -Force }
}
