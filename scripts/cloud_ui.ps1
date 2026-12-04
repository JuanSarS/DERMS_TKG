param(
  [ValidateSet('Start','Stop')][string]$Action='Start',
  [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference='Stop'
if ($PSVersionTable.PSVersion.Major -lt 7) {throw 'Abra PowerShell 7 (pwsh) para cerrar arboles de procesos de forma verificada.'}
Set-Location (Split-Path -Parent $PSScriptRoot)
$pidPath=Join-Path $OutputDirectory 'ui_processes.json'
if ($Action -eq 'Stop') {
  $runningCount=& .venv/Scripts/python.exe -c "import sqlite3; c=sqlite3.connect('file:data/runtime/derms.sqlite?mode=ro',uri=True); print(c.execute('select count(*) from reliability_searches where status=?',('RUNNING',)).fetchone()[0])"
  if ($LASTEXITCODE -ne 0 -or [int]$runningCount -gt 0) {throw 'Hay carteras RUNNING o no se pudo leer su estado. Consulte IDs y exporte antes de cerrar.'}
  $owned=Get-Content -LiteralPath $pidPath -Raw | ConvertFrom-Json
  foreach ($entry in @($owned.backend,$owned.vite)) {
    $process=Get-Process -Id $entry.id -ErrorAction SilentlyContinue
    if ($process) {
      if ($process.StartTime.ToUniversalTime().Ticks -ne [long]$entry.start_ticks) {throw 'El PID fue reutilizado: no se cierra un proceso ajeno.'}
      $process.Kill($true)
      $process.WaitForExit()
    }
  }
  Write-Output 'LOCAL_UI_CLOSED; SQL/RDF conservados; AWS y Ollama no modificados'
  return
}
if ($env:DERMS_RESEARCH_REMOTE_ENABLED -ne 'true' -or -not $env:DERMS_RESEARCH_REMOTE_ALLOWED_ORIGIN) {throw 'Configure opt-in y origen exacto en esta terminal antes de iniciar.'}
if (Test-Path -LiteralPath $OutputDirectory) {throw 'Use una carpeta nueva para conservar logs/PIDs anteriores.'}
$occupied=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalPort -in @(8088,5173) })
if ($occupied.Count -gt 0) {throw '8088 o 5173 ocupado; inspeccione y cierre solo su proceso anterior.'}
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$backend=$null
try {
  $backend=Start-Process -FilePath (Resolve-Path .venv/Scripts/python.exe) -ArgumentList '-m uvicorn backend.app.main:app --host 127.0.0.1 --port 8088' -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $OutputDirectory 'backend.out.log') -RedirectStandardError (Join-Path $OutputDirectory 'backend.err.log')
  $vite=Start-Process -FilePath (Get-Command node).Source -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173' -WorkingDirectory (Join-Path (Get-Location) 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $OutputDirectory 'vite.out.log') -RedirectStandardError (Join-Path $OutputDirectory 'vite.err.log')
  @{backend=@{id=$backend.Id;start_ticks=$backend.StartTime.ToUniversalTime().Ticks};vite=@{id=$vite.Id;start_ticks=$vite.StartTime.ToUniversalTime().Ticks};public_origin=$env:DERMS_RESEARCH_REMOTE_ALLOWED_ORIGIN} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $pidPath -Encoding utf8
  $ready=$false
  for ($attempt=0;$attempt -lt 20;$attempt++) {
    try {
      $connection=Invoke-RestMethod http://127.0.0.1:8088/api/research/v1/connection
      if ($connection.mode -eq 'AWS_CLOUDFRONT') {$ready=$true;break}
    } catch {Start-Sleep -Milliseconds 500}
  }
  if (-not $ready) {throw 'Backend no confirmó AWS_CLOUDFRONT; consulte logs.'}
  Write-Output 'AWS_CLOUDFRONT UI http://127.0.0.1:5173 API http://127.0.0.1:8088; sin worker local'
  Write-Output ('PID/logs: '+$OutputDirectory)
} catch {
  foreach ($process in @($backend,$vite)) {if ($process -and -not $process.HasExited) {$process.Kill($true);$process.WaitForExit()}}
  throw
}
