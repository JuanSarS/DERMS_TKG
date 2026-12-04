# Guía de pruebas y operación en Windows

Para revisar personalmente el prototipo, sin AWS. Corte 3 diciembre 2026. Requisitos existentes: PowerShell, Python del entorno de cada repo, Node y node_modules ya provisionados, IEEE13 local y Ollama instalado. No requiere activar venv: invocamos su ejecutable exacto. No hay comandos que envíen documentos ni operen equipos de campo.

La fuente editable es este Markdown. Copia comandos desde aquí; en el PDF una línea larga puede verse partida. Un paso PROBADO se ejecutó en esta máquina o como la misma invocación registrada por el script de comprobación. NO_EJECUTADO distingue instalaciones, nube y nueva ejecución anual innecesaria. Checklist/comandos/JSON están en EVIDENCIAS_MANUALES y en data/runtime/review_checked/manual_checks. Los UUID cambian: siempre se descubren desde respuesta/archivo, no se copian ejemplos antiguos.

## A. Ruta rápida: 18 pasos completos

### 1. Terminal 1: ubicar proyectos y comprobar herramientas — PROBADO

Prerrequisito: abrir PowerShell. Ejecutar:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:MOTOR_REPO='C:/Universidad/Monitoria/DT_OpenDSS_cloud'
$reviewLab='data/runtime/user_review_01'
Test-Path .venv/Scripts/python.exe
Test-Path "$env:MOTOR_REPO/.venv/Scripts/python.exe"
.venv/Scripts/python.exe --version
node --version
$PSVersionTable.PSVersion
```

Esperado: dos True y versiones instaladas. Esta revisión usó Python 3.12.16. No hace falta ejecutar Activate.ps1 ni cambiar política global. Si falta un entorno o node_modules, la preparación de dependencias queda NO_EJECUTADA: no ejecutar instalación sobre un entorno ajeno sin revisar pyproject/package-lock. La guía actual parte del entorno existente, no afirma haber probado instalación desde un Windows vacío.

### 2. Comprobar Git sin cambiar historia — PROBADO

```powershell
git status --short --branch
git branch --show-current
git log -1 --format='%H %cI %s'
git -C $env:MOTOR_REPO status --short --branch
git -C $env:MOTOR_REPO log -1 --format='%H %cI %s'
```

Deben ser ramas codex/reliability-derms-tkg y codex/motor-opendss-confiabilidad. Si hay cambios propios, consérvalos; no ejecutar reset, clean o stash automático. El registro de cierre especifica commits de esta entrega. Una rama limpia no prueba validez científica, solo ausencia de cambios no confirmados.

### 3. Comprobar Ollama existente — PROBADO

```powershell
$ollamaExe=Join-Path $env:LOCALAPPDATA 'Programs/Ollama/ollama.exe'
& $ollamaExe --version
& $ollamaExe list
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Esperado en esta máquina: 0.40.19 y llama3.2:latest. La ruta completa resuelve PATH antiguo. No abrir otra terminal con ollama serve si ya responde. Si MODEL_MISSING, elija un modelo realmente instalado en la configuración local; no descargue otro automáticamente. No copie secretos al informe. Aquí no se reinstaló Ollama ni se descargaron modelos.

### 4. Revisar puertos y modelo — PROBADO

```powershell
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object LocalPort -in 19100,19101,19102,11434,8088,5173 |
  Select-Object LocalAddress,LocalPort,OwningProcess
Test-Path "$env:MOTOR_REPO/data/research/ieee13/Master.dss"
Test-Path "$env:MOTOR_REPO/data/networks/ieee13/IEEE13Nodeckt.dss"
```

Esperado antes de iniciar: 11434 ocupado por Ollama; 19100/19101/19102 libres. Si hay un laboratorio propio anterior, cerrarlo con su Ctrl+C o señal de cierre; no matar todos los Python ni un proceso ajeno. El launcher comprueba puertos y falla de forma explícita. Si no existe el ejemplo IEEE13, no se sustituye por un circuito inventado.

### 5. Iniciar los tres procesos — PROBADO

```powershell
.venv/Scripts/python.exe -m scripts.run_iasam_http_demo `
  --motor $env:MOTOR_REPO --output $reviewLab `
  --authenticated --keep-running --shutdown-file "$reviewLab/stop.signal"
```

