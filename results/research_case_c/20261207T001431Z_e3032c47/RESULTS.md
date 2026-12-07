# Resultado verificable del caso C

Temporal Knowledge Graph-Assisted DERMS for Traceable Reliability-Aware Decision Support in Distribution Networks

Ejecución 20261207T001431Z_e3032c47. Estado: **COMPLETED_WITH_LIMITATIONS**. Dictamen: **NO_FEASIBLE_CANDIDATE**.

Se reconstruyó el reporte solo con los nueve trabajos anuales OpenDSS y los JSON/CSV archivados; no se repitió QSTS. Todas las candidatas incumplen tensión (máximo ≈1.0593 pu, límite 1.05 pu) y la tasa térmica de Line.650632 (máximo ≈1.23 pu, límite 1.00 pu).

combined reduce la sobrecarga de Line.650632 de 2,347 a 2,286 horas frente a idle (61 h; 2.6%). Es **mitigación térmica parcial**, no **operación plenamente factible**: persisten violaciones de tensión y térmica. No se recomienda acción operativa ni se afirma óptimo global.

## Tabla reconstruida para el digest

SAIDI/SAIFI son valores nativos OpenDSS archivados con NOMINAL_ASSUMED bajo la política previa, preservados sin inferir valores nuevos. delta_fault_rate es DERIVED, una sensibilidad no calibrada.

| candidate | overload_hours | max_utilization | min/max_voltage | delta_fault_rate [failures/year] | SAIDI [h/customer/year] | SAIFI [interruptions/customer/year] | physical_status | provenance |
|---|---:|---:|---:|---:|---:|---:|---|---|
| idle | 2347 | 1.238185769 | 0.957026318/1.059283529 | 5.07428739449e-07 | 0.480910288949 | 0.158303429650 | INFEASIBLE: Vmax 1.059284>1.05; Line.650632 Umax 1.238186>1.00 | RDF https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/native-run/edcaeff9-508e-4ad3-bed2-867496cb556e -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/overload/edcaeff9-508e-4ad3-bed2-867496cb556e -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/rate-mapping/edcaeff9-508e-4ad3-bed2-867496cb556e; trace.ttl; tkg_filter.csv admissible=True; causal_filter pre-submission gate=False; archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED |
| area_a | 2304 | 1.231180461 | 0.957688662/1.059282502 | 4.98132004981e-07 | 0.480910289345 | 0.158303429782 | INFEASIBLE: Vmax 1.059283>1.05; Line.650632 Umax 1.231180>1.00 | RDF https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/native-run/22643538-5eb9-4504-b82c-0ae1174e6393 -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/overload/22643538-5eb9-4504-b82c-0ae1174e6393 -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/rate-mapping/22643538-5eb9-4504-b82c-0ae1174e6393; trace.ttl; tkg_filter.csv admissible=True; causal_filter pre-submission gate=False; archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED |
| area_b | 2321 | 1.231183031 | 0.957506932/1.059282502 | 5.01807458143e-07 | 0.480910285434 | 0.158303428478 | INFEASIBLE: Vmax 1.059283>1.05; Line.650632 Umax 1.231183>1.00 | RDF https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/native-run/46a035c0-07e7-4c79-90fe-35355605dfeb -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/overload/46a035c0-07e7-4c79-90fe-35355605dfeb -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/rate-mapping/46a035c0-07e7-4c79-90fe-35355605dfeb; trace.ttl; tkg_filter.csv admissible=True; causal_filter pre-submission gate=False; archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED |
| central | 2296 | 1.231183027 | 0.957688369/1.059282502 | 4.96402379964e-07 | 0.480910311488 | 0.158303437163 | INFEASIBLE: Vmax 1.059283>1.05; Line.650632 Umax 1.231183>1.00 | RDF https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/native-run/71e6ffe5-3948-4082-a3b9-ce91a4a2a30c -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/overload/71e6ffe5-3948-4082-a3b9-ce91a4a2a30c -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/rate-mapping/71e6ffe5-3948-4082-a3b9-ce91a4a2a30c; trace.ttl; tkg_filter.csv admissible=True; causal_filter pre-submission gate=False; archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED |
| combined | 2286 | 1.231183029 | 0.957688369/1.059282502 | 4.94240348692e-07 | 0.480910345047 | 0.158303448349 | INFEASIBLE: Vmax 1.059283>1.05; Line.650632 Umax 1.231183>1.00 | RDF https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/native-run/72e6a2e3-828e-4da0-8224-a6390dc275fb -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/overload/72e6a2e3-828e-4da0-8224-a6390dc275fb -> https://example.org/derms/case-c/75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69/rate-mapping/72e6a2e3-828e-4da0-8224-a6390dc275fb; trace.ttl; tkg_filter.csv admissible=True; causal_filter pre-submission gate=True; archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED |

## Sensibilidad térmica case_c_kappa_monotone_v1

Estado **NO CALIBRADA**. Exposiciones de annual_asset_exposure.csv normalizadas por 8760 h/año y ponderadas por longitud de línea en millas (ft/5280). Coeficientes asumidos en failures/mile/year para bandas (1.0,1.1], (1.1,1.3], (1.3,1.5], >1.5: 5e-6, 5e-6, 3e-5, 3e-4; hasta 1.0: cero. Bordes como el clasificador archivado; auditoría de unidades en case_c_sensitivity_audit.json.

Se conserva la cadena RDF trace.ttl/provenance_trace.json. CERT01_temporal_constraint.json verifica el intervalo semiabierto; causal_filter.json y pre_evaluation_overload_trace.ttl acreditan que la observación de sobrecarga baseline precedió al envío de combined. CERT04 y CERT07 siguen en FAIL; los demás certificados conservan su estado archivado.

SAIDI/SAIFI bajo los coeficientes alternativos: **NOT_RECALCULATED**. No hay replay nativo archivado compatible; este postproceso solo calcula delta_fault_rate. Envejecimiento térmico del transformador no evaluado.

## Reconstrucción local

Desde la raíz, con Python local ya instalado: & 'C:\Program Files\Typhoon HIL Control Center 2026.3\python3_portable\python.exe' -m scripts.case_c_digest results/research_case_c/20261207T001431Z_e3032c47. Lee JSON/CSV y no ejecuta el motor ni abre series JSONL.
