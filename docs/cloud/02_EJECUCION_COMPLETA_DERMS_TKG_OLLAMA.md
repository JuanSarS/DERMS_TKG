# 02. Ejecutar, observar, consultar Ollama y exportar

Prerrequisitos: completar 01, flag/origen en esta PowerShell, cuenta privada válida, preflight remoto READY. No iniciar el launcher local run_iasam_http_demo: crearía otro motor local y no es el recorrido cloud. Los archivos de evidencia llevan el prefijo data/runtime/cloud_validation; elegir nombres nuevos al repetir.

## 1. B0 primero y luego comparación completa

Terminal DERMS, carpeta C:/Universidad/Maestria/DERMS_TKG_reliability:

```powershell
.venv/Scripts/python.exe -m scripts.smoke_derms_aws --phase B0 --native-evidence data/runtime/cloud_validation/user_native_01 --output data/runtime/cloud_validation/user_b0_01
Get-Content data/runtime/cloud_validation/user_b0_01/summary.json
```

EJECUTADO_AWS equivalente en b0_20261204_01: 26.539 s; 6 candidatos,5 factibles,1 rechazado,240 pasos nativos. El script descubre nombres desde el preflight previamente guardado y vuelve a verificar preflight fresco dentro de la cartera. Cada candidato usa contexto nativo independiente. Continúe solo si B0 tiene BEST_EVALUATED_NOT_GLOBAL, fingerprint esperado y lecturas válidas.

```powershell
.venv/Scripts/python.exe -m scripts.smoke_derms_aws --phase all --native-evidence data/runtime/cloud_validation/user_native_01 --output data/runtime/cloud_validation/user_all_01
$summary=Get-Content data/runtime/cloud_validation/user_all_01/summary.json -Raw | ConvertFrom-Json
$runId=$summary.request_id
$summary.controls
$summary.model_fingerprint
```

EJECUTADO_AWS en all_20261204_01: run27458866-681b-49d6-a5d6-84f9cef0840f,70.420s,16 candidatos/13 factibles/3 rechazados/624 intervalos. Datos en la base habitual data/runtime/derms.sqlite, no una SQLite efímera. Los contextos iniciales equivalen a 1200/420/2400kWh; no heredan el estado final de otro candidato. B1 bloquea central; B2 añade area_b no disponible entre17–20 UTC-05. Las fuentes son ASSUMED para las restricciones, SIMULATED para física y DERIVED para J.

Un run_id identifica la cartera SQL/RDF; session_id, el contexto base nativo; job_id, cada escenario. No intercambiarlos. Las sesiones propias se cierran al terminar de recuperar resultados; la consulta histórica posterior se hace a DERMS/SQL, no a una sesión cloud ya eliminada.

## 2. Iniciar la interfaz habitual

Ollama ya estaba iniciado en11434; no ejecutar otro ollama serve. Esta revisión no reinstaló ni descargó modelos.