Este comando mantiene Terminal 1 ocupada. Crea worker 19100, API Manager 19101 y DERMS/UI 19102; ejecuta 24 h/30 min B0/B1/B2 y después deja la UI disponible. Espere el resumen y «Local study UI available». Se verificaron 16 candidatos, 13 factibles y tres rechazados. No inicie de nuevo ante silencio de unos segundos.

Se conserva JWT/Bearer y rate limiting nativos. Se generan credenciales efímeras para este laboratorio, guardadas únicamente en review_access.local.json dentro de su carpeta ignorada; no deben compartirse. El modo histórico sin --authenticated es una prueba aislada antigua y NO es la recomendación de esta guía. No usar fixtures ni auth deshabilitada en producción.

Use una carpeta nueva en cada arranque, por ejemplo user_review_02 al repetir. Si una carpeta ya tiene stop.signal, el servidor se cerraría tras la demostración; no borre historia para reutilizarla.

### 6. Terminal 2: verificar salud e identificar la corrida — PROBADO

Abra otra PowerShell y defina las variables de nuevo:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$reviewLab='data/runtime/user_review_01'
$derms='http://127.0.0.1:19102'
Invoke-RestMethod "$derms/health"
Invoke-RestMethod "$derms/api/llm/status"
$report=Get-Content "$reviewLab/controlled_results.json" -Raw | ConvertFrom-Json
$runId=$report.request_id
$runId
$report.controls
```

Esperado: health ok, Ollama READY, UUID real y B0/B1/B2 BEST_EVALUATED_NOT_GLOBAL. READY solo confirma disponibilidad/modelo, no una explicación. Si el archivo no aparece, Terminal 1 sigue ejecutando o falló: mirar su salida y logs, sin reenviar la mutación.

### 7. Abrir interfaz — PROBADO

Abra en navegador `http://127.0.0.1:19102`. Vista principal: Estudio DERMS. No confundirla con 5173/8088, que pertenecen a la ruta normal posterior. Se comprobó también esa ruta con la misma física. Si faltan assets, compilar Vite según sección B; no abrir index.html como archivo local.

### 8. Validar e inventariar — PROBADO

Seleccione IEEE13 research y pulse Validar e inventariar. Esperado: READY, 15 clientes/cargas, tres Storage, protección Fuse.research_head y zona research. Inspeccione fingerprint, ratings y missing. Un preflight no calibra esos supuestos; solo comprueba presencia/coherencia requeridas. Si elige IEEE13 original pueden faltar datos de confiabilidad: no es un fallo del solver.

### 9. Ejecutar un estudio nuevo desde el formulario — PROBADO

Inicio 2025-01-01T00:00:00-05:00; horizonte 24 h, resolución 30 min, demanda 0.6, límite superior 1.06 pu, crítico Transformer.xfm1, indisponible Storage.area_b 17–20. Pulse Ejecutar B0 / B1 / B2 una vez. Conserve el ID que muestra la UI. La demostración previa ya existe en SQL; este botón crea otra corrida. Si pierde comunicación, consulte ese ID antes de repetir.

Esperado: comparación terminada, candidatos FEASIBLE_OBSERVED y overrated REJECTED. En la revisión normal se obtuvo run 106d9358-ce70-494e-ac7b-4dbe419eccf7, pero su nuevo ID será diferente. El criterio diario acepta 0.95–1.06 pu explícitos; no es cumplimiento normativo universal.

### 10. Comprobar batería — PROBADO

Desplácese a curvas del mejor candidato: Storage.area_a/area_b/central kWh, SOC % y kW observado. Las etiquetas muestran fechas ISO y zona; los pasos duran 30 min. kWh y porcentaje deben coincidir con capacidad; un 60% representa 1200/420/2400 kWh iniciales según equipo. Reposo puede mostrar potencia negativa pequeña y SOC constante; no corregirlo restando energía otra vez fuera del motor.

### 11. Comprobar línea/transformador — PROBADO por API y cálculo

Observe utilización pu, corriente A, potencia kW y horas acumuladas del activo crítico. Seleccione un activo y ejecute una nueva corrida si quiere cambiar el criterio; el resultado guardado siempre conserva el crítico original. U>1 es sobrecarga; overload_hours suma duración, no número de filas. La sección C muestra el cálculo manual con una línea y ambos devanados del transformador.

### 12. Consultar índices y candidatos — PROBADO

