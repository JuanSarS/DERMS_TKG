# Arquitectura experimental

`POST /api/reliability-runs` usa la sesión local indicada, ejecuta QSTS de referencia con perfil explícito, evalúa tasas base y ajustadas, consulta el grafo operativo antes del MILP energético, reinicia y aplica Storage por intervalo. Finalmente solicita estrés y confiabilidad del candidato. Los comandos son UUID únicos y no se reintentan automáticamente. HTTP 404 del motor se traduce a NOT_SUPPORTED; otras fallas devuelven estado PARTIAL sin inventar índices.

El resultado se guarda en SQLite con un nuevo ID y RDF N-Quads por grafos nombrados en el propio resultado, sin actualizar `last_good_run`. El contexto Ollama puede incluir escenarios y decisiones disponibles. Estos grafos todavía no están integrados con los grafos históricos existentes ni constituyen un sistema RDF unificado. El proceso no es reanudable y no guarda progreso hasta que termina o devuelve PARTIAL. El resultado siempre se etiqueta PARTIAL.

## Continuación: persistencia y RDF

La tabla aditiva `reliability_searches` registra el ID, estado y eventos `CANDIDATE_RUNNING` / `CANDIDATE_EVALUATED` antes y después de cada candidato. Un `request_id` repetido recibe 409; tras una excepción la ejecución queda `RECONCILIATION_REQUIRED` y no se reenvían órdenes automáticamente. No se implementó reanudación automática ni journal por comando, por lo que debe reconciliarse el estado del worker. No se cambia `last_good_run`.

`reliability_dataset` construye una vista de grafos nombrados con CIM de referencia, disponibilidad y observaciones de candidatos. El mapeo CIM-DSS es explícito y opcional; no se infiere identidad física. La función acepta grafos históricos, pero la API solo incluye automáticamente CIM y disponibilidad de la búsqueda: los grafos históricos de QSTS y decisiones aún no se migran automáticamente. No hay un único dataset persistente compartido entre todas las corridas.

`GET /api/reliability-search/{id}/asset-evidence?asset_id=Line.tail&start=2026-01-01T00:00:00Z&end=2026-01-02T00:00:00Z` usa SPARQL SELECT con parámetros ligados para activo, escenario e intervalo. `POST /api/reliability-search/{id}/explain` entrega a Ollama un paquete acotado de resultados registrados; datos ausentes se representan como NO_DATA y la respuesta generada no se valida automáticamente.
