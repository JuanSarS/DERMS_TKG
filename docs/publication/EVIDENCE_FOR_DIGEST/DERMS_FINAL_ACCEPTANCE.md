# Aceptación experimental DERMS–TKG — 2026-12-03

Rama codex/reliability-derms-tkg, inicio 3ba8c0bbcb224de27ddafca90e48e38edca9cd0c.
El manifiesto del paquete registra commits exactos del código de ambos repositorios;
el commit posterior solo incorpora evidencia generada. `git log -1 --format=%H`
identifica el cierre completo. No push, merge, AWS ni cambios de secretos.

| Requisito | Estado | Archivo/prueba/salida y alcance |
|---|---|---|
| Física en motor, J operativa | PASS | research_portfolio.py, reliability_objective.py, contrato research; sin SAIDI/SAIFI en objetivo |
| TKG antes de MILP | PASS | knowledge_graph/constraints_asof/downstream_resources; test_research_portfolio.py cambia plan con restricción persistida |
| MultiStorage y aislamiento | PASS | native preflight; misma energía inicial 1200/420/2400 kWh en cada candidato; potencia/SOC observados nativos |
| Candidatos distintos y rechazo | PASS | demo canónica 16 planes: B0 5 factibles+1 rechazado, B1/B2 4+1 cada uno; no óptimo global |
| Demo HTTP procesos separados | PASS | scripts/run_iasam_http_demo.py: tres procesos, 14.927 s; http_summary.json; 13x48=624 intervalos |
| Efecto del grafo real | PASS | B2 bloquea area_b 17-20 h y cambia plan/lecturas; J B0=4.847962362004849, B1=4.869600447629475, B2=4.869362926184498 |
| Mejora de confiabilidad por TKG | BLOCKED | índices base iguales en ventana; no hay calibración ni causalidad científica demostrada |
| Estados RDF/SQL persistentes | PASS | research_rag.py consulta por corrida/candidato/activo/tiempo; no fuga entre corridas; test de persistencia |
| Idempotencia/reconciliación | PASS | UUID/journal, creación incierta registrada sin retry, test_uncertain_session_creation_is_journalled_without_retry |
| UI, topología, curvas/exportaciones | PASS | study.js formulario principal sin JSON; smoke navegador preflight READY15 clientes, B0/B1/B2, tres Storage kW/kWh/% y red; CSV/JSON/PNG UI, SVG/PDF offline |
| Python | PASS | pytest tests -q -p no:faulthandler con MOTOR_REPO: 62 passed, 32 warnings, 15.12 s |
| Ruff | PASS | ruff check backend scripts tests |
| JavaScript | PASS | node --test tests/*.test.js: 2 passed |
| Biome | PASS | 26 files, sin cambios |
| Vite | PASS | 29 módulos, build 1.33 s; aviso bundle 708.85 kB >500 kB |
| Ollama mocks/seguridad | PASS | 5 pruebas: citas falsificadas, ausencia de citas, prompt injection, indisponibilidad; recuperación SQL/RDF |
| Ollama real | NOT_RUN | no instalado; docs/ollama/FINAL_SMOKE_WINDOWS.md |
| Paquete IASAM | PASS | EVIDENCE_FOR_DIGEST y ZIP; cuatro páginas PDF renderizadas/inspeccionadas, no digest ni envío |
| AWS/imagen Docker/multi-host | NOT_RUN | sin autorización de despliegue; smoke aislado loopback no demuestra tiempo real |
| Replicación del manuscrito | BLOCKED | faltan originales; PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS, no 1396 clientes |

## Código/compatibilidad

Nuevo: contracts/research.py, api/research.py, research_smoke.py,
services/research_portfolio.py y research_rag.py, frontend/pages/study.js,
scripts/run_iasam_http_demo.py y build_iasam_package.py, pruebas research.
Modificado: main API/UI, ollama_http.py, evidence_context.py, llm_service.py,
y endpoint reliability/explain. Ningún dato histórico eliminado.
Flujos legacy conservados para compatibilidad, fuera de la navegación científica
principal. LoadMult perfila demanda, no representa la batería. PV/flex NOT_ACTUATED.
Inventario exacto: `git diff --stat 3ba8c0b HEAD`.

## API aditiva

POST /api/research/v1/portfolios y GET /{run_id}: solicitud tipada y resultado
persistido. GET /cases, POST /preflight y POST /import-model: catálogo/inventario/
forward upload con límites y validación nativa. GET /portfolios/{run_id}/evidence,
POST /portfolios/{run_id}/explain: ámbito de corrida/candidato/activo/ventana.
Operaciones locales; el motor conserva autenticación/propiedad/permisos y valida DSS.
Contrato físico completo: motor/docs/research/ENGINE_RESEARCH_V1.md.

## Reproducción Windows

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:MOTOR_REPO='C:/Universidad/Monitoria/DT_OpenDSS_cloud'
.\.venv\Scripts\python.exe -m pytest tests -q -p no:faulthandler
.\.venv\Scripts\python.exe -m ruff check backend scripts tests
.\.venv\Scripts\python.exe -m scripts.run_iasam_http_demo --motor $env:MOTOR_REPO --output data/runtime/reproduction_http
Set-Location frontend
node node_modules/@biomejs/biome/bin/biome check .
node node_modules/vite/bin/vite.js build
node --test tests/*.test.js
```

Para ver la UI añadir --keep-running al smoke y abrir http://127.0.0.1:19102.
Ctrl+C termina sus tres procesos. No usar configuración del smoke en producción.
Primero ejecutar scripts.build_research_case en el motor si falta el overlay;
requiere ejemplo IEEE13 previamente provisionado. No se instalan dependencias
ni se inician servicios cloud automáticamente.

Para figuras usar Python con ReportLab (ya utilizado desde runtime de documentos):
`python scripts/build_iasam_package.py --motor RUTA_MOTOR --annual RUTA_MOTOR/data/runtime/reproduction_annual/canonical_results.json --controlled data/runtime/reproduction_http/controlled_results.json`.
ReportLab solo es dependencia de generación offline, no del backend.
El perfil/plan es determinista, sin semilla aleatoria. UUID/tiempos/memoria pueden variar.

Rollback reversible después de preservar cambios nuevos: `git log --oneline
3ba8c0b..HEAD`, `git revert --no-commit 3ba8c0b..HEAD`, revisar diff y crear
commit de reversión. No ejecutado; no reset/clean/stash. No borrar SQLite/RDF.