```powershell
$saved=Invoke-RestMethod "$derms/api/research/v1/portfolios/$runId"
$saved.result.controls
$saved.result.candidates | ForEach-Object {
  [pscustomobject]@{Candidato=$_.candidate_id;Estado=$_.assessment.status;J=$_.assessment.objective}
}
```

Inspeccione native.reliability.zone del candidato. En el caso de referencia: SAIDI 0.4809091477272729 h/cliente/año, SAIFI 0.15830304924242428 interrupciones/cliente/año, zona research. Son índices anuales de tasas base, no cortes medidos durante 24 h. En rechazo native puede ser nulo; no representarlo como cero.

### 13. Consultar TKG y estado por ventana — PROBADO

```powershell
$query='candidate_id=B2-all&asset_id=Storage.area_b&start=2025-01-01T22:30:00Z&end=2025-01-01T23:00:00Z'
$evidence=Invoke-RestMethod "$derms/api/research/v1/portfolios/$runId/evidence?$query"
$evidence.claims | Select-Object name,value,unit,time,source_kind,id
```

22:30Z=17:30 UTC-05. Esperado: SOC y potencia SIMULATED, disponibilidad UNAVAILABLE ASSUMED con URI del evento. El rango es [inicio,fin), usa tiempo final de los estados; no confundirlo con inicio de intervalo físico. El botón Consultar TKG usa recurso/ventana del formulario; la API permite una ventana estrecha para comprobar un paso.

### 14. Preguntar a Ollama real — PROBADO

En UI elija candidato y pulse Explicar evidencia con Ollama. Para API:

```powershell
$question=[uri]::EscapeDataString('Cita SAIDI y SAIFI con unidades y horizonte anual.')
$answer=Invoke-RestMethod -Method Post "$derms/api/research/v1/portfolios/$runId/explain?candidate_id=B2-all&question=$question"
$answer.explanation
```

Esperado CITED_CLAIMS_ONLY, generation REAL_MODEL_RESPONSE, inference.endpoint /api/chat y eval_count positivo; citas existentes del mismo run/candidato. En la UI se observó inferencia real de 1.170 s. Si la pregunta compuesta omite J, consulte solo J: las citas limitan falsificación, no garantizan cobertura de toda pregunta.

### 15. Repetir las pruebas reales y adversariales — PROBADO

```powershell
.venv/Scripts/python.exe -m scripts.validate_ollama_real `
  --store "$reviewLab/store.sqlite" --run-id $runId `
  --output "$reviewLab/ollama_validation"
```

Esperado casos PASS. La entrega registra 20 casos, 15 inferencias reales. Los rechazos de ámbito se producen antes del modelo y NO_DATA no es inferencia exitosa. La desconexión usa puerto 19999 sin servicio, no mata Ollama. El comando lee SQL/RDF del laboratorio correcto; usar otra base o un UUID de otra carpeta produce «Stored result unavailable».

### 16. Ejecutar la comprobación práctica completa — PROBADO

```powershell
.venv/Scripts/python.exe -m scripts.manual_review_checks --lab $reviewLab
```

Crea sesiones nuevas, ejecuta dos pasos +10/−10 kW, comprueba misma condición inicial, conflicto 409, faltantes de modelo, caso sin candidato factible, cambio de ventana, RDF as-of, Ollama y aritmética. Esperado PASS 17 comprobaciones y carpeta manual_checks. No modifica last_good_run. Los estudios nativos temporales de esta prueba se cierran al terminar; no reutilice sus session_id para consultas posteriores.

### 17. Guardar evidencia — PROBADO por archivo/API

```powershell
$saved | ConvertTo-Json -Depth 100 | Set-Content "$reviewLab/my_saved_result.json" -Encoding utf8
$saved.result.candidates | ForEach-Object {
  [pscustomobject]@{candidate=$_.candidate_id;status=$_.assessment.status;J=$_.assessment.objective}
} | Export-Csv "$reviewLab/my_candidates.csv" -NoTypeInformation
Get-FileHash "$reviewLab/my_saved_result.json" -Algorithm SHA256
```

Los botones UI CSV/JSON/PNG están disponibles. La prueba automática de descarga CSV quedó NOT_CONFIRMED por fallo del evento de descarga del navegador; no se cuenta como PASS. Las salidas por archivo/API se verifican con existencia/hash. Para SVG/PDF/PNG de datos canónicos, sección B. El JSON conserva unidades/tiempos que una tabla resumida omite.

