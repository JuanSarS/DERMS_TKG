# Continuidad — 6 de diciembre de 2026, America/Bogota

Base DERMS `55f26a2dcf1b558128d789025a01da01ab8bfb3a`, rama local
`codex/caso-c-tkg-estres`, cambios sin commit/push. Estado inicial limpio.
La revisión `9faded8...` del prompt no corresponde al HEAD local; no se impuso ni
se descargó sobre esta copia. Inicialmente faltaban research_portfolio.py,
reliability_objective.py, operational_tkg.py, coupled_tkg.py y research_rag.py.
Se añadió un flujo CLI independiente reutilizando RDFLib y los endpoints reales,
sin rehacer el producto ni el MILP existente.

## Archivos de implementación

| Archivo | Cambio |
|---|---|
| `.gitignore` | Entorno separado y series JSONL voluminosas fuera de Git. |
| `backend/app/services/research_case_c.py` | Grafo RDF único, activos estables, SPARQL de conectividad/tiempo/energía/potencia, validadores de intervalos/unidades/contradicciones, candidatas finitas y objetivo normalizado. |
| `scripts/case_c_remote.py` | Ejecución secuencial por trabajo en el OpenDSS desplegado; requests/jobs persistentes, descarga íntegra, readback de Storage, selección conservadora y sensibilidad LOW/NOMINAL/HIGH. |
| `scripts/case_c_report.py` | Verificación independiente de series/hashes/rates/unidades, trazabilidad RDF, certificados, CSV, figuras 300 dpi, reporte e inventario de artefactos. |
| `scripts/case_c_native_validation.py` | Contraste analítico con OpenDSS real e invariancia BESS a tasas fijas; extracción OOXML local del manuscrito. |
| `scripts/run_case_c.ps1`, `setup_case_c.ps1` | Ejecución Windows con Python propio del usuario; sin dependencia de CodexPrimaryRuntime ni py launcher. |
| `requirements-case-c.lock.txt` | Versiones efectivamente instaladas, Windows x64/Python 3.13. |
| `tests/test_research_case_c.py` | Seis pruebas de límites temporales, topología, unidades/contradicciones, SOC, calendario, normalización y reporte parcial. |
| `SOURCE_AUDIT.md`, `REPRODUCE.md` | Fuentes, dimensiones, limitaciones y comandos reproducibles. |

En el JSON local excluido de Git se completó solo `base_url`, recuperada del
manifiesto y verificada en vivo. Nunca se imprimieron ni comprometieron credenciales.
Se conserva `.venv` anterior; se creó `.venv-case-c` con Python 3.13.14 del usuario.
Los metadatos egg-info generados por instalar el proyecto se restituyeron al estado
inicial; no forman parte del cambio.

## Evidencia y verificación

Ejecución `20261207T001431Z_e3032c47` bajo `results/research_case_c/`.
Nueve trabajos remotos con año completo 2025 de 8760 pasos; perfil analítico supuesto,
15 clientes, tres BESS. No es el alimentador del manuscrito. Cada candidata parte
del mismo SOC nativo y una instancia/contexto propio; los pasos son secuenciales.
La candidata indisponible no se envió al motor. Las cinco evaluadas dejan violaciones,
por lo que no hay decisión físicamente factible. No se afirma beneficio de confiabilidad.

Pruebas ejecutadas: `python -X utf8 -m pytest tests -q`: **28 passed** en DERMS;
la misma orden en el motor: **111 passed**. Python corresponde a `.venv-case-c`,
no al runtime de Codex. Ruff del código nuevo y parser de los tres PowerShell:
PASS tras corregir el formato detectado. La salida de pytest incluye avisos de
Starlette y diagnósticos Windows de primera oportunidad; los procesos devolvieron
código 0 y las aserciones pasaron. Logs de DERMS y smokes se conservan en
`data/runtime/case_c/` y en `validation/` de la entrega.

Smokes reales: Snapshot+WSS PASS, QSTS REST 288/288 y WSS 3/3. Verificación AWS
solo lectura PASS con URL y digests activos, sin despliegue ni cambio de recursos.
Prueba analítica OpenDSS: SAIFI 0.3 y SAIDI 0.8 h/cliente/año, invariancia a BESS
con tasas/topología fijas PASS. No hubo pruebas mock para estos resultados nativos.

El manifiesto, certificados y `RESULTS.md` de la ejecución son la fuente de verdad
para el cierre. `CERT04` y `CERT07` no pasan si falta una candidata físicamente
admisible, aunque estén disponibles los nueve años y todos sus pasos.

## Pendientes científicos

La Tabla I del manuscrito no respalda una calibración comprobada; [22] es un trabajo
de pronóstico de carga. La política desplegada `slight_upper_bound` para 0–10%
produce discontinuidad para LOW/NOMINAL y no debe describirse como un modelo
monótono de falla térmica. Se preservó y auditó su contrato. Se necesitan una
política κ justificada, acciones factibles bajo los límites actuales y, para
transformadores, temperaturas/constantes independientes. Las saturaciones de carga
se reportan por readback; no se sustituye el SOC nativo por la proyección del plan.
