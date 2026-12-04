# Protocolo experimental reproducible

Estado: PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS. No replicación del manuscrito.
Fuente canónica anual: motor/data/runtime/iasam_study_rating450/canonical_results.json.
Fuente canónica controlada: data/runtime/iasam_http_release/controlled_results.json.
Las cifras y figuras se regeneran de esos JSON; los resultados del artículo están separados.

## Modelo y experimentos

IEEE13 público preexistente, overlay independiente, 15 clientes experimentales,
3 Storage (300 kW/2000 kWh, 100/700, 500/4000), PV observado, no actuado.
El equivalente trifásico de los tres reguladores permite una zona radial nativa:
es una modificación explícita, no el IEEE13 original ni TYN_201.
NormAmps de cabecera 450 A, tasas, Repair 3 h/5 h, ubicaciones, perfil analítico,
peso de criticidad y precios son supuestos declarados. No son mediciones.

A: tres escenarios anuales independientes, 8760 intervalos horarios cada uno
(2025, UTC-05 fijo), 26280 intervalos totales. Sin control, dos BESS distribuidos,
o solo BESS centralizado. Despacho horario fijo reproducible; este experimento
mide exposición, no demuestra optimización anual. Persistencia SQLite por trabajo,
muestreo diario exportado; las series completas permanecen en el motor.
Todos convergen, pero mantienen violaciones de rating/tensión: VIOLATION_REMAINS.

B: misma red, demanda 0.6, fecha, protecciones, tasas y SOC inicial; 24 h/30 min.
B0 ignora restricciones semánticas, B1 deshabilita Storage.central, B2 añade
indisponibilidad de Storage.area_b de 17 a 20 h. La conectividad nativa entra
al RDF antes del MILP. SPARQL recupera restricciones por instante. Grupos de
recursos: reposo, todos disponibles, aguas abajo del activo crítico,
recursos individuales y una consigna deliberadamente superior al rating.
Se eliminan planes duplicados: 16 candidatos distintos dentro de los controles,
13 completados (624 intervalos), 3 rechazados. No se declara óptimo global.
La comparación no prueba que más restricciones reduzcan J: B0 puede obtener
mejor J porque dispone de más recursos.

## Factibilidad y objetivo

OpenDSS debe converger en cada intervalo, rating de líneas/transformadores <=1,
tensión dentro de [0.95,1.06] pu (límite superior de ensayo explícito), SOC nativo
entre reserva y capacidad, y cumplimiento de disponibilidad/reserva del TKG.
FULLY_FEASIBLE/FEASIBLE_OBSERVED exige todo; mitigación parcial nunca pasa ese filtro.
Potencia positiva del motor = descarga; conversión explícita desde battery_kw
positivo de carga en el planificador. El SOC PLANNED del MILP es pronóstico,
no estado físico. SolveSnap no integra energía; el motor avanza una vez por intervalo.

J usa términos operativos normalizados: exposición de sobrecarga pu²·h,
utilización crítica pu²·h, tensión fuera de rango pu²·h, throughput kWh,
pérdidas kWh y costo supuesto. Pesos/escalas/unidades se exportan con la solicitud.
SAIDI y SAIFI nunca son términos internos ni criterios de selección.

## Evaluación posterior

OpenDSS EnergyMeter.DoReliabilityCalc calcula índices anuales por zona válida.
La ventana 24 h conserva tasas base; sus índices no son tasas instantáneas QSTS.
Las ecuaciones 1-3 están implementadas para hot-spot y referencia aportados
con método/fuente; sin esas series se mantiene tasa base y
THERMAL_AGEING_NOT_EVALUATED. No se inventa un modelo térmico.
Tabla I/ecuación 4 tiene ambigüedad dimensional: sensibilidad explícita interpreta
coeficientes como fallas/milla/año y pondera horas/8760, convirtiendo a la unidad
nativa de cada línea. No es calibración científica. 0-10% no tiene coeficiente
publicado: el ensayo aplica slight_upper_bound=5e-6 como supuesto conservador.
Se conservan sensibilidades mínimo/centro/máximo y tasas originales restauradas.

## Robustez y alcance

Un contexto nativo independiente por escenario, secuencia temporal sin paralelizar
pasos. Dos trabajos independientes como máximo por worker. UUID idempotente y
journal antes del comando; respuesta incierta exige reconciliación, no replay.
Checkpoints guardan evidencia, no snapshot restaurable del estado nativo.
El smoke usa tres procesos HTTP loopback aislados, no credenciales reales;
no valida AWS, multi-host, tiempo real ni rendimiento del artículo cloud.
CPU/RSS son métricas de proceso, no consumo aislado si hubiera concurrencia.