### 18. Cerrar sin perder datos — PROBADO mediante señal

```powershell
Set-Content "$reviewLab/stop.signal" -Value stop
```

El launcher termina sus tres procesos. Ctrl+C en Terminal 1 es alternativa interactiva; durante la revisión se usó señal, no se afirma haber probado físicamente esa tecla. Los archivos SQL/JSON permanecen. No detener Ollama ni procesos ajenos. Para repetir, usar carpeta nueva y redescubrir UUID. Si cerró el worker, el job en memoria no se reanuda por tener un JSON guardado.

## B. Ruta exhaustiva: motor, backend habitual y frontend

Mantenga activo el laboratorio autenticado del paso 5 mientras use API Manager 19101. Los siguientes comandos no configuran AWS. Las carpetas de ejemplo siguen siendo user_review_01; sustituya por la elegida y defina variables en cada terminal nueva.

### 19. Verificar/generar el overlay — PROBADO, sin descarga

Terminal de comprobaciones, sin cerrar Terminal 1:

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
.venv/Scripts/python.exe -m scripts.build_research_case
Get-FileHash data/research/ieee13/Master.dss -Algorithm SHA256
Get-FileHash data/research/ieee13/annual_profile.csv -Algorithm SHA256
```

Esperado 8760 intervalos y PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS. El generador escribe solo su overlay de investigación; no editarlo manualmente y esperar que regenere cambios propios. Antes de regenerar una versión personalizada, copie su trabajo a otro caso. El ejemplo original debe existir. El manifiesto permite comparar hashes antes/después; no se certifica todo el feeder por comprobar dos archivos.

### 20. Crear una sesión nativa propia — PROBADO por API y CLI

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$reviewLab='data/runtime/user_review_01'
'{"topology":"research_ieee13"}' | Set-Content "$reviewLab/create_session.json" -Encoding utf8
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab `
  --path /simulations --method POST --body "$reviewLab/create_session.json" `
  --save "$reviewLab/my_session.json"
$sid=(Get-Content "$reviewLab/my_session.json" -Raw | ConvertFrom-Json).session_id
$nativeBase="/simulations/$sid/research/v1"
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab --path "$nativeBase/model/preflight"
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab --path "$nativeBase/storage/state"
```

El helper autentica con credenciales efímeras locales sin imprimir token. Solo permite rutas tipadas de modelos/simulaciones, no comandos DSS ni auth/internal. Esperado sesión creada, READY y tres estados iniciales. Si el laboratorio fue reiniciado, redescubra sid; no use un ID copiado del informe. El 401/403 no se resuelve desactivando autenticación.

### 21. Lanzar un job y leer progreso/series — PROBADO

Prerrequisito: haber ejecutado manual_review_checks, que produce un ejemplo válido de StudySpec; la sesión del paso 20 debe seguir viva.

```powershell
$spec=Get-Content "$reviewLab/manual_checks/native_study_request.json" -Raw | ConvertFrom-Json
$spec.command_id=[guid]::NewGuid().ToString()
$spec | ConvertTo-Json -Depth 50 | Set-Content "$reviewLab/my_study.json" -Encoding utf8
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab `
  --path "$nativeBase/reliability/scenarios" --method POST `
  --body "$reviewLab/my_study.json" --save "$reviewLab/my_job.json"
$jobId=(Get-Content "$reviewLab/my_job.json" -Raw | ConvertFrom-Json).job_id
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab --path "$nativeBase/scenario-status/$jobId"
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab `
  --path "$nativeBase/asset-series/$($jobId)?after_step=0&limit=96" `
  --save "$reviewLab/my_native_series.json"
```

Esperado 202, job_id y estado COMPLETED tras dos intervalos. Repita GET estado mientras esté RUNNING; no repita POST con otro UUID para «preguntar». El ejemplo avanza una hora en dos pasos, descarga/carga area_b a 10 kW y no altera SOC del contexto base de sesión. after_step pagina pasos estrictamente posteriores; use next_after_step para continuar. Un estado COMPLETED aún requiere revisar converged y límites.

Para probar idempotencia, repetir exactamente el POST con el mismo archivo devuelve mismo job_id. Cambiar contenido manteniendo UUID recibe 409 y no es pérdida del worker. Esa prueba negativa está automatizada en manual_review_checks. Un 503 significa otra situación: reconciliar contexto y no reenviar a ciegas.

