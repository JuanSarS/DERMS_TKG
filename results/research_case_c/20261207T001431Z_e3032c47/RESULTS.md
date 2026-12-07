# Resultado verificable del caso C

Temporal Knowledge Graph-Assisted DERMS for Traceable Reliability-Aware Decision Support in Distribution Networks

Ejecución `20261207T001431Z_e3032c47`. Estado: **COMPLETED_WITH_LIMITATIONS**.

Se completaron 9 trabajos OpenDSS reales de 8760 pasos: 78840 solves horarios convergentes. Mismo alimentador experimental, perfil analítico 2025, 15 clientes, tasas/reparaciones/protecciones y SOC inicial verificados. El perfil anual es supuesto, no medición de demanda real.

**No hay candidata físicamente factible** entre las cinco evaluadas: se mantienen violaciones de tensión/corriente. El TKG rechazó además el control indisponible antes de enviarlo al motor. No se recomienda una acción ni se afirma un óptimo global.

| Caso | SAIFI [interrupciones/cliente/año] | SAIDI [h/cliente/año] | Dictamen |
|---|---:|---:|---|
| C0_FIXED_RATE | 0.158303049242 | 0.480909147727 | Baseline nativo |
| C1_STRESS_NO_DER | 0.158303429650 | 0.480910288949 | VIOLATION_REMAINS |
| C2 evaluada: area_b | 0.158303428478 | 0.480910285434 | VIOLATION_REMAINS |

Los valores C1/C2 de esta tabla son NOMINAL_ASSUMED. C2 es un comparador rechazado, no una decisión seleccionada. Los rangos LOW/HIGH están en `reliability_results.csv`. El cambio entre C1 y C2 es muy pequeño y no demuestra una mejora operativa admisible.

| Certificado | Estado |
|---|---|
| [CERT01_temporal_constraint](CERT01_temporal_constraint.json) | PASS |
| [CERT02_invalid_candidate_filtered](CERT02_invalid_candidate_filtered.json) | PASS |
| [CERT03_valid_candidate_opendss](CERT03_valid_candidate_opendss.json) | PASS |
| [CERT04_physical_feasibility](CERT04_physical_feasibility.json) | FAIL |
| [CERT05_provenance_trace](CERT05_provenance_trace.json) | PASS |
| [CERT06_baseline_reliability](CERT06_baseline_reliability.json) | PASS |
| [CERT07_annual_stress_reliability](CERT07_annual_stress_reliability.json) | FAIL |

CERT04 falla por los límites físicos. CERT07 no certifica beneficio anual admisible, aunque la cobertura anual y las sensibilidades se completaron. CERT06 incluye un circuito analítico OpenDSS real (SAIFI=0.3; SAIDI=0.8) y la invariancia de índices ante BESS con tasas/topología fijas.

Los despachos de descarga se midieron con `observed_kw` y SOC. La carga puede saturarse a capacidad; los conteos completos de tracking/limitación están en `physical_readback.json`. El SOC proyectado del plan es una aproximación y no sustituye el nativo.

La política desplegada es no calibrada y tiene una discontinuidad en 0–10%/10–30% para LOW/NOMINAL; ver `mapping_audit.json` y `SOURCE_AUDIT.md`. No es lícito interpretar estos índices como interrupciones observadas. Transformadores: TRANSFORMER_AGING_NOT_EVALUATED por falta de datos térmicos.

El grafo `trace.ttl` es único y contiene activos con URIs persistentes por huella del modelo, restricción temporal, estados, candidatas, trabajos, tasas, fuentes y decisiones. `pre_evaluation_overload_trace.ttl` y `causal_filter.json` conservan la evidencia de sobrecarga del baseline antes del envío de la candidata combinada; `provenance.sparql` verifica la cadena final. El resto de candidatas se filtró por conectividad, disponibilidad, SOC y potencia antes de sus trabajos.

## Reproducir

Desde `C:\Universidad\Maestria\DERMS_TKG`:

```powershell
.\scripts\run_case_c.ps1
```

Reconstruir el reporte desde evidencia local sin repetir el año:

```powershell
.\.venv-case-c\Scripts\python.exe -X utf8 -m scripts.case_c_report 'C:\Universidad\Maestria\DERMS_TKG\results\research_case_c\20261207T001431Z_e3032c47' --engine-repo 'C:\Universidad\Monitoria\DT_OpenDSS_cloud'
```

Detalles de instalación y recuperación: `docs/research_case_c/REPRODUCE.md`. El entorno usa Python del usuario; no depende de OpenAI.CodexPrimaryRuntime. Las series JSONL quedan locales y se excluyen de Git por tamaño.

## Código y evidencia

Commit base DERMS: `55f26a2dcf1b558128d789025a01da01ab8bfb3a`. Referencia local motor: `bc67255e8d7632a00f40bfc8aa8a8f2e33b84356`. Cambios locales sin commit/push. `implementation/` y `manifest.json` identifican por SHA-256 el código utilizado para reconstruir el reporte; cada request guarda el plan exacto evaluado. La verificación AWS es solo de lectura, con tags/digests reales, sin despliegue ni cambios de recursos.

Antes del digest queda resolver la elección/calibración dimensional de κ, la discontinuidad del mapeo y una familia de acciones que satisfaga los límites físicos existentes; se necesitan temperaturas/constantes independientes si se desea afirmar envejecimiento térmico de transformadores. No se cambian ratings, reguladores ni criterios de aceptación para forzar un PASS.
