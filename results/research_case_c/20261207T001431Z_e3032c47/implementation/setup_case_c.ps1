param([string]$PythonExe = '')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not $PythonExe) {
    $localPython = Join-Path $env:LOCALAPPDATA 'Microsoft\WindowsApps\python3.13.exe'
    if (Test-Path $localPython) { $PythonExe = $localPython }
    else { throw 'Indique -PythonExe con un Python 3.11+ instalado en su PC.' }
}
& $PythonExe -X utf8 -c 'import sys; assert sys.version_info >= (3,11); assert "OpenAI.Codex" not in sys.base_prefix; print(sys.executable)'
if ($LASTEXITCODE -ne 0) { throw 'No se admite el runtime de Codex ni un Python roto.' }
if (Test-Path .venv-case-c) { throw 'El entorno ya existe. No se reemplaza automaticamente.' }
& $PythonExe -m venv .venv-case-c
if ($LASTEXITCODE -ne 0) { throw 'No fue posible crear el entorno.' }
& .\.venv-case-c\Scripts\python.exe -m pip install -r requirements-case-c.lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Fallo la instalacion de dependencias locales.' }
Write-Host 'Listo. Ejecute .\scripts\run_case_c.ps1'