### 22. Iniciar el backend habitual en Terminal 2 — PROBADO

El laboratorio en 19100/19101 debe seguir activo. En otra PowerShell:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$reviewLab='data/runtime/user_review_01'
$env:DERMS_REVIEW_ACCESS_FILE=(Resolve-Path "$reviewLab/review_access.local.json").Path
$env:DERMS_REVIEW_STORE=Join-Path (Get-Location).Path "$reviewLab/store.sqlite"
.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8088
```

Se ejecutó esa invocación del backend en un proceso independiente oculto con las mismas variables. Esperado «Application startup complete». El archivo de acceso es privado del laboratorio; no se imprime ni se copia al navegador. No se cambió secrets/opendss.local.json ni la base histórica. Para comprobaciones, otra terminal: `Invoke-RestMethod http://127.0.0.1:8088/api/status` y `/api/llm/status`. No hay que inventar un /health del backend habitual: el laboratorio sí lo tiene, la app normal usa su contrato /api/status.

### 23. Iniciar Vite en Terminal 3 — PROBADO

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability/frontend
node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173
```

Abra `http://127.0.0.1:5173`. /api se dirige al backend 8088. Se verificaron preflight, ejecución B0/B1/B2 y botón de explicación real. Esta invocación evita depender de npm en PATH; npm faltaba en la terminal de la revisión y Node/binarios locales sí funcionaron. scripts/start.ps1 fue adaptado a ese comportamiento, pero su ejecución completa interactiva no se cuenta como prueba separada de estas invocaciones.

Terminal 4 no necesita Ollama si 11434 ya responde. Arrancar ollama serve sería NO_EJECUTADO porque ya existía servicio y no se inicia un segundo servidor.

### 24. Comparación controlada y cambios de condiciones — PROBADO

B0/B1/B2 usan la misma red, perfil, fecha y SOC inicial, pero restricciones distintas. Para comprobarlo:

```powershell
$report=Get-Content "$reviewLab/controlled_results.json" -Raw | ConvertFrom-Json
$report.candidates | Where-Object {$_.native} | ForEach-Object {
  $_.candidate_id
  $_.native.initial_storage | Select-Object element,soc_kwh
}
```

Esperado siempre 1200/420/2400 kWh. Compare B0-all y B2-all durante 17–20: area_b descarga frente a Idling. No usar el estado final de B0 para iniciar B2. Los planes duplicados se eliminan dentro de cada control: la ausencia de un nombre individual repetido no implica pérdida de recurso.

Para una condición nueva por API, use UUID nuevo:

```powershell
$newRequest=$report.request
$newRequest.request_id=[guid]::NewGuid().ToString()
$newRequest.controls=@('B2')
$newRequest.events=@()
$changed=Invoke-RestMethod -Method Post "$derms/api/research/v1/portfolios" `
  -ContentType 'application/json' -Body ($newRequest | ConvertTo-Json -Depth 50)
$changed.controls
```

Quitar el evento se ejecutó y cambió planes/lecturas; su prueba se guarda en manual_checks/window_changed.json. Para explorar críticidad use otro UUID y criticality=30; cambiar ese peso no cambia física de un plan idéntico, pero cambia J/selección posible. La variante concreta criticality=30 se registra como exploración NO_EJECUTADA si no aparece en el log final; no se garantiza que el ganador cambie. En UI puede modificar demanda/ventana/límite y usar Configuración JSON avanzada para pesos, sin editar archivos históricos.

### 25. Errores intencionales seguros — PROBADO

manual_review_checks ya ejercita: IEEE13 original sin parámetros suficientes devuelve preflight MISSING_MODEL_DATA; demanda 1.2 devuelve NO_FEASIBLE_CANDIDATE; activo inexistente devuelve NO_DATA; mismo UUID/contenido distinto devuelve 409. No borrar parámetros del modelo guardado para provocar errores. Los JSON de fallos están junto al log.

MISSING_MODEL_DATA identifica elemento, campo, unidad y motivo. source_file puede ser nulo porque la introspección compilada no identifica la línea de cada Redirect: no inventar procedencia. NO_FEASIBLE no autoriza a relajar silenciosamente límites. Un modelo con fallo no debe sustituir last_good_run ni resultados confirmados.

### 26. Año completo y sensibilidad — canónico verificado, año NO_REEJECUTADO

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
.venv/Scripts/python.exe -m scripts.run_research_evidence --hours 8760 `
  --output data/runtime/user_review_annual_01
