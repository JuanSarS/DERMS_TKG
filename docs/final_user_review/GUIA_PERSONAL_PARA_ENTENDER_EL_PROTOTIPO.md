# Guía personal para entender el prototipo

**Revisión: 4 de diciembre de 2026 · Lectura principal: unos 15 minutos; manual para consultar mientras operas.**

Esta guía contrasta código, archivos originales y resultados guardados. No se ejecutaron nuevas simulaciones ni se modificaron resultados para escribirla. Se recalcularon ejemplos con telemetría existente y se consultó SQLite en modo solo lectura. «Real AWS» significa ejecución real del software sobre una **red experimental simulada**, nunca medición de una red física.

## Nivel 1 · Lo que necesitas entender primero

Construimos un laboratorio para decidir cómo usar baterías sin perjudicar la red. Queremos reducir estrés y sobrecargas y, cuando existan datos adecuados, evaluar su efecto sobre confiabilidad.

| Componente | Trabajo concreto |
|---|---|
| OpenDSS Cloud | Carga el modelo eléctrico, aplica consignas, avanza el tiempo y calcula corrientes, tensiones, pérdidas y energía física de las baterías. EnergyMeter calcula confiabilidad. |
| DERMS | Propone despachos energéticos, construye alternativas, pide verificarlas al motor y escoge la mejor alternativa factible evaluada. |
| TKG | Guarda qué activo existe, cómo se conecta, cuándo está disponible y qué ocurrió en cada corrida. Sus restricciones temporales cambian el despacho antes de simularlo. |
| MILP | Programa carga y descarga mediante un modelo energético simplificado. No resuelve el flujo eléctrico. |
| Ollama local | Ayuda a consultar hechos persistidos con citas. No controla equipos ni valida por sí mismo explicaciones eléctricas. |

**Tenemos dos objetivos distintos.** Primero el MILP busca un despacho económico con penalización del movimiento de energía. Después J compara la utilización y otras magnitudes calculadas por OpenDSS. SAIDI y SAIFI son indicadores posteriores: no forman parte de ninguno de esos objetivos.

**Datos:** partimos del IEEE13 público, añadimos modificaciones explícitas, tres baterías y un PV. El perfil anual es matemático, las ampacidades son supuestas y hay 15 clientes experimentales. Las tasas de falla se toman como referencia del manuscrito y se adoptan como supuestos para esta otra red. No reproducimos su alimentador de 1.396 clientes.

**Qué se observó:** la prueba anual local redujo las horas de sobrecarga de cabecera de 2.347 a 2.293/2.285, pero dejó violaciones. La comparación AWS de 24 h evaluó 16 propuestas: 13 factibles y tres rechazadas. La última prueba de interfaz, de una hora, tuvo seis propuestas: cinco factibles y una rechazada. Son experimentos diferentes.

**Qué puedes afirmar:** funciona la cadena interfaz → DERMS/TKG → motor AWS autenticado → evidencias SQL/RDF → explicación local citada. Los ejemplos eléctricos revisados son coherentes. **No demostramos una reducción calibrada de SAIDI/SAIFI, un óptimo global de red ni validez para una red real.**

