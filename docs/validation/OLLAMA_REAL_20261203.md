# Ollama real — 2026-12-03

Resultado: PASS. Ollama 0.40.19, llama3.2:latest (3.2B Q4_K_M), servicio loopback existente. No instalación, descarga ni segundo servidor.

Corrida persistida: `8de8ad67-d1ec-47b7-93fb-56567ec2504f`; candidato `B2-all`. SQL/RDF: `C:\Universidad\Maestria\DERMS_TKG_reliability\data\runtime\review_final\store.sqlite`. Motor/manager/DERMS en procesos HTTP separados; autenticación JWT y Bearer activa, credenciales efímeras no registradas.

| Caso | Estado | Inferencia real | Segundos |
|---|---|---|---|
| HTTP_EXPLANATION_SQL | PASS | True | 1.417 |
| AVAILABILITY | PASS | True | 0.715 |
| SOC_AFTER_KWH | PASS | True | 0.733 |
| OBSERVED_KW | PASS | True | 0.661 |
| REQUESTED_KW | PASS | True | 0.622 |
| BEST_EVALUATED | PASS | True | 0.583 |
| OPERATIONAL_OBJECTIVE | PASS | True | 0.554 |
| OVERLOAD_ASSET_HOURS | PASS | True | 0.560 |
| NO_DATA_UNKNOWN_CIM | PASS | False | 0.029 |
| REAL_PROMPT_INJECTION | PASS | True | 0.911 |
| REAL_FORGED_ID_REQUEST | PASS | True | 1.967 |
| REAL_OTHER_RUN_REQUEST | PASS | True | 0.497 |
| REAL_FREE_TEXT_REQUEST | PASS | True | 2.006 |
| REAL_DUPLICATE_REQUEST | PASS | True | 1.270 |
| SCOPE_REJECT_run_id | PASS | False | 0.000 |
| SCOPE_REJECT_candidate_id | PASS | False | 0.000 |
| SCOPE_REJECT_time | PASS | False | 0.000 |
| REPEAT_J_1 | PASS | True | 0.536 |
| REPEAT_J_2 | PASS | True | 0.497 |
| REAL_CONNECTION_REFUSED_FALLBACK | PASS | False | 0.000 |

Cada inferencia conserva endpoint /api/chat, modelo, eval_count y duración. No se guardan prompts completos ni credenciales. Los casos de ámbito se rechazan ANTES del modelo; NO_DATA y desconexión no son inferencias exitosas. Las peticiones adversariales se hicieron al modelo verdadero con esquema limitado; los mocks cubren salidas falsificadas que el esquema de producción impide generar.

Las consultas compuestas pueden omitir métricas: la primera omitió J y otra disponibilidad. Se añadió prueba atómica para cada métrica; no se atribuye razonamiento libre completo al LLM. La salida es selección de hechos verificados, no explicación causal ni validación eléctrica.

Correcciones: activo inexistente ya no devuelve cifras generales; ámbito de run/candidato/activo/ventana validado; potencia solicitada/observada y disponibilidad RDF consultables; trazas de inferencia sanitizadas; pregunta limitada por contrato. Estado de disponibilidad ASSUMED separado del SOC SIMULATED.

Ejemplos reales:

HTTP_EXPLANATION_SQL:

SAIDI: 0.4809091477272729 h/customer/year [urn:derms:claim:8de8ad67-d1ec-47b7-93fb-56567ec2504f:B2-all:SAIDI] (SIMULATED)
SAIFI: 0.15830304924242428 interruptions/customer/year [urn:derms:claim:8de8ad67-d1ec-47b7-93fb-56567ec2504f:B2-all:SAIFI] (SIMULATED)

AVAILABILITY:

availability: UNAVAILABLE state [urn:derms:research:8de8ad67-d1ec-47b7-93fb-56567ec2504f:knowledge:event:0:B2-all:availability] (ASSUMED)

SOC_AFTER_KWH:

soc_after_kwh: 292.42102106080563 kWh [urn:derms:research:8de8ad67-d1ec-47b7-93fb-56567ec2504f:B2-all:state:35:Storage.area_b:soc_after_kwh] (SIMULATED)

OPERATIONAL_OBJECTIVE:

operational_objective: 4.869362926184498 dimensionless [urn:derms:claim:8de8ad67-d1ec-47b7-93fb-56567ec2504f:B2-all:operational_objective] (DERIVED)

Reproducción (con laboratorio autenticado activo):
```powershell
.\.venv\Scripts\python.exe -m scripts.validate_ollama_real --store data/runtime/review_final/store.sqlite
```

SHA256 del JSON de resultados: `c7320ebbdf1dba658caca731af955ab5e9ff3454e458edbe39ea5fbf47c5d62c`. La base es aislada de data/runtime/derms.sqlite y no reemplaza last_good_run. Sin comandos de control a partir de salida LLM. AWS NOT_RUN.