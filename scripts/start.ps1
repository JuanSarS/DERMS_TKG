$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path .venv\Scripts\python.exe)) { throw "Ejecute primero scripts/setup.ps1" }
$backend = Start-Process -FilePath (Resolve-Path .venv\Scripts\python.exe) `
   -ArgumentList "-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8088" -WindowStyle Hidden -PassThru
try {
  Set-Location frontend
  Write-Host "Frontend http://127.0.0.1:5173 (cerrar con Ctrl+C)" -ForegroundColor Green
  if (Test-Path node_modules/vite/bin/vite.js) {
    node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173
  } else { throw "Falta Vite local. Ejecute la preparación de dependencias antes de iniciar." }
} finally {
  if (-not $backend.HasExited) {
    # Windows venv launchers can create a child Python process.
    $backend.Kill($true)
    $backend.WaitForExit()
  }
}
