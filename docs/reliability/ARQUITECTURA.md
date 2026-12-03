# Arquitectura experimental

`POST /api/reliability-runs` usa la sesión local indicada, ejecuta QSTS de referencia con perfil explícito, evalúa tasas base y ajustadas, consulta el grafo operativo antes del MILP energético, reinicia y aplica Storage por intervalo. Finalmente solicita estrés y confiabilidad del candidato. Los comandos son UUID únicos y no se reintentan automáticamente. HTTP 404 del motor se traduce a NOT_SUPPORTED; otras fallas devuelven estado PARTIAL sin inventar índices.

El resultado se guarda en SQLite con un nuevo ID y RDF N-Quads por grafos nombrados en el propio resultado, sin actualizar `last_good_run`. El contexto Ollama puede incluir escenarios y decisiones disponibles. Estos grafos todavía no están integrados con los grafos históricos existentes ni constituyen un sistema RDF unificado. El proceso no es reanudable y no guarda progreso hasta que termina o devuelve PARTIAL. El resultado siempre se etiqueta PARTIAL.