.venv/Scripts/python.exe -m scripts.replay_stress_sensitivity `
  data/runtime/user_review_annual_01 --output data/runtime/user_review_annual_01/sensitivity.json
```

El primer comando es reproducible y fue usado para los canónicos históricos, pero NO se repitió durante esta revisión; se comprobaron identidad, calendario y resultados equivalentes. No se afirma ejecución anual nueva. La sensibilidad sí se reejecutó sobre data/runtime/iasam_study_rating450 y produjo nueve evaluaciones nativas sin repetir flujos. Elija nueva carpeta al correr otro año. Perfil completo 8760/8784 según calendario; no extrapolar dos pasos a un año. Los checkpoints son evidencia, no resume del motor.

### 27. Exportación científica fuera del navegador — PROBADO

Con Python que tenga ReportLab (la revisión usó el runtime incluido de documentos):

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$reviewLab='data/runtime/user_review_01'
$docPython='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1201-1055-0_26.1201.1055.0_x64__3k8sg7r9htsxt/dependencies/python/python.exe'
& $docPython scripts/build_iasam_package.py `
  --motor C:/Universidad/Monitoria/DT_OpenDSS_cloud `
  --annual C:/Universidad/Monitoria/DT_OpenDSS_cloud/data/runtime/iasam_study_rating450/canonical_results.json `
  --controlled "$reviewLab/controlled_results.json" --output "$reviewLab/export"
pdftoppm -f 3 -l 3 -png "$reviewLab/export/evidence_figures.pdf" "$reviewLab/observed_soc"
```

Produce CSV/JSON/SVG/PDF y PNG de datos nativos, en carpeta nueva del laboratorio; no usar salida predeterminada para sobreescribir evidencia histórica. Verifique ruta del runtime si la app se actualiza. Instalar ReportLab en otro entorno sería NO_EJECUTADO, no parte de la validación actual. El PDF de figuras no es la guía y los datos anuales permanecen separados de 24 h.

