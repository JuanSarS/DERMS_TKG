# API OpenDSS observada en el código del proyecto

- `GET /health`: HTTP 200 + `{"status":"ok"}`.
- `POST /auth/token`: formulario `username`, `password`, devuelve JWT y cookie `opendss_access_token`; se usa REST `Authorization: Bearer`.
- `GET /auth/me`, `GET /models`, `GET /simulations`, `POST /simulations` (`topology`, `load_multiplier`) y `GET /simulations/{session_id}`.
- `POST /simulations/{session_id}/solve` con `{ "simulation_type":"qsts", "qsts":{"duration_hours":24,"step_minutes":30,"profile_source":"values","load_multipliers":[48 valores >0]} }`.
- `WS /ws/simulations/{id}` token en subprotocolos `opendss.jwt` y `<token>`; snapshot inmediato; mensajes `qsts_progress`, `result`, `completed`, `error`. El WS no acepta controles. Suscribirse **ANTES** de `/solve`.
- `GET /simulations/{id}/results`: `steps[]` con `converged`, `total_kw`, `min_voltage_pu`, etc. Este GET es la autoridad del cierre válido.
- La subida `POST /models/upload` requiere admin y modelos personalizados, pero no se usa para presentar BESS como verificada sin prueba explícita.
- La URL más reciente suministrada por el usuario: `https://d2u0styn2zl3g5.cloudfront.net`. **La conectividad real debe comprobarse desde su entorno; la presencia del código no prueba despliegue.**


## Estudios multirrecurso research/v1

API aditiva y límites documentados en [FINAL_ACCEPTANCE](release/FINAL_ACCEPTANCE.md).
POST portfolios consume estado y física del motor, persiste resultados RDF/SQL;
los índices de confiabilidad son posteriores. Modelo y upload conservan validación
y autorización nativa, sin DSS arbitrario.


## Explicaciones verificadas con Ollama real — revisión 2026-12-03

`POST /api/research/v1/portfolios/{run_id}/candidates/{candidate_id}/explain`
acepta query `question` (máximo 500 caracteres), `asset`, `valid_from` y `valid_to`.
Los hechos proceden del resultado SQL y los estados RDF persistidos del ámbito solicitado.
Un activo sin hechos devuelve NO_DATA; no se completan valores ausentes con métricas generales.
Una evidencia de otra corrida/candidato/activo/ventana se rechaza antes de invocar el modelo.
CITED_CLAIMS_ONLY contiene `generation` con endpoint/modelo/contadores de inferencia real,
claim_ids permitidos y evidencia recuperada. Las cifras visibles se formatean desde los hechos
verificados; el modelo selecciona citas y no ejecuta consignas. Un fallo de servicio conserva
fallback con estado UNAVAILABLE, que no acredita inferencia real.
Prueba real: docs/validation/OLLAMA_REAL_20261203.md. El laboratorio de revisión usa
`--authenticated`, JWT del manager y Bearer del worker, con credenciales locales efímeras
ignoradas por Git. DERMS_REVIEW_STORE/DERMS_REVIEW_ACCESS_FILE permiten conectar el backend
habitual a la misma evidencia aislada sin editar secretos ni el histórico predeterminado.


## Cierre cloud 2026-12-04

La investigación remota requiere opt-in y origen HTTPS exacto en backend. La misma política cubre cartera, preflight e importación. Valores, errores, trazabilidad y comandos en docs/cloud/.
Rutas aditivas: GET /api/research/v1/connection; POST /api/research/v1/portfolio-jobs (202, registro SQL previo); GET /api/research/v1/portfolio-jobs/{run_id}; GET /api/research/v1/portfolios/{run_id}/export?format=json|csv; GET /api/research/v1/native-jobs/{session_id}/{job_id} (dos UUID, solo lectura).
Se mantienen POST /portfolios y GET/evidence/explain anteriores. GET transitorio usa reintentos acotados y Retry-After; POST incierto nunca se reenvía. No hay promesa de reanudación nativa ni de cola durable tras reiniciar el backend. Ver 04_DIAGNOSTICO_Y_RECUPERACION.md.