Para verlo sin repetir cálculos, con los servicios iniciados abre [la comparación guardada](http://127.0.0.1:5173/?run=27458866-681b-49d6-a5d6-84f9cef0840f). El nivel 3 explica cómo arrancarlos.

## Nivel 2 · Datos, métodos y resultados

### 1. Versiones y mapa de fuentes

Se revisó el motor en rama `codex/motor-opendss-confiabilidad`, commit `bc67255e8d7632a00f40bfc8aa8a8f2e33b84356`, y DERMS en `codex/reliability-derms-tkg`, commit `a1d9bf8d0d71892db6aca84adfff41b1934a487a`. Este último, «Example», cambia el archivo de ejemplo de configuración; su padre `0122047` contiene la interfaz actual. Ambos árboles estaban limpios antes de crear esta guía. El motor observado en AWS utiliza imágenes con etiqueta `f55c582`, no el último commit documental local. La comprobación de etiquetas/digests no equivale a una atestación criptográfica del código fuente.

Para que las tablas sean legibles, **M/** significa `C:/Universidad/Monitoria/DT_OpenDSS_cloud/` y **D/** significa `C:/Universidad/Maestria/DERMS_TKG_reliability/`. Las rutas abreviadas siguientes son relativas a esas raíces exactas.

| Clave | Archivo verificable |
|---|---|
| RED | [M/data/networks/ieee13/IEEE13Nodeckt.dss](C:/Universidad/Monitoria/DT_OpenDSS_cloud/data/networks/ieee13/IEEE13Nodeckt.dss), con `IEEELineCodes.DSS` y dependencias referenciadas. |
| CASO | [M/scripts/build_research_case.py](C:/Universidad/Monitoria/DT_OpenDSS_cloud/scripts/build_research_case.py), `M/data/research/ieee13/Master.dss`, `manifest.json`, `annual_profile.csv`. |
| MOTOR | `M/packages/simulation_core/engine.py`, `research.py`, `reliability.py`, `research_stress.py`. |
| DECISIÓN | [D/backend/app/services/research_portfolio.py](C:/Universidad/Maestria/DERMS_TKG_reliability/backend/app/services/research_portfolio.py), `dispatcher.py`, `objective_registry.py`, `reliability_objective.py`. |
| ANUAL | [D/docs/publication/EVIDENCE_FOR_DIGEST/canonical_annual_results.json](C:/Universidad/Maestria/DERMS_TKG_reliability/docs/publication/EVIDENCE_FOR_DIGEST/canonical_annual_results.json); ejecución `M/scripts/run_research_evidence.py`. |
| AWS24 | [D/data/runtime/cloud_validation/all_20261204_01/result.json](C:/Universidad/Maestria/DERMS_TKG_reliability/data/runtime/cloud_validation/all_20261204_01/result.json), corrida `27458866-681b-49d6-a5d6-84f9cef0840f`. |
| NATIVO | [D/docs/cloud/evidence/native_physical_summary.json](C:/Universidad/Maestria/DERMS_TKG_reliability/docs/cloud/evidence/native_physical_summary.json), carga/descarga AWS de una hora. |
| UI | [D/docs/ui/PRUEBA_MANUAL_20261204.json](C:/Universidad/Maestria/DERMS_TKG_reliability/docs/ui/PRUEBA_MANUAL_20261204.json), `GUIA_INTERFAZ_ACTUAL.md`, `D/frontend/src/pages/study.js`, `components/charts.js`. |
| MANUSCRITO | `C:/Universidad/Tesis Maestria/Quantifying_DERMS_performance_v0.docx`; extracción trazable `D/docs/publication/EVIDENCE_FOR_DIGEST/source_parameters.json`. |

El manuscrito de Montenegro, Belchandan, Kerestes y Ramos es la fuente metodológica principal. Se verificó su SHA-256 `478fc3fcd4d35ce66163d88469d3c3a9f64281759212345cc2352478cb87ccf3`, texto y tablas contra la extracción conservada. Sus ecuaciones 1–4 y tabla I orientan envejecimiento/sensibilidad; sus figuras muestran **su** alimentador y sus experimentos. Su tabla de resultados —por ejemplo SAIDI basal 2,00474 y SAIFI 0,2066— no contiene nuestros resultados.

La referencia Noreña y Perez, *Energies* 19(8), 1982, DOI `10.3390/en19081982`, corresponde a arquitectura y desempeño cloud, no a un algoritmo de confiabilidad. Las llamadas eléctricas se verifican en MOTOR y su contrato; referencias oficiales: OpenDSS/EPRI y DSS-Extensions, identificadas también en los documentos existentes de `D/docs/final_user_review/`.

### 2. Procedencia de los datos

**Publicado** no significa medido en nuestra red. **Supuesto** significa valor elegido para experimentar, aunque aparezca explícito y sea reproducible.

| Dato | Valor utilizado | Fuente original | Archivo | Clasificación | ¿Por qué se utilizó? |
|---|---|---|---|---|---|
| Alimentador | IEEE13 público, adaptado | Caso EPRI/OpenDSS: SourceForge `electricdss/.../IEEETestCases/13Bus` | RED; URL y hash en CASO/manifest | Publicado + modificado | Red pequeña, desequilibrada y reproducible; no TYN_201. |
| Líneas | 12 elementos, incluido interruptor 671692 | DSS público: nodos, fases, longitudes y matrices de impedancia | RED y `IEEELineCodes.DSS` | Publicado | Conservar la física del caso base; no se estiman impedancias desde el TKG. |
| Tensiones nominales | 115; 4,16; 0,48 kV | DSS público | RED; CASO/Master | Publicado | Bases de tensión y transformaciones. |
| Ampacidad cabecera | 450 A, `Line.650632` | Diseño del experimento | CASO, bucle de líneas | Supuesto | Crear un caso de estrés explícito. No es capacidad certificada del conductor. |
| Otras ampacidades | 650 A trifásicas; 400 A restantes | Regla del generador | CASO | Supuesto | Umbrales reproducibles. Justificación técnica del valor exacto: **FUENTE NO VERIFICADA**. |
| Transformadores conservados | Sub: 5.000 kVA, 115/4,16 kV delta/estrella; XFM1: 500 kVA, 4,16/0,48 kV estrella/estrella | RED | RED; CASO añade confiabilidad | Publicado + propiedades añadidas | Representar subestación y ramal de baja tensión. |
| Regulación modificada | Reg1–3 y sus controles deshabilitados; `research_reg`: 5.000 kVA, 4,16/4,16 kV, estrella/estrella, taps 1/1,05, XHL 0,01 | Diseño propio | CASO/Master | Equivalente supuesto | Conseguir zona radial admitida por confiabilidad nativa. No es equivalencia validada de regulación dinámica. |
| Cargas/clientes | 15 cargas; un cliente por carga: 15 | Potencias del IEEE13; clientes asignados | RED líneas 108–122; CASO `numcust=1` | Publicado / supuesto | Demanda eléctrica de prueba y denominador explícito de índices. No 1.396 clientes. |
| Perfil anual | 8.760 multiplicadores horarios de 2025 | Fórmula analítica propia | CASO `profile()` y CSV | Sintético | Ensayar un año completo sin atribuir mediciones inexistentes. |
| Demanda AWS24/UI | Multiplicador constante 0,60 | Configuración del estudio | AWS24/request; UI | Supuesto | Escalar la demanda del modelo al 60%; no significa SOC ni reducción lograda del 40%. |
| Datos usados por MILP actual | Demanda constante por recurso = potencia nominal de esa batería; PV previsto = 0 | `resource_plan()` | DECISIÓN | Aproximación supuesta | Generar propuestas energéticas; no usa el CSV anual ni predice las cargas de cada nodo. |
| Ausgrid | Histórico `ausgrid_c12_2011-07-01.csv` | Módulo anterior | `D/backend/app/services/ausgrid.py`, `experiments.py` | Histórico, ajeno a este experimento | **No participa** en `research_portfolio` actual. |
| Baterías | area_a: nodo 675, 300 kW/2.000 kWh; area_b: 634, 100/700; central: 671, 500/4.000 | Diseño propio | CASO | Supuesto | Comparar recursos en posiciones diferentes y una alternativa central. No hubo optimización de ubicación/tamaño. |
| Estado inicial | 60%: 1.200/420/2.400 kWh | Declaración DSS | CASO; inventario nativo | Supuesto, luego estado simulado | Inicio equivalente entre candidatos. |
| Reserva / eficiencias | 20%; carga 95%, descarga 95% | Declaración DSS; reserva también aparece en manuscrito | CASO | Supuesto adoptado | Límites y pérdidas reproducibles; no ficha técnica de baterías instaladas. |
| Reposo / inversor | 0,5% de kW nominal: 1,5/0,5/2,5 kW; kVA nominal = kW nominal | Declaración DSS | CASO | Supuesto | Modelar consumo auxiliar y límite del inversor. |
| PV | Nodo 675, Pmpp 80 kW, inversor 100 kVA, irradiancia 1 constante | Diseño propio | CASO | Supuesto | Se simula y observa. DERMS no lo regula en este estudio. |
| Falla de líneas | 0,1 fallas/milla/año; DSS en ft: 0,1/5.280 | Manuscrito, sección III | CASO; MANUSCRITO | Referencia adoptada como supuesto | Se trata toda línea como equivalente aéreo. No se utilizó su tasa subterránea de un tercio. |
| Falla de transformadores | 0,001 fallas/equipo/año | Manuscrito, sección III | CASO | Referencia adoptada como supuesto | Confiabilidad nativa con transformadores explícitos. |
| Reparación | Líneas 3 h; transformadores 5 h; permanentes 100% | Diseño propio | CASO | Supuesto | No hay historial de averías. El manuscrito alude a promedios EIA; no justifica estos tiempos por activo. |
| Protección/zona | Fuse.research_head; EnergyMeter.research; restauración supuesta desactivada | Diseño propio | CASO; MOTOR/reliability | Supuesto | Zona nativa explícita; no coordinación de protecciones de una distribuidora validada. |
| Precio / criticidad | Compra 0,5 AUD/kWh 17–20 h, 0,1 resto, venta 0; XFM1 peso 10, resto 1 | Configuración propia | DECISIÓN; AWS24/request | Supuesto | Incentivo horario y prioridad operacional; no tarifa contratada ni criticidad medida. |

Las 15 cargas son: 671; 634a/b/c; 645; 646; 692; 675a/b/c; 611; 652; 670a/b/c. Sus kW nominales, en ese orden: 1.155; 160/120/120; 170; 230; 170; 485/68/290; 170; 128; 17/66/117. Conexiones, kvar y modelos de carga están en RED: no todas son potencia constante.

Para localizar cada longitud sin ambigüedad, RED declara en ft: 650632=2.000, 632670=667, 670671=1.333, 671680=1.000, 632633=500, 632645=500, 645646=300, 692675=500, 671684=300, 684611=300, 684652=800; 671692 es el interruptor de impedancia explícita reducida. Las impedancias completas son matrices de `LineCode`, no una única resistencia universal.

**Perfil exacto:** para día del año d y hora decimal h:

`m(d,h)=round(0,48 + 0,20·[1+cos(2π(d−32)/365)]/2 + 0,28·[1+cos(2π(h−19)/24)]/2, 8)`.

0,48 es base; 0,20 amplitud estacional; 0,28 amplitud diaria, con máximo diario a las 19 h. Todos son adimensionales y supuestos. El 1 de enero a las 00 h produce **0,84233077**. Hay 365×24=8.760 horas porque 2025 no es bisiesto; el generador contempla 8.784 en años bisiestos. El estudio AWS24 usa 0,60 constante, **no ese perfil**.

### 3. Ecuaciones y comprobación física

OpenDSS resuelve flujo AC desequilibrado: combina la matriz de admitancias y las leyes de Kirchhoff (`Y·V=I(V)`) con los modelos de líneas, transformadores y cargas. En QSTS repite soluciones eléctricas por intervalo y actualiza los estados temporales. No es una simulación electromagnética de transitorios rápidos. El envoltorio en `M/packages/simulation_core/engine.py` controla las llamadas y lee magnitudes; no contiene un flujo paralelo escrito por DERMS. No se atribuye aquí un algoritmo iterativo específico sin verificarlo en la versión nativa.

En las fórmulas, Δt está en horas; pu significa valor dividido por su base. Los ejemplos B0/B2 siguientes proceden de **AWS24, paso 36**, intervalo 1 de enero de 2025, 17:30–18:00 UTC−05. La fecha simulada no es la fecha real de ejecución, 4 de diciembre de 2026.

| Método | Ecuación, significado y unidades | Ejemplo y ubicación |
|---|---|---|
| Potencias | Por fase, `S=V·conj(I)=P+jQ`; P activa [kW], Q reactiva [kvar], módulo de S [kVA]. Para total de un terminal `\|ΣS\|=√(P²+Q²)`. | Cabecera B0: P=1.679,6122 kW, Q=599,9057 kvar → 1.783,5313 kVA. MOTOR/engine lee `Powers()`. OpenDSS resuelve el circuito; DERMS no implementa otro flujo. |
| Línea | `U=max(\|I_fase\|)/I_nominal` [pu], usando terminal de referencia. | 269,72394/450=0,59938653: **59,94%**, no 59,94% de sobrecarga. MOTOR/engine. |
| Transformador | `U_w=Σ_fase \|S_w,fase\|/kVA_w`; `U=max_w U_w`. Se consideran los devanados. | XFM1: 268,19536/500=0,53639072; segundo devanado 265,25309/500=0,53050619. MOTOR/engine. Sumar módulos por fase no es idéntico al módulo de la suma en una red desequilibrada. |
| Sobrecarga | `H=Σ 1[U>1]·Δt` [h]; severidad `Σ max(U−1,0)²·Δt` [pu²h]. J añade criticidad. | ANUAL/cabecera sin control: H=2.347 h y severidad=38,53795 pu²h. MOTOR/research y DECISIÓN. No es temperatura medida. |
| SOC | `SOC%=100·E/C`; E energía almacenada [kWh], C capacidad [kWh]. | area_b: 420/700×100=60%; reserva 140 kWh=20%. MOTOR/engine lee energía de OpenDSS. |
| Balance planificado | `E_t=E_(t−1)+η_c·c_t·Δt−d_t·Δt/η_d`; c,d≥0 [kW]. | Es la previsión de `dispatcher.py`; **omite consumo auxiliar**, por lo que no sustituye al SOC nativo. |
| Balance físico comprobado | En descarga de este modelo: `E_f=E_i−(P_observada+P_reposo)·Δt/η_d`. En carga: `E_f=E_i+(\|P_observada\|−P_reposo)·Δt·η_c`. | NATIVO: +10,000016 kW durante 0,5 h → 420−(10,000016+0,5)×0,5/0,95=414,473676 kWh. Después −9,999999 kW → 418,986175 kWh. Son auditorías del modelo DSS declarado; la integración real la hace OpenDSS. |
| Pérdidas | Energía perdida `Σ P_pérdidas·Δt` [kWh]; diferencia entrada/salida incluye pérdidas del elemento. | NATIVO: (37,1784045+37,8069459)×0,5=37,4926752 kWh. MOTOR/engine/research. No confundir kW con kWh. |
| Falla de línea | `λ_elemento=λ_longitud·L` [fallas/año]; transformador usa tasa por equipo. | Cabecera: 0,1×2.000/5.280=0,03787879 fallas/año. Repair=3 h; transformador λ=0,001 y Repair=5 h. MOTOR/reliability entrega parámetros al motor. |
| SAIFI | Conceptualmente `Σ_eventos λ_e·N_afectados,e / N_total` [interrupciones/cliente/año]. | Zona research: **0,1583030492**. Es salida nativa, no suma simple de tasas de todas las ramas. MOTOR/reliability: `DoReliabilityCalc`. |
| SAIDI | Conceptualmente `Σ_eventos λ_e·r_e·N_afectados,e / N_total` [h/cliente/año]; r reparación/restauración aplicable. | Zona research: **0,4809091477** h/cliente/año ≈28,85455 min/cliente/año. Son expectativas anuales, no minutos interrumpidos durante la prueba de una hora. |

**Comprobación de reposo:** B2/area_b recibe 0 kW, observa −0,5 kW y conserva E=292,421021 kWh. El auxiliar se alimenta desde la red en ese estado; no corresponde restarlo nuevamente de la batería. En la API del motor positivo significa entrega/descarga, negativo absorción/carga. El MILP guarda `battery_kw=c−d`, con signo contrario; `resource_plan()` lo invierte.

**Comprobación de red:** a las 17:30 B0 entrega 40 kW en area_b, mientras B2 la mantiene en reposo; además la central está disponible solo en B0. La corriente máxima de cabecera es **269,724 A en B0 frente a 302,417 A en B2**. XFM1 pasa de **53,639% a 60,093%** al comparar esos escenarios. Es coherente con menor aporte de baterías aguas abajo y mayor demanda desde arriba. No permite atribuir toda la diferencia de cabecera únicamente a area_b, porque también cambia la central. Una utilización de 0,6 pu significa 60% del límite declarado.

#### Degradación: lo que está implementado y lo que se activó

En `M/packages/simulation_core/research_stress.py`:

- **Líneas, ecuación 4 interpretada:** `λ_nueva=λ_base+(Σ δ_banda·Δt/H_año)·conversión_milla_a_unidad_DSS`. δ se elige de la tabla I: exceso 10–30% → 10⁻⁷…5×10⁻⁶; 30–50% → 10⁻⁵…5×10⁻⁵; >50% → 10⁻⁴…5×10⁻⁴. La dimensión temporal de la tabla y la normalización requieren interpretación; no constituyen calibración del IEEE13. ANUAL activa `EQ4_ANNUAL_RATE_ASSUMPTION`, añade para exceso 0–10% el supuesto `slight_upper_bound`, y usa H=8.760. Cabecera sin control: integral=0,00879745; tasa por ft/año pasa de **0,00001893939394 a 0,00001893958414**. Es sensibilidad asumida, no deterioro medido. La opción conservadora sin calibración no infiere ese incremento. En ventanas de 24 h solo se informa exposición, sin anualizar artificialmente esa ventana.
- **Transformadores, ecuaciones 1–3:** `FAA(θ)=exp[15000/383,15−15000/(θ+273,15)]`; θ hot-spot [°C], FAA adimensional. `FEQ=Σ FAA·Δt/H_año`; `λ_nueva=λ_base·FEQ_nuevo/FEQ_base`, con base positiva. Se necesitan temperaturas hot-spot y referencia, con fuente/método. **No se activó con datos térmicos reales**: `THERMAL_AGEING_NOT_EVALUATED`. FAA(110 °C)=1 ilustra la ecuación, pero es un ejemplo analítico, no temperatura observada. No existe ejemplo experimental térmico verificable en nuestras corridas. Se mantiene la confiabilidad basada en la tasa explícita del transformador.

No se inventan temperaturas a partir de utilización. Para una red real faltan historial de fallas/reparaciones, clientes por punto, coordinación/restauración, ampacidades verificadas, curvas reales, estado de activos, parámetros térmicos y el modelo original TYN_201. Sus 608 baterías residenciales de 13 kWh y batería central de 6 MW/18 MWh no se importaron al prototipo.

### 4. Qué optimizamos: dos decisiones sucesivas

**Primero, el MILP.** `dispatcher.py` decide por intervalo carga c, descarga d, importación i, exportación x, energía prevista E y variables binarias que impiden cargar/descargar o importar/exportar simultáneamente. También admite carga flexible, pico y recorte PV, pero en este caso sus servicios/pesos están desactivados o a cero.

Su objetivo activo es:

`min Σ_t Δt·[precio_compra_t·i_t − precio_venta·x_t + 0,01·(c_t+d_t)]`.

El primer término es AUD; el segundo penaliza throughput [kWh] con coeficiente de intercambio 0,01, escala 1. Es una preferencia modelada, no costo de envejecimiento calibrado. Con area_b a 40 kW de descarga, demanda prevista 100 kW y precio punta 0,5, el balance prevé importar 60 kW: media hora aporta 15 AUD y penalización 0,2. Es una reconstrucción de los datos/configuración del plan, no una factura medida.

Restricciones: balance `i−x=demanda+c−d−PV+recorte`, límites de potencia y energía, eficiencias y exclusividad de modos. La política de propuestas limita carga al 30% y descarga al 40% de kW nominal; importación al doble del nominal y exportación al nominal. Exige energía final prevista ≥70% de la inicial. El TKG puede bloquear disponibilidad, reducir potencia y elevar reserva mínima. La comprobación física posterior verifica límites nativos y reservas; no añade automáticamente esa meta terminal del 70% como requisito observado.

El solver SciPy/HiGHS tiene límite de 45 s y brecha relativa configurada de 1%. **El MILP no conoce las ecuaciones nodales completas ni garantiza tensiones/corrientes viables.** Tampoco optimiza directamente pérdidas de red o confiabilidad. Fuente: DECISIÓN, `dispatcher.py`, `resource_plan()`.

**Después, J.** Solo se seleccionan propuestas factibles observadas. `assess_portfolio()` calcula:

`J = 100·O/1 + U/24 + 100·V/1 + 0,01·B/1000 + 0,01·L/1000 + 0·C/1000`.

| Término | Magnitud acumulada antes de normalizar | Unidad / referencia |
|---|---|---|
| O | Σ activos/tiempos criticidad·max(utilización−1,0)²·Δt | pu²h ponderadas / 1 |
| U | Σ criticidad·utilización²·Δt | pu²h ponderadas / 24 |
| V | Campo reservado a exceso de tensión | pu²h / 1; **actualmente permanece en cero**: se rechaza por tensión mediante el filtro, sin acumular penalización V. |
| B | Σ baterías \|potencia AC observada\|·Δt | kWh / 1.000 |
| L | Σ pérdidas activas de red·Δt | kWh / 1.000 |
| C | Σ max(0,−total_kw)·0,1·Δt | AUD / 1.000; peso cero, diferente del precio horario del MILP. |

Todos los cocientes usan referencias con la unidad correspondiente; J es adimensional. B incluye consumo AC de reposo: no mide exclusivamente ciclado de celdas. En los candidatos factibles O=0; las tensiones se mantienen dentro de 0,95–1,06 pu y no aportan penalización V.

Ejemplo AWS24/B0-all:

`J=115,836846969/24 + 0,01·1276,144619760/1000 + 0,01·866,562393963/1000 = 4,84796236051`.

Una J menor mejora **esta ponderación**, para igual horizonte, red, límites y pesos; no significa mayor confiabilidad probada. No compares directamente J de una hora con J de 24 horas. SAIDI/SAIFI quedan fuera porque son expectativas anuales, dependen de tasas/modelos y deben evaluarse por el motor sin premiar mejoras no demostradas.

### 5. Cómo interviene el grafo y qué significan B0/B1/B2

El TKG es un dataset RDF persistido en `D/data/runtime/derms.sqlite`, tabla `rdf_quads`; SQL guarda además solicitudes, estados y resultados en `reliability_searches`. Un activo conserva identidad basada en huella del modelo y nombre DSS. Grafos por corrida/candidato conservan estados y citas sin reemplazar el pasado. No se inventó una correspondencia CIM para nombres que no la tienen.

`knowledge_graph()` registra conectividad nativa y eventos; `constraints_asof()` consulta por SPARQL el intervalo **inicio incluido, fin excluido**. Ante eventos superpuestos domina la indisponibilidad; se aplica el menor máximo de potencia y la mayor reserva mínima. La conectividad determina qué baterías están aguas abajo del equipo crítico. Es conocimiento útil antes de optimizar, no un cálculo de sensibilidad eléctrica.

| Escenario | Qué cambia antes del MILP |
|---|---|
| Recursos disponibles, B0 | Sin bloqueos adicionales; también optimiza baterías. No significa «sin DERMS». |
| Restricción fija, B1 | La central queda indisponible todo el estudio. |
| Restricciones temporales, B2 | Mantiene el bloqueo central y añade area_b indisponible 17:00–20:00 UTC−05. |

El grafo cambia consignas: area_b entrega 40 kW en B0 a las 17:30 y queda en reposo en B2. En `D/docs/final_user_review/EVIDENCIAS_MANUALES/window_changed_summary.json` se conserva además la prueba anterior de cambio de ventana. **B2 no tiene que superar B0:** dispone de menos recursos; su aporte es respetar información temporal que un despacho sin ella ignoraría.

Se ensayan reposo, todos los recursos permitidos, recursos aguas abajo y recursos individuales; se deduplican planes iguales. Se incluye una propuesta intencional sobre potencia nominal para verificar rechazo. Si no existe ninguna factible se informa `NO_FEASIBLE_CANDIDATE`. El resultado es el **mejor candidato evaluado**, no un óptimo global del sistema eléctrico.

### 6. Recorrido real, desde el formulario hasta las curvas

1. El navegador envía caso, fechas, resolución, límites y restricciones a FastAPI local. Se valida destino HTTPS autenticado y evidencia de despliegue.
2. OpenDSS carga/valida el circuito; devuelve inventario, procedencia, zona y confiabilidad basal. Si faltan propiedades requeridas informa `MISSING_MODEL_DATA`, sin tomar defaults como datos verificados.
3. DERMS prepara conocimiento de red, persiste restricciones y consulta el TKG por intervalo. Genera los MILP de recursos y construye alternativas.
4. Por alternativa envía un estudio nativo, registra UUID y job_id y consulta progreso. No repite un POST incierto por una demora.
5. El worker abre **un contexto independiente** con las mismas energías iniciales, aplica consignas y avanza pasos secuenciales: SOC inicial → consigna → un intervalo → lectura de SOC/potencia observada. No hereda batería de otro candidato.
6. OpenDSS devuelve series eléctricas y **calcula confiabilidad antes de entregar el resultado completo**. En un año puede aplicar la sensibilidad de tasas configurada; en ventanas cortas conserva tasas base.
7. DERMS comprueba convergencia, huella, tiempos, límites eléctricos, SOC y restricciones temporales; calcula J y selecciona por escenario. No solicita después otro flujo para «hacer verdadera» la J.
8. Se guardan resultados SQL y estados/relaciones RDF. La interfaz los recupera y dibuja. Ollama recupera hechos de esas evidencias con alcance de corrida/candidato y produce una respuesta citada.

Por tanto, el orden propuesto «J y después solicitar SAIDI» no describe exactamente el código actual. Fuentes: `research_portfolio.py`, MOTOR/research —cálculo basal y cálculo final—, `D/backend/app/services/research_rag.py` y API `research.py`.

AWS aloja API/worker para ejecutar el motor remotamente y separar simulaciones concurrentes. La interfaz se comunica con DERMS local; este autentica por HTTPS con CloudFront. SQL/RDF y Ollama permanecen locales. Un trabajo conserva afinidad con su worker; no se demostró recuperación transparente de un contexto tras su caída. HTTPS del cliente a CloudFront no prueba cifrado de todos los saltos internos; la plantilla usa origen HTTP. La operación es sobre circuitos simulados.

### 7. Experimentos: qué demuestra cada uno

| Experimento / fecha real | Versiones y origen | Resultado verificable | Límite |
|---|---|---|---|
| Anual local, paquete del 3 dic. 2026 | Manifiesto `D/docs/publication/EVIDENCE_FOR_DIGEST/reproduction_manifest.json`: motor `8c9dfc6`, DERMS `50bea78`; ANUAL | Tres escenarios ×8.760 pasos convergentes | No fue AWS ni una optimización B0/B1/B2. |
| AWS24, 4 dic. | Imágenes motor `f55c582`, huella de modelo `75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69`; AWS24/source | 16 candidatos, 13 factibles, 3 rechazados; 624 intervalos completados | Modelo y tasas experimentales; no impacto causal en fallas reales. |
| Última interfaz, 4 dic., 03:14 Bogotá | UI que quedó en `0122047`; motor AWS; corrida `5675fcb6-7b51-4589-83fc-fad3371e6437` | SQL consultado: seis candidatos, cinco `FEASIBLE_OBSERVED`, uno `REJECTED`; dos pasos por candidato completado; ganador B0-all J=0,16472265572537043 | Dura una hora. Rechazado B0-overrated: cero pasos; no confundir validación de consigna con una trayectoria inestable simulada. |
| Ollama sobre AWS24, 4 dic. | `D/docs/cloud/evidence/ollama_aws_results.json`; llama3.2:latest local | 20 casos de contrato/alcance, 15 inferencias reales; evidencia SQL/RDF de esa corrida | No son 20 respuestas eléctricas validadas. Rechazos de alcance pueden ocurrir antes de inferir. UI comprobó además una cita de J del estudio nuevo. |

**Anual:** sin control, distribuido y centralizado son horarios prefijados, no MILP. Distribuido descarga area_a/area_b a 90/30 kW entre 17–20 h y carga a 50/20 kW antes de las 06 h. Centralizado usa 140/80 kW. OpenDSS limita la actuación por estado físico. Fuente: `M/scripts/run_research_evidence.py`.

| Caso anual | Sobrecarga cabecera | Máximo U | SAIDI / SAIFI con sensibilidad asumida |
|---|---:|---:|---|
| Sin despacho | 2.347 h | 1,238186 | 0,480910288949 / 0,158303429650 |
| Distribuido | 2.293 h | 1,231181 | 0,480910276489 / 0,158303425496 |
| Centralizado | 2.285 h | 1,231181 | 0,480910273207 / 0,158303424402 |

Se reducen 54 h (2,30%) y 62 h (2,64%) de sobrecarga, pero todos permanecen `VIOLATION_REMAINS`. Reducir duración no elimina el problema: siguen existiendo intervalos U>1. Las minúsculas diferencias de índices dependen de la sensibilidad supuesta; **no son una mejora científicamente calibrada**.

**AWS24:** mejor J B0=4,84796236051; B1=4,86960044592; B2=4,86936292459. No hay violaciones en los seleccionados bajo sus límites. Todos conservan SAIDI=0,480909147727 y SAIFI=0,158303049242: cambiar despacho no cambia índices si las tasas del modelo no cambian. Es una respuesta esperable, no prueba de que la batería no afecte corrientes.

**Clasificación final:** coherencia física comprobada en los ejemplos; integración y restricciones temporalmente experimentadas; envejecimiento térmico pendiente de datos; reducción representativa de fallas/SAIDI/SAIFI no demostrada. Ollama puede citar SOC, J e índices de una corrida; una cita acredita el dato y alcance, no una deducción causal o una recomendación eléctrica certificada. Preguntas compuestas pueden devolver solo parte de lo pedido: conviene preguntar por una magnitud cada vez.

## Nivel 3 · Manual de Windows 11

### 8. Arrancar sin crear otra plataforma

Usa **PowerShell 7 (`pwsh`)**, las dependencias ya instaladas y tu archivo privado `D/secrets/opendss.local.json`. No muestres su contenido. La guía actual no requiere Docker ni levantar un motor local.

**Estado de comprobación:** arranque/cierre con `cloud_ui.ps1`, conexión cloud, validación, estudio corto, consulta de comparación guardada, RDF, Ollama real y CSV fueron probados previamente el 4 de diciembre; UI contiene el registro. Aquí se verificaron sus scripts y evidencias, sin repetir esas acciones. Los ejemplos de nuevas condiciones son instrucciones para tu ensayo, no resultados ya ejecutados. Arrancar Ollama con `serve`, descargar PNG/JSON desde la última UI y destruir AWS **no se ejecutaron** en esta revisión.

**A. Comprobar antes de abrir otra copia:**

```powershell
Invoke-RestMethod https://d25wustiq9433y.cloudfront.net/health
Invoke-RestMethod http://127.0.0.1:11434/api/tags
Invoke-RestMethod http://127.0.0.1:8088/api/research/v1/connection
```

Acción → respuesta HTTP correcta, modelo `llama3.2:latest` instalado y modo `AWS_CLOUDFRONT` → servicios accesibles. Health solo demuestra acceso, no el modelo eléctrico correcto. Si falla AWS, no sustituyas por mocks; si falla 8088, inicia DERMS. Si ya responde y abre 5173, no inicies otra copia.

Si falta Ollama, comprueba instalación y modelos:

```powershell
$ollamaExe=Join-Path $env:LOCALAPPDATA 'Programs/Ollama/ollama.exe'
& $ollamaExe --version
& $ollamaExe list
# Solo si 11434 no responde, en otra terminal:
& $ollamaExe serve
```

Esperado previo: versión 0.40.19, modelo instalado. Si solo falla el comando corto `ollama`, usa la ruta completa. No ejecutes un segundo servidor si ya responde. Si falta el modelo, la explicación no está lista; las simulaciones no dependen de ella.

**B. Actualizar comprobación de AWS e iniciar DERMS, si está cerrado:**

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
./scripts/check_opendss_aws_readonly.ps1 -Output data/runtime/cloud_validation/aws_personal.json
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:DERMS_RESEARCH_REMOTE_ENABLED='true'
$env:DERMS_RESEARCH_REMOTE_ALLOWED_ORIGIN='https://d3lw5lkakhb772.cloudfront.net'
$env:DERMS_DEPLOYMENT_EVIDENCE='C:/Universidad/Monitoria/DT_OpenDSS_cloud/data/runtime/cloud_validation/aws_personal.json'
./scripts/cloud_ui.ps1 -Action Start -OutputDirectory data/runtime/cloud_validation/mi_revision_personal_01
```

Acción → comprobación AWS satisfactoria y mensaje `AWS_CLOUDFRONT UI http://127.0.0.1:5173` → backend 8088 y frontend 5173 iniciados sin worker local. El checker consulta infraestructura existente; no despliega. Si falla autenticación AWS, resuelve la sesión del perfil configurado; no ejecutes scripts de despliegue. Si aparecen puertos ocupados, usa la instancia existente o cierra únicamente tus procesos. Usa carpeta de salida **nueva** en cada arranque.

**C. Modelo correcto:** abre [la interfaz](http://127.0.0.1:5173/), elige IEEE13 de investigación y pulsa **1. Validar circuito** → «Circuito listo», 15 clientes y tres Storage → inventario nativo validado. Contrasta en detalles la huella del modelo con AWS24, y la revisión/digests con `M/docs/cloud/evidence/aws_readonly_acceptance.json` o `D/docs/cloud/evidence/aws_readonly_final.json`. Las imágenes observadas eran `f55c582`. No basta que diga IEEE13: el IEEE13 base no contiene necesariamente nuestras adiciones. Ante `DEPLOYMENT_UNVERIFIED`, actualiza evidencia reciente y reinicia DERMS con ella: la comprobación tiene vigencia de una hora. Ante `MISSING_MODEL_DATA`, lee activo/campo/unidad faltantes; no rellenes defaults a ciegas.

### 9. Ejecutar, cambiar condiciones y observar

| Acción concreta | Qué debería aparecer / significado | Si falla o quieres cambiar |
|---|---|---|
| Preparar: inicio `2025-01-01T00:00:00-05:00`, duración 1 h, intervalo 30 min, demanda 0,60, máxima 1,06; «Recursos disponibles · prueba inicial (B0)». Validar y ejecutar una vez. | Progreso, ID, candidatos y dos intervalos por propuesta completada. La corrida ya comprobada tuvo 5 factibles +1 rechazada. | Guarda ID y consulta antes de repetir. Una nueva ejecución no tiene por qué repetir los mismos tiempos de respuesta. |
| Para comparar, 24 h, 30 min y «Comparar los tres»; area_b 17–20; XFM1 crítico. | Curvas de los mejores B0/B1/B2; comparación equivalente de estados iniciales. | Si no hay factibles, observa motivos; no se inventa ganador. |
| Cambiar demanda, por ejemplo 0,65, o ventana, por ejemplo 18–19; crear otro estudio. | Una solicitud distinta y evidencia separada. | Ejemplos propuestos, no ejecutados aquí; mayor demanda puede violar límites. |
| Cambiar «Batería para comparar» y «Línea o transformador para comparar». | Mismas corridas, curvas de otro activo. | Esto cambia la visualización, no la potencia/capacidad/impedancia del modelo. |
| Cambiar batería restringida o equipo crítico en Preparar y ejecutar otra corrida. | Disponibilidad o prioridad diferentes. | Selección disponible tras validar. Para modificar físicamente capacidad, ampacidad o devanados necesitas otro modelo DSS validado; no existe un editor físico completo en esta pantalla. |
| «Conocimiento y explicación»: candidato B2-all → «Ver evidencia del grafo». | Tabla acotada a candidato, batería y ventana configurados; citas técnicas desplegables. | Una ventana sin registros no prueba ausencia de historia en otros intervalos. |
| Preguntar «Cita el objetivo operativo J y explica su unidad»; luego preguntar SAIDI por separado. | Texto legible con citas a esa corrida/candidato; modelo real si está disponible. | `NO_DATA` es válido ante datos ausentes. Revisa alcance y servicio Ollama; no aceptes números sin evidencia. |

**Limitación de fechas de la UI:** las horas de indisponibilidad se suman al inicio del estudio (`study.js`, construcción de eventos). Para reproducir «17–20 hora local», mantén inicio a medianoche como los ejemplos. Con otro inicio serían desplazamientos desde ese instante; no se ha corregido en este encargo de explicación.

Las **ocho gráficas** comparten tiempo simulado con fecha y zona. Superponen ganadores, no todos los candidatos. Energía [kWh] y SOC [%] muestran la misma reserva en dos unidades; potencia [kW] compara solicitada discontinua con observada continua; utilización [%] compara corriente o kVA con su capacidad; tensión [pu] muestra mínimo/máximo **de toda la red**; pérdidas [kW] son **de toda la red**; corriente [A] es la máxima del terminal de referencia del equipo; sobrecarga [h] es acumulada por equipo. Para transformador esa corriente es del primer devanado, no la de baja tensión. Cero horas de sobrecarga no demuestra envejecimiento nulo. Fuentes: UI y MOTOR/engine.

### 10. Guardar y cerrar

Pulsa **Descargar resumen CSV** → archivo `portfolio.csv` en descargas → resumen de candidatos/J/índices; en la prueba real tuvo seis filas. Guarda también ID y evidencia JSON. PNG exporta la gráfica de energía; descarga PNG/JSON de la última UI disponible pero no reprobada en ese ajuste. Para conservar SQL/RDF de una corrida, con backend activo:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
.venv/Scripts/python.exe -m scripts.export_cloud_run --run-id 27458866-681b-49d6-a5d6-84f9cef0840f --output data/runtime/cloud_validation/mi_exportacion_personal_01
```

Acción → carpeta nueva con JSON, CSV, `run_dataset.nq` y manifiesto de hashes → exportación por corrida. Si existe la carpeta, usa otro nombre; si falla HTTP, comprueba backend/ID. La exportación anterior de AWS24 conservó **95.830 quads en 17 grafos** (`D/docs/cloud/evidence/rdf_roundtrip.json`); quads y triples distintos no son el mismo conteo. La base completa sigue en `D/data/runtime/derms.sqlite`; el CSV no la reemplaza.

Espera a que termine el estudio, exporta y cierra **la carpeta de procesos que realmente iniciaste**:

```powershell
./scripts/cloud_ui.ps1 -Action Stop -OutputDirectory data/runtime/cloud_validation/mi_revision_personal_01
```

Acción → `LOCAL_UI_CLOSED` → conserva SQL/RDF, no toca AWS ni Ollama. Si usas la instancia dejada por la prueba de interfaz, su directorio es `data/runtime/cloud_validation/ui_friendly_20261204`, no el ejemplo nuevo. Si informa `RUNNING`, consulta/reconcilia el ID; no mates todos los Python. Cierra Ollama desde su aplicación de Windows; si tú ejecutaste `serve`, usa Ctrl+C en esa terminal. Este cierre específico de Ollama no fue probado aquí.

**AWS no se apaga al cerrar el navegador.** No hay en esta guía una pausa sin consecuencias de toda la plataforma. El script existente `M/scripts/destroy_cloud.ps1` hace **destrucción TOTAL**, incluidos stack principal y bootstrap; puede eliminar almacenamiento/modelos y secretos, no solo cómputo. Exportar SQL/RDF local no respalda automáticamente archivos persistidos en AWS. Revisa y copia antes los datos cloud que quieras conservar.

Solo como referencia de una acción destructiva que tú tendrías que decidir aparte, desde M: `./scripts/destroy_cloud.ps1 -Region us-east-2 -Profile opendss-deployer -ProjectName opendss-thesis`. **No ejecutado ni autorizado como parte de esta revisión.** Puede perderse información y quedar recursos residuales; hay que revisar la salida y los inventarios de eliminación. No equivale a «detener y reanudar» la simulación.

## Hoja rápida · 12 dudas para la reunión

1. **¿Qué funciona?** La cadena de decisiones, verificación física AWS, consulta de resultados e interpretación citada; con la red experimental descrita.
2. **¿Qué aporta el TKG?** Restricciones fechadas y trazabilidad. Cambia qué puede despacharse y conserva por qué; no calcula flujo.
3. **¿Qué demuestra AWS?** Integración remota autenticada con el motor desplegado. No demuestra por sí sola escalabilidad ni confiabilidad eléctrica real.
4. **¿Qué evidencia lo respalda?** JSON nativos, IDs/jobs, tiempos, huella, SQL/RDF y registro UI; sus rutas están en esta guía.
5. **¿Optimiza confiabilidad?** Optimiza operación orientada a reducir estrés y evalúa índices. No minimiza directamente SAIDI/SAIFI.
6. **¿Bajaron SAIDI/SAIFI?** No en AWS24. En el anual hay diferencias diminutas bajo sensibilidad supuesta; no una mejora calibrada demostrada.
7. **¿Son reales los datos?** El software se ejecutó realmente; la red es pública adaptada y muchos parámetros/perfiles son supuestos. No son mediciones de campo.
8. **¿Quién determina el SOC?** OpenDSS. La previsión del MILP puede diferir por auxiliares y límites físicos.
9. **¿Por qué B2 puede salir peor?** Debe respetar indisponibilidades; tiene menos libertad que B0. Cumplir restricciones también es un resultado útil.
10. **¿Qué falta para validar científicamente?** Modelo/datos originales, fallas/reparaciones y perfiles verificables, calibración de degradación y comparación reproducible con incertidumbre.
11. **¿Qué mejorar para una red real?** Datos por activo/cliente, protección y restauración, previsión nodal, acoplamiento operativo más informado por red, validación térmica y recuperación probada de workers.
12. **¿Cuál es la contribución principal?** Separar decisión y física, usar conocimiento temporal para restringir propuestas y conservar evidencia verificable de sus efectos; sin atribuir a una IA resultados eléctricos no calculados.

Referencias técnicas de apoyo comprobadas: [EPRI, operación del Storage](https://opendss.epri.com/Operation.html), [EPRI, propiedades y pérdidas](https://opendss.epri.com/Properties5.html), [DSS-Extensions, Storage](https://dss-extensions.org/dss-format/Storage.html). Describen estados, límites y pérdidas; los ejemplos numéricos de esta guía proceden de nuestros archivos, no de esas páginas. Para revisar ampliaciones históricas consulta `D/docs/final_user_review/INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md` y `ANEXO_VALIDACION_AWS.md`; sus fechas separan la validación local anterior de AWS.
