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
