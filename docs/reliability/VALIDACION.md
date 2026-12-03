# Validación

| Requisito | Archivo / prueba | Estado |
|---|---|---|
| Signo y local-only | `test_reliability_integration.py` | PASS |
| Endpoints reales, telemetría, TKG, MILP y Storage | `test_reliability_real_motor.py` | PASS con copia temporal sintética y motor local en memoria |
| Ausencia de Storage | `test_reliability_integration.py` | PASS con mock; resultado PARTIAL |
| Persistencia sin cambiar último resultado bueno y RDF nombrado | `test_reliability_integration.py` | PASS |
| Suite Python con motor local | `pytest tests -q -p no:faulthandler` | 45 passed, 6 warnings |
| Ruff archivos modificados | `ruff check ...` | PASS |
| Tests frontend | `node --test frontend/tests/*.test.js` | 2 passed |
| Optimización formal de confiabilidad, dataset semántico único y reanudación | No implementado | BLOCKED / NOT_RUN |
| Motor AWS, browser, Ollama instalado, Vite build y Biome | No ejecutados | NOT_RUN |

Las pruebas mock no son evidencia de conexión al motor. La prueba con motor real usa ASGI en proceso y no verifica red, WSS ni despliegue AWS. Las advertencias se originan en pytest-asyncio, XSD/pytest, Starlette y serialización RDFLib.

## Continuación — validación local

| Requisito | Evidencia | Estado |
|---|---|---|
| J afecta selección finita | `test_reliability_objective_changes_best_feasible_candidate` compara pesos de confiabilidad y costo | PASS con datos sintéticos |
| Dos candidatos con motor | `test_real_motor_fixture_cycle`: ambos rechazados por sobrecarga deliberada | PASS para rechazo; candidato físicamente viable NOT_RUN |
| SPARQL por activo y ventana | `test_named_dataset_sparql_preserves_historical_graph` | PASS con fixture RDF; migración integral BLOCKED |
| Persistencia e idempotencia | `test_search_checkpoint_prevents_replay`, `test_search_api_persists_and_rejects_duplicate` | PASS; reanudación automática NOT_RUN |
| Contexto Ollama | `test_ollama_context_contains_only_recorded_evidence` | PASS con mock; Ollama real NOT_RUN (servicio no respondió) |
| Suite completa | 50 passed, 13 warnings | PASS |
| Ruff | `ruff check .` | PASS |
| JavaScript | `node --test tests/*.test.js`: 2 passed | PASS |
| Biome | archivos modificados PASS; `biome check .` global: 23 errores, principalmente finales de línea preexistentes | FAIL global |
| Vite | build PASS; advertencia chunk >500 kB | PASS |

Ejemplo de respuesta mock, no de Ollama real: “SAIDI de referencia: 1,0 h/(cliente·año); candidato: sin datos.” La vista nueva permite consultar búsquedas existentes; no implementa formulario de creación ni SOC en kWh. No se ejecutó prueba visual de navegador ni AWS.
