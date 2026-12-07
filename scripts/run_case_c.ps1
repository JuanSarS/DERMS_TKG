param(
    [string]$PythonExe = '',
    [string]$BaseUrl = '',
    [string]$EngineRepo = 'C:\Universidad\Monitoria\DT_OpenDSS_cloud',
    [int]$Hours = 8760,
    [string]$Resume = ''
)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not $PythonExe) { $PythonExe = Join-Path (Get-Location) '.venv-case-c\Scripts\python.exe' }
if (-not (Test-Path -LiteralPath $PythonExe)) {
    throw 'Falta Python local. Ejecute scripts/setup_case_c.ps1 -PythonExe <ruta a su Python 3.11+>.'
}
& $PythonExe -X utf8 -c 'import sys; assert sys.version_info >= (3,11); assert "OpenAI.Codex" not in sys.base_prefix; import httpx,rdflib,matplotlib; print("Python local:",sys.executable,"Base:",sys.base_prefix)'
if ($LASTEXITCODE -ne 0) { throw 'Python local invalido o entorno roto. Recree .venv-case-c con setup_case_c.ps1.' }
$runArgs = @('-X','utf8','-m','scripts.case_c_remote','--engine-repo',$EngineRepo,'--hours',"$Hours")
if ($BaseUrl) { $runArgs += @('--base-url',$BaseUrl) }
if ($Resume) { $runArgs += @('--resume',$Resume) }
& $PythonExe @runArgs
if ($LASTEXITCODE -ne 0) { throw 'Caso C incompleto o fallido. Consulte el reporte de la ejecucion.' }