```powershell
Invoke-RestMethod http://127.0.0.1:11434/api/tags
./scripts/cloud_ui.ps1 -Action Start -OutputDirectory data/runtime/cloud_validation/user_ui_01
Invoke-RestMethod http://127.0.0.1:8088/api/research/v1/connection
Invoke-RestMethod http://127.0.0.1:8088/api/llm/status
Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
  Where-Object { $_.LocalPort -in @(5173,8088,11434,19100,19101,19102) } |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

EJECUTADO_LOCAL con AWS real, usando ui_windows_final. El script abre backend8088 y Vite5173 ocultos, registra PIDs y hora de inicio en ui_processes.json y deja la terminal disponible. No inicia workers locales. Esperado AWS_CLOUDFRONT, origen público exacto, LLM READY y ningún listener19100/19101/19102 de esta prueba. Si hay puertos ocupados, se detiene sin matar procesos ajenos. Revise logs backend.err.log/vite.err.log en la carpeta elegida. CONFIGURED verifica permiso del destino; READY del LLM solo disponibilidad, todavía no inferencia.

Abra http://127.0.0.1:5173. En Estudio DERMS:

1. Confirme AWS_CLOUDFRONT, dominio y evidencia ECS/ECR.
2. Elija IEEE13 research y pulse Validar e inventariar. Esperado READY,15 clientes/3Storage,Fuse.research_head y zona research. MISSING_MODEL_DATA detiene la ejecución.
3. Mantenga inicio2025-01-01T00:00:00-05:00,horizonte24h,resolución30min,demanda0.6,límite superior1.06pu. Son elecciones experimentales, no mediciones actuales.
4. Seleccione B0 primero o B0/B1/B2 en Comparacion y Ejecutar seleccion. El navegador recibe202 y conserva el request_id; se consulta progreso de forma separada. No espere que un único POST largo transporte toda la campaña.
5. Observe COMMAND_PENDING/CONFIRMED,JOB_PROGRESS,completed_steps y CANDIDATE_EVALUATED. Los candidatos son secuenciales; la API local admite una cartera activa y el worker nativo mantiene su límite propio de dos estudios.
6. Termine con candidatos FEASIBLE_OBSERVED/REJECTED y J. B0 puede tener J menor que B2. No declare óptimo global.
7. Para un ID conocido, use Consultar estudio guardado. Se comprobó la recuperación después de una recarga: el estado persistido no depende del formulario.

EJECUTADO_AWS/manualUI: B0 run457b755f-ecca-411b-812f-3e3bd2cf5b96,36.262s. La ejecución completa B0/B1/B2 se hizo por CLI y se consultó en esta misma interfaz. El driver final con registro persistido antes de202 se comprobó adicionalmente con una cartera B0 de1h: run03224b2c-3e1f-47f5-b5cb-2f8800d9ad86. No se presenta esa prueba corta como otro día completo.

## 3. Interpretar y modificar condiciones

Los gráficos usan interval_end_utc ISO, no índices de paso. Al seleccionar configuración, mantenga explícita la zona: 17:30 local equivale22:30Z. kW es potencia; integrar kW·h produce kWh. %SOC=100·kWh/kWhRated. Reserva20% no es20% de energía inicial. Potencia positiva nativa descarga; DERMS battery_kw usa carga positiva. requested/applied/observed son magnitudes distintas; Idling puede consumir potencia de red sin reducir SOC.

Utilización de línea compara máximo de corrientes del terminal de referencia contra NormAmps. Transformador usa kVA por devanado y el máximo relativo; no sustituir por P agregado. U>1 identifica exceso; horas de sobrecarga suman duración, no número de puntos. Pérdidas se leen del motor. SAIDI[h/cliente/año] y SAIFI[interrupciones/cliente/año] proceden de EnergyMeter.DoReliabilityCalc con FaultRate,Repair,pctPerm y zona. No son tasas instantáneas del gráfico de24h.

Puede modificar demanda, límite de tensión, ventana o peso de criticidad y lanzar un UUID nuevo. El TKG consulta disponibilidad/límites por fecha antes de generar planes; no resuelve flujo eléctrico. La función MILP es energética con binarias y restricciones previstas; J de selección utiliza sobrecarga/utilización/tensión/throughput/pérdidas/costo normalizados sobre lecturas nativas. SAIDI/SAIFI no pertenecen a esa suma. El motor decide factibilidad final.

En esta revisión se verificó que B0 descarga area_b a40kW a17:30 y B2 mantiene requested0/Idling por el evento. No se ejecutó una campaña cloud adicional con demanda1.2 ni un año completo. La meta terminal70% inicial solo está en el plan MILP; no es un chequeo nativo adicional. PV se observa, pero el optimizador principal no lo actúa ni actúa cargas flexibles.

## 4. TKG y Ollama real sobre el run persistido

Si cerró/reabrió PowerShell, redefina $runId desde summary.json. Esta es una lectura de esa misma corrida, no una nueva simulación:

```powershell
$backend='http://127.0.0.1:8088'
Invoke-RestMethod "$backend/api/research/v1/portfolios/$runId/evidence?candidate_id=B2-all&asset_id=Storage.area_b&start=2025-01-01T22:30:00Z&end=2025-01-01T23:00:00Z"
Invoke-RestMethod -Method Post "$backend/api/research/v1/portfolios/$runId/explain?candidate_id=B2-all&question=SAIDI"
.venv/Scripts/python.exe -m scripts.validate_ollama_real --url $backend --store data/runtime/derms.sqlite --run-id $runId --output data/runtime/cloud_validation/user_ollama_01
```

EJECUTADO_AWS_EVIDENCE + OLLAMA_REAL_LOCAL:20 casos,15 inferencias reales en ollama_20261204_01. Esperado CITED_CLAIMS_ONLY/REAL_MODEL_RESPONSE,endpoint/api/chat,eval_count y citas del mismo run/candidato/activo/ventana. Una pregunta compuesta puede omitir métricas: pregunte J, disponibilidad,SOC,SAIDI ySAIFI por separado para comprobar cobertura. No se inventan valores ausentes. NO_DATA es correcto ante un activo inexistente; no equivale a inferencia exitosa. La salida nunca controla el motor.

En UI, seleccione candidato, escriba una pregunta atómica y pulse Explicar evidencia con Ollama. Se verificó SAIDI sobre el B0 lanzado desde el formulario: cita propia,42 tokens evaluados,1.037s. La versión instalada reporta0.40.19; llama3.2 y llama3.2:latest resuelven al mismo modelo disponible.

## 5. Exportar y cerrar sin perder datos

```powershell
.venv/Scripts/python.exe -m scripts.export_cloud_run --run-id $runId --output data/runtime/cloud_validation/user_export_01
Get-Content data/runtime/cloud_validation/user_export_01/manifest.json
Get-FileHash data/runtime/cloud_validation/user_export_01/portfolio.json -Algorithm SHA256
./scripts/cloud_ui.ps1 -Action Stop -OutputDirectory data/runtime/cloud_validation/user_ui_01
```

EJECUTADO_LOCAL con resultados AWS: JSON/CSV se descargan del resultado persistido y RDF se exporta solo para ese run. La carga posterior del NQ se verificó; el manifiesto registra quads/grafos/hashes. No publicar SQL/RDF completo ni archivos privados sin revisión. La descarga de botones del navegador no se automatizó en este cierre: la ruta de exportación por API/archivo sí se ejecutó.

Stop comprueba que no haya carteras SQL RUNNING y que cada PID conserve la hora de creación registrada; cierra únicamente sus árboles backend/Vite. Conserva SQLite/RDF/JSON, no detiene Ollama ni toca AWS. Si aparece RUNNING/RECONCILIATION_REQUIRED, consulte el run_id y, en el apartado de consulta nativa, los session_id/job_id guardados; no reenvíe POST ni cree otro worker. Después de reinicio del backend, la evidencia persiste pero el driver de tareas no se reanuda automáticamente.