### 28. Regresión e integridad — PROBADO

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
.venv/Scripts/python.exe -m pytest tests -q -p no:faulthandler
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:MOTOR_REPO='C:/Universidad/Monitoria/DT_OpenDSS_cloud'
.venv/Scripts/python.exe -m pytest tests -q -p no:faulthandler
.venv/Scripts/python.exe -m ruff check backend scripts tests
Set-Location frontend
node --test tests/*.test.js
node node_modules/@biomejs/biome/bin/biome check .
node node_modules/vite/bin/vite.js build
```

Totales actuales, advertencias y JUnit en REGRESION_FINAL.json y EVIDENCIAS_MANUALES. No equiparar Ruff del código nuevo con Ruff global del motor: la deuda histórica se informa separadamente. Vite avisa bundle >500 kB aunque construya. El código histórico cloud no se ejecuta para limpiar un indicador de lint.

### 29. Cierre y conservación — PROBADO con PIDs propios/señal

Primero cierre Vite y backend normal (Ctrl+C en sus terminales). Luego elimine la sesión propia del paso 20 mediante helper DELETE y señale al launcher:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
.venv/Scripts/python.exe -m scripts.review_motor --lab $reviewLab `
  --path "/simulations/$sid" --method DELETE
Set-Content "$reviewLab/stop.signal" -Value stop
```

Durante la automatización se usaron PIDs propios y señal, sin detener procesos ajenos ni Ollama. Nunca borrar data/runtime, volúmenes o RDF para «limpiar». Tras cierre, sesiones/jobrecords en memoria no son reutilizables, pero SQL/RDF/resultados exportados permanecen para consulta. Use nuevo arranque/carpeta.

### 30. Rollback de código — NO_EJECUTADO

Inspeccionar git status/log/diff y conservar cambios nuevos. Un rollback revisado puede usar git revert --no-commit RANGO y luego un commit de reversión. No se ejecutó porque desharía el prototipo que se entrega. No usar reset/clean, no borrar modelos/SQLite ni reescribir D1/D2/D3. Los hashes identifican la evidencia original aunque el código se revierta.

## C. Pruebas manuales para comprender los resultados

### C1. Independencia y control B0/B1/B2 — PROBADO

Mismos initial_storage para todos los candidatos: 1200,420,2400 kWh, misma red/fingerprint y demanda. B1 excluye central; B2 además area_b 17–20. Abra plans por elemento y compare con steps[].storage, no solo con SOC planificado. B0 puede tener menor J por disponer de más recursos; no atribuya a TKG una mejora causal por comparar problemas distintos. window_changed.json conserva una comparación con el evento retirado y lectura física diferente.

### C2. Una línea, un transformador, SOC y J — PROBADO

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$reviewLab='data/runtime/user_review_01'
$m=Get-Content "$reviewLab/manual_checks/manual_electrical.json" -Raw | ConvertFrom-Json
$uLine=($m.line.currents_a | Measure-Object -Maximum).Maximum/$m.line.rating_a
$uTransformer=($m.transformer.windings | ForEach-Object {$_.observed_kva/$_.rating_kva} | Measure-Object -Maximum).Maximum
$s=$m.storage
$eAfter=$s.soc_before_kwh-$s.duration_hours*($s.observed_kw+$s.rated_kw*$s.idle_losses_percent/100)/($s.discharge_efficiency_percent/100)
$uLine
$uTransformer
$eAfter
[math]::Abs($eAfter-$s.soc_after_kwh) -lt 0.00001
```

Esperado B0-all paso 36: U_line=269.7239367/450=0.5993865261; U_transformer=max(268.1953608/500,265.2530948/500)=0.5363907216. Energía después=377.6842093862 kWh y comprobación True. Esta expresión energética corresponde al estado Discharging de este ensayo; no usarla para Idling. Para B2 area_b Idling, E permanece 292.4210210608 aunque el terminal absorba 0.5 kW desde la red.

J se comprueba con valores/referencias/pesos de assessment: 115.8368470048207/24 + 0.01·1276.144619759691/1000 + 0.01·866.5623939723432/1000 = 4.847962362004849. No hay SAIDI/SAIFI en esa suma. No use P/Q agregados para reconstruir suma de magnitudes de fases en un transformador desequilibrado.

Horas de sobrecarga anuales: 2347−2293=54 h y 2347−2285=62 h; porcentajes 54/2347·100=2.300809544% y 62/2347·100=2.641670217%. Cada hora sobrecargada se cuenta con su Delta_t; los 48 pasos diarios no son 48 horas. La mitigación anual aún conserva violaciones.

### C3. Integridad y procedencia — PROBADO

```powershell
$motor='C:/Universidad/Monitoria/DT_OpenDSS_cloud'
$manifest=Get-Content "$motor/data/research/ieee13/manifest.json" -Raw | ConvertFrom-Json
$masterHash=(Get-FileHash "$motor/data/research/ieee13/Master.dss" -Algorithm SHA256).Hash
$masterHash -eq $manifest.files.'Master.dss'
git status --short --branch
git -C $motor status --short --branch
```

Esperado True y estado Git explicado por sus cambios propios. Contrastar también annual_profile.csv. Un hash distinto exige revisar la fuente/versionado; no editar el manifiesto para ocultarlo. Mantenga las salidas anteriores separadas. Después de un reinicio las credenciales efímeras previas ya no autentican; usar las del laboratorio recién creado.

### C4. Ollama real y trazabilidad — PROBADO

READY es diagnóstico, CITED_CLAIMS_ONLY con REAL_MODEL_RESPONSE y eval_count es inferencia real. Compruebe que cada cita está en evidence.claims y pertenece al run/candidato/activo/ventana solicitados. Compare valor/unidad/fuente, no solo ID. NO_DATA es correcto para ausencia; UNAVAILABLE/DISABLED/MODEL_MISSING no son PASS de explicación real. Un texto no citado no valida física ni manda equipos.

## D. Diagnóstico por síntoma

| Síntoma | Interpretación y solución |
|---|---|
| ollama no reconocido | Usar ruta LOCALAPPDATA/Programs/Ollama/ollama.exe; no asumir desinstalación |
| UNAVAILABLE | Revisar 11434 y api/tags; no iniciar segundo servidor ni publicar el puerto |
| MODEL_MISSING | ollama list y modelo configurado; solicitar decisión antes de descarga grande |
| Puerto ocupado | Revisar PID de su laboratorio; cerrar solo sus procesos, no todos los Python |
| Sesión/job inexistente | ID antiguo o worker cerrado; SQL conserva resultados pero no contexto vivo |
| 401/token expirado | Volver a autenticar usando helper/arranque actual; no imprimir ni desactivar tokens |
| 403 | Membresía/rol/origen; viewer no puede operar; no forzar permisos |
| Stored result unavailable | SQLite o run_id incorrectos; consultar archivo/control del mismo laboratorio |
| MISSING_MODEL_DATA | Leer elemento/campo/unidad; no aceptar defaults de FaultRate, Repair, NumCust o NormAmps |
| Rating heredado no verificado | Aportar rating/fuente en modelo; no inventar denominador para dibujar U |
| 409 | UUID o estado incompatible; GET y reconciliar, no tratar como worker perdido |
| 503 | Contexto no confirmado; no reenviar mutación a otro worker a ciegas |
| QSTS no converge | Inspeccionar punto/controles/modelo; terminar ejecución no la vuelve factible |
| NO_FEASIBLE_CANDIDATE | Todas las alternativas fallan límites; conservar violaciones/rechazos sin rebautizar ganador |
| J distinto | Revisar pesos, referencias, crítico, demanda, evento, SOC y candidato; no retocar cifra |
| SOC atascado | Puede estar en reserva, saturación o Idling; revisar estado, consigna y potencia observada |
| Demanda cambió pero SAIDI igual | Tasas base iguales; índices son anuales, no resultado instantáneo de potencia |
| Falta IEEE13 | Provisionar ejemplo autorizado; no presentar circuito sustituto como original |
| Memoria/tiempo anual | Revisar progreso/RSS, exportar; checkpoints no equivalen a snapshot restaurable |
| Vite/npm no encontrado | Usar Node y binario local desde frontend; node_modules debe existir |
| Biome configuración anidada | Ejecutar desde frontend; no migrar configuraciones para ocultar un error de cwd |
| Descarga del navegador no aparece | Revisar descargas propias; automatización NOT_CONFIRMED, usar exportación por archivo/API |
| Last good sigue vacío | Carteras research no sustituyen puntero de corridas históricas; usar run_id research |

## E. Checklist imprimible de revisión personal

Para cada fila marque observado/no observado y complete evidencia y comentario. No marque solo porque existe una captura o un PASS anterior.

| Comprobación | Observé | No observé | Evidencia/archivo | Comentarios |
|---|---|---|---|---|
| Ramas/versiones y cambios preservados | [ ] | [ ] | | |
| Ollama versión/modelo real y api/tags | [ ] | [ ] | | |
| Servicios solo loopback, motor autenticado | [ ] | [ ] | | |
| Preflight con clientes/protección/zona | [ ] | [ ] | | |
| Mismos SOC iniciales entre candidatos | [ ] | [ ] | | |
| B0/B1/B2 planes realmente distintos | [ ] | [ ] | | |
| Estado físico distinto de PLANNED | [ ] | [ ] | | |
| Reserva/capacidad/eficiencia/reposo | [ ] | [ ] | | |
| Línea A/rating y transformador kVA/devanado | [ ] | [ ] | | |
| Fechas/horas/zona/resolución en gráficos | [ ] | [ ] | | |
| Rechazo overrated y NO_FEASIBLE | [ ] | [ ] | | |
| MISSING_MODEL_DATA preciso | [ ] | [ ] | | |
| Evento RDF as-of y evidencia usada | [ ] | [ ] | | |
| J recomputado sin SAIDI/SAIFI | [ ] | [ ] | | |
| Índices nativos con unidad y horizonte anual | [ ] | [ ] | | |
| Explicación real y citas de su propia corrida | [ ] | [ ] | | |
| Ausencia/inyección/citas falsas/fallback | [ ] | [ ] | | |
| Exportaciones y hashes comprobados | [ ] | [ ] | | |
| Cierre sin borrar SQL/RDF/historia | [ ] | [ ] | | |
| Limitaciones científicas aceptadas/revisadas | [ ] | [ ] | | |

AWS, instalación desde cero, descarga de otro modelo, Ctrl+C físico, rollback y nueva ejecución de tres años completos: NO_EJECUTADOS en esta revisión. WSS manual nuevo y failover estatal no se afirmaron probados. Las suites existentes verifican contratos dentro de su alcance, no esos escenarios externos.
