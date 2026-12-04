# Informe total del prototipo OpenDSS y DERMS–TKG

Revisión técnica para estudiar, ejecutar y cuestionar el prototipo. Corte: 3 de diciembre de 2026, Windows, hora de Bogotá. Es investigación sobre una red simulada; no opera infraestructura eléctrica real.

Rutas raíz: MOTOR = `C:/Universidad/Monitoria/DT_OpenDSS_cloud`; DERMS = `C:/Universidad/Maestria/DERMS_TKG_reliability`. MOTOR/ y DERMS/ se expanden con esas carpetas. El mapa adjunto incluye rutas absolutas, funciones, invocadores y endpoints. Un nombre de módulo no acredita por sí mismo una capacidad verificada.

## 1. Qué desarrollamos y qué significa que funcione

El objetivo es coordinar recursos distribuidos con información de red y restricciones temporales, someter decisiones a simulación eléctrica y conservar evidencia. OpenDSS calcula lo que realmente ocurre en el circuito simulado. DERMS utiliza esos resultados para planificar y comparar opciones. El grafo conserva identidad, conectividad y restricciones fechadas; no calcula corrientes. Ollama recupera hechos citados; no determina SOC ni controla equipos.

Antes coexistían ensayos energéticos, proxies de demanda y una integración limitada a una batería. El camino principal actual utiliza tres Storage nativos, valida transformadores y líneas, ejecuta carteras con contextos iniciales equivalentes y persiste estados RDF/SQL. Los caminos anteriores permanecen para compatibilidad, fuera del recorrido principal. No borramos historia para presentar un experimento nuevo como continuación del anterior.

| Subsistema | Estado | Qué se demostró | Qué no significa |
|---|---|---|---|
| Física y Storage | Verde, PASS local | Potencia, SOC y pérdidas nativas; varios recursos y pasos | No valida equipos de campo |
| Confiabilidad | Verde para cálculo, amarillo para interpretación | Índices por zona con parámetros explícitos | Las tasas asumidas no son calibración real |
| RDF y decisiones | Verde, PASS integración | Una restricción cambia planes antes de simular | Más restricciones no garantizan menor J |
| Ensayo anual | Amarillo, mitigación parcial | Menos horas sobrecargadas, todos los pasos convergentes | Convergencia no equivale a factibilidad |
| Ollama local | Verde con alcance limitado | Modelo instalado, evidencia SQL/RDF y citas válidas | No valida causalidad ni potencia eléctrica |
| Envejecimiento térmico real | Rojo, BLOCKED | Fórmulas verificadas con datos analíticos | Faltan temperaturas/modelo del alimentador |
| Cloud y recuperación estatal | Gris, NOT_RUN en esta revisión | Se conserva arquitectura de workers | No se verificó reanudación física tras caída |

Fuentes: DERMS/docs/validation/ollama_real_results.json; DERMS/data/runtime/review_checked/controlled_results.json; MOTOR/docs/research/evidence/annual_summary.json. Los 15 clientes de la demostración no son los 1396 del manuscrito.

## 2. Arquitectura y recorrido de una decisión

El API Manager recibe HTTP/WebSocket, autentica usuarios y mantiene afinidad sesión–worker. Una sesión identifica el circuito y su contexto; no es el mismo ID que un trabajo o una cartera. El worker es otro proceso que posee el contexto AltDSS. NewContext() separa objetos y estados de circuitos independientes. Los pasos de un QSTS son secuenciales porque SOC, controles y reloj dependen de lo anterior.

OpenDSSContextEngine carga el modelo, aplica propiedades permitidas, resuelve y lee objetos nativos. ResearchJobs ejecuta escenarios en segundo plano con contexto independiente. Admite como máximo dos estudios simultáneos por worker; no es un broker durable ni una cola distribuida de recuperación. El registro de trabajos está en memoria; las series comprimidas se guardan en SQLite por job. Otras sesiones pueden usar la API mientras un estudio avanza.

El backend FastAPI de DERMS consume inventario/estado, construye RDF, consulta restricciones por instante y ejecuta el MILP energético. Genera carteras y solicita su simulación al motor. Después revisa convergencia, tensión, ratings, SOC y disponibilidad, calcula J sobre lecturas nativas y selecciona candidatos válidos. Persiste solicitud, journal, lecturas y decisiones. Vite dibuja los resultados y muestra procedencia.

```mermaid
flowchart TD
  A[DSS y perfil con procedencia] --> B[API Manager autenticado]
  B --> C[Worker con contexto AltDSS independiente]
  C --> D[Potencias, tensiones, SOC y confiabilidad nativa]
  D --> E[SQL y dataset RDF persistente]
  E --> F[SPARQL de restricciones temporales]
  F --> G[MILP energético y carteras por recursos]
  G --> H[Consignas tipadas por Storage]
  H --> C
  D --> I[Factibilidad y J operativa]
  I --> E
  E --> J[Interfaz y hechos citados por Ollama]
```

El laboratorio integrado usa worker 19100, API Manager 19101 y DERMS/UI 19102 en loopback. La ruta normal añade backend habitual 8088 y Vite 5173 con la misma API nativa autenticada y base experimental explícita. Ollama es el servicio existente en 11434. Estos puertos no son duración simulada de los pasos.

La arquitectura AWS histórica contempla CloudFront, ALB, ECS/Fargate, descubrimiento de workers y almacenamiento compartido de modelos. No ejecutamos cambios ni pruebas AWS nuevas. El API Manager sigue single replica porque sesiones y sockets permanecen en memoria. Varios workers no proporcionan por sí solos failover de una batería en mitad de su trayectoria.

## 3. Código, contratos y componentes heredados

El inventario detallado está en MAPA_CODIGO_Y_ENDPOINTS.md. Se obtiene de fuentes, importaciones, funciones y rutas reales, no de una arquitectura propuesta.

| Módulo | Entrada y salida | Invocador y propósito |
|---|---|---|
| MOTOR/packages/simulation_core/engine.py | DSS/configuración a snapshot/paso | Worker; interfaz única a la física |
| MOTOR/packages/simulation_core/reliability.py | Propiedades/zonas a índices/faltantes | Engine/research; DoReliabilityCalc y restauración de overrides |
| MOTOR/packages/simulation_core/research.py | Query/StudySpec a jobs/series/resumen | Executor; escenarios independientes y exposición |
| MOTOR/packages/simulation_core/research_stress.py | Utilización/hot-spot a incremento/FEQ | Research; ecuaciones, calendario y unidades |
| MOTOR/packages/contracts/research.py | JSON a objetos validados | Pydantic; fechas, límites, UUID y planes |
| MOTOR/services/api_manager/api/routes/interactive.py | HTTP a comandos tipados | Autorización y traducción de errores |
| MOTOR/services/api_manager/execution/remote_executor.py | RPC al worker | Pool; distingue rechazo confirmado de contexto perdido |
| MOTOR/services/simulation_worker/executor.py | Comando/sesión a resultado | Contexto físico y ResearchJobs |
| DERMS/backend/app/services/dispatcher.py | Perfil/escenario/contexto a plan | MILP; energía prevista, sin flujo de carga |
| DERMS/backend/app/services/research_portfolio.py | Request/inventario a decisión | RDF, grupos, simulación, filtro y J |
| DERMS/backend/app/services/reliability_objective.py | Valores/pesos/referencias a J | Score normalizado, excluye SAIDI/SAIFI |
| DERMS/backend/app/services/research_rag.py | Corrida/candidato/activo/tiempo a hechos | SQL/SPARQL con ámbito verificable |
| DERMS/backend/app/integrations/ollama_http.py | Hechos/pregunta a citas | JSON, validación y fallback |
| DERMS/backend/app/persistence/sqlite_store.py | Solicitudes/resultados/quads | Persistencia transaccional sin borrar historia |
| DERMS/frontend/src/pages/study.js | Formulario/API a visualización | Red, curvas, exportación y explicación |

reliability_search y reliability_runner siguen usados por endpoints anteriores y pruebas de una batería. Sus nombres no implican optimización de SAIDI/SAIFI: la selección es operativa. operational_tkg sigue llamado por esos recorridos. Son LEGACY_COMPATIBLE frente al flujo multirrecurso, no archivos muertos.

builtin_proxy convierte decisiones agregadas en multiplicadores de demanda en el camino antiguo de coupled_runner; no representa una batería eléctrica validada. coupled_runner permanece referenciado por api/coupled y tests. custom_dss de DERMS genera ZIP de experimentos anteriores; el homónimo de MOTOR valida importaciones y es USADO por la frontera de seguridad. objective_registry participa en el MILP energético y comparaciones: es USADO. No se eliminan dependencias porque no aparezcan en el formulario principal.

La revisión encontró un defecto comprobado: un conflicto confirmado por el worker llegaba como 503. Se corrigió context_conflict para propagar InteractiveConflict y devolver 409. La regresión cubre modo local y pool HTTP y se repitió por procesos separados. Un conflicto no autoriza a preparar otro worker ni repetir una descarga.

Las rutas nativas están bajo /simulations/{session_id}/research/v1. GET capabilities, model/preflight y storage/state no avanzan energía. POST reliability/scenarios devuelve 202/job_id; scenario-status consulta progreso; asset-series pagina por after_step/limit; stress/annual conserva método/exposición. UUID repetido con igual contenido devuelve el mismo trabajo; igual UUID con contenido distinto recibe 409. Viewer puede leer si es miembro, pero no iniciar/cancelar. Credenciales del worker nunca llegan al navegador.

DERMS expone POST /api/research/v1/portfolios, GET por run_id, evidence y explain. La explicación acepta pregunta acotada/filtros; no recibe DSS ni convierte texto del LLM en planes. Errores relevantes: 401 sin autenticación, 403 sin permiso, 409 conflicto, 422 petición inválida y 503 contexto no confirmado. El journal conserva evidencia para reconciliar incertidumbre.

## 4. Modelo de red, datos y trazabilidad

El caso es un overlay versionado de IEEE13 público previamente provisionado. Master.dss referencia el original con Redirect y agrega parámetros experimentales. No editamos fuentes originales. annual_profile.csv tiene 8760 marcas horarias de 2025 con UTC-05 fijo; combina variación estacional y diaria analíticas. No es una serie medida ni repetición de un día medido.

Hay 15 cargas/clientes experimentales, 12 líneas y tres transformadores habilitados, una zona EnergyMeter y un fusible de investigación. Tres reguladores monofásicos originales se sustituyen solo en el overlay por un equivalente trifásico explícitamente asumido, para admitir una zona radial. No es IEEE13 inalterado. Preflight y Master.dss son la referencia exacta.

Storage en 675, 634 y 671: 300 kW/2000 kWh, 100 kW/700 kWh y 500 kW/4000 kWh. Comienzan al 60%: 1200, 420 y 2400 kWh. Reserva 20%, eficiencias 95% y pérdidas en reposo 0.5% del kW nominal son explícitos. Son asignaciones de investigación. La cabecera usa 450 A; otras ampacidades 650/400 A son también supuestos, no datos certificados del alimentador público.

Del manuscrito proceden metodología, bandas y tasas de referencia. Aquí se usan 0.1 fallas/milla/año en líneas y 0.001 fallas/equipo/año en transformadores como ASSUMED. Repair=3 h/5 h no se dedujo de CAIDI EIA: una estadística de interrupciones no identifica reparación por activo. Se exigen FaultRate, Repair, pctPerm y clientes explícitos; defaults no se certifican como datos del feeder.

Se releyó el DOCX de Montenegro, Belchandan, Kerestes y Ramos, publicación no confirmada, SHA256 478fc3fcd4d35ce66163d88469d3c3a9f64281759212345cc2352478cb87ccf3. Sus tablas/figuras no sustituyen archivos originales. No reproducimos TYN_201, 1396 clientes, 608 BESS de 13 kWh ni el BESS 6 MW/18 MWh a 1.56 km. Sus índices son referencias ajenas, no fixtures de salida.

MOTOR/data/research/ieee13/manifest.json registra fuentes, supuestos y hashes de Master/perfil. El fingerprint cubre definiciones compiladas de objetos seleccionados: no prueba certificación de toda dependencia externa o parámetro heredado. Un hash identifica bytes cubiertos, no verifica ampacidad. Git conserva bytes de datos para evitar variación por CRLF. Al redistribuir ejemplos hay que conservar avisos/licencias upstream; el DOCX original no se redistribuye.

En RDF el activo se identifica con fingerprint/nombre DSS normalizado. Cada corrida tiene grafo de conocimiento y grafos por candidato, con estados por paso. No se inventa un enlace CIM. El CIM histórico de otro recorrido no acredita correspondencia con el overlay.

Eventos: validFrom/validTo, disponibilidad, límites opcionales y recordedAt. La consulta aplica validFrom <= instante < validTo. recordedAt registra incorporación; research no implementa aún una consulta completa de qué sabía el sistema en una fecha de registro anterior. El módulo temporal antiguo tiene otra API con known_at. Hay estados históricos persistentes, no una base bitemporal industrial completa.

SQLite guarda JSON/journals en reliability_searches y quads en rdf_quads. dataset() reconstruye RDFLib Dataset para SPARQL; no es un servidor distribuido. last_good_run pertenece al camino histórico de corridas confirmadas; las carteras research no lo reemplazan. Por eso el encabezado puede mostrar «ninguna» aunque un estudio research sea consultable por ID.

## 5. Teoría eléctrica y confiabilidad

Un circuito trifásico puede estar desequilibrado: cada fase tiene corriente, tensión y potencia diferentes. OpenDSS resuelve la red nodal a partir de elementos y cargas. Conceptualmente, YV=I(V): la matriz de admitancias representa la red y la corriente de una carga de potencia puede depender de tensión. La solución iterativa obtiene tensiones compatibles y corrientes de ramas. DERMS no implementa esa matriz ni un segundo flujo de carga.

Por fase S=V·conj(I)=P+jQ. P en kW es activa; Q en kvar es reactiva; |S| se expresa en kVA. Potencia suministrada y generación se reparten entre cargas, batería y pérdidas. Las pérdidas resistivas se relacionan con I²R, pero aquí se leen pérdidas nativas, incluidas las del transformador. No se sustituye al motor por una fórmula balanceada aplicada a todas las fases.

V es voltio, A amperio, kV mil voltios, kW mil vatios y kWh energía. 40 kW durante 0.5 h representan 20 kWh en el terminal, antes de pérdidas internas. pu es razón respecto a una base: 1.06 pu significa 106% de la tensión base correspondiente. La base fase-neutro no es directamente el nominal línea-línea. No se debe dividir arbitrariamente una tensión de fase por 4.16 kV.

LoadMult escala cargas. No crea inyección localizada, capacidad energética o reserva: no representa un Storage físico. Usarlo para construir demanda temporal es legítimo si se registra el perfil; usarlo como evidencia de descarga de batería no lo es.

### 5.1 Ratings, utilización y exposición

En líneas se leen corrientes de fase del terminal de referencia y se calcula U_line=max(I_fases)/NormAmps; también se exportan ambos terminales. Si falta rating explícito no hay denominador verificable. Comparar todos los extremos o usar ratings de emergencia exigiría otro criterio documentado. La factibilidad actual utiliza el rating normal, sin curva de tolerancia térmica.

En transformadores se recorren devanados/conexiones/kV/kVA. Se suma |S_fase| en cada devanado, se divide por su kVA nominal y se toma el máximo entre devanados. En desequilibrio suma(|S_fase|) no necesariamente coincide con |suma(S_fase)|. Recalcular utilización con P/Q agregados produciría otro indicador. Las corrientes de alta/baja cambian con la relación de transformación; no se comparan contra el mismo límite de amperios.

Sobrecarga significa U>1. H=sum 1[U_t>1]·Delta_t. Con resolución 30 min cada intervalo sobrecargado aporta 0.5 h. La severidad puede resumirse como sum(max(0,U−1)²·Delta_t) en pu²·h, con o sin peso de criticidad. Es exposición de utilización, no temperatura medida ni daño observado. Si U sigue por encima de uno, una reducción sigue siendo mitigación parcial.

Los límites diarios 0.95–1.06 pu son elección explícita del ensayo, no certificación normativa. Con 1.05 pu una solución previamente aceptada puede dejar de serlo. Toda comparación debe conservar límites, fuentes y horizonte.

### 5.2 Zonas, protecciones y tasas

EnergyMeter define zona de evaluación. Se revisan radialidad, clientes, cobertura de ramas, zonas vacías y solapamientos. Una agregación solo es válida con zonas disjuntas y ponderación por clientes. Un circuito puede resolver flujos y aun así no admitir confiabilidad nativa bajo estas reglas si tiene lazos o cobertura incompleta.

FaultRate de línea es por unidad de longitud y año; en transformador, por equipo y año. Una línea en ft requiere 0.1/5280=0.0000189393939394 fallas/ft/año. Repair está en horas y pctPerm es porcentaje de fallas permanentes. En este caso pctPerm=100 y assume_restoration=false. No se modela una estrategia real de restauración automática de un reconectador ausente del caso.

SAIFI es frecuencia media anual de interrupciones por cliente. Conceptualmente, para evento i con tasa lambda_i que afecta N_i clientes: SAIFI=sum(lambda_i N_i)/N_total. SAIDI agrega duración: sum(lambda_i r_i N_i)/N_total, h/cliente/año. Estas expresiones explican unidades; el programa no suma ingenuamente ramas. DoReliabilityCalc usa zona, topología, protecciones y parámetros. Se leen índices nativos y se restauran tasas aplicadas como overrides.

Una lectura QSTS a las 17:30 no mide «SAIDI de ese instante». Los índices retornados son estimaciones anuales del modelo. Descargar una batería puede disminuir corriente sin cambiar tasas explícitas; los índices entonces pueden permanecer iguales. Cambiar tasas no calibradas solo demuestra sensibilidad matemática.

### 5.3 Ecuaciones de envejecimiento y sus límites

Ecuaciones verificadas en el manuscrito y reflejadas en research_stress.py:

```text
FAA(THS) = exp(15000/383.15 - 15000/(THS + 273.15))
FEQ = sum(FAA_i * t_i) / H_anual
lambda_T,nueva = lambda_T,base * FEQ_nuevo / FEQ_base
lambda_L,nueva = lambda_L,base + sum(delta_lambda_banda * h_banda) / H_anual
```

THS está en °C; el exponente es adimensional y FAA(110 °C)=1. FEQ pondera horas; el manuscrito usa 8760. Admitir 8784 para un año bisiesto es adaptación explícita del software. Se exige FEQ de referencia positivo. No se inventa hot-spot multiplicando utilización por una constante.

Tabla I ofrece rangos: 10–30% sobre rating, 1e-7 a 5e-6; 30–50%, 1e-5 a 5e-5; más de 50%, 1e-4 a 5e-4 «o mayor». No publica coeficiente 0–10%. La tabla dice «por hora» mientras la ecuación pondera h/año: la interpretación dimensional requiere aclaración. Por defecto NOT_CALIBRATED. La sensibilidad EQ4_ANNUAL_RATE_ASSUMPTION interpreta coeficientes como tasas anuales equivalentes por milla y convierte a la unidad nativa. slight_upper_bound para 0–10% es un supuesto conservador, no dato publicado.

Sin hot-spot y referencia con método/fuente se conserva tasa base y THERMAL_AGEING_NOT_EVALUATED. IEEE C57.91 es soporte metodológico, pero consultar metadatos o programar FAA no valida un modelo térmico. Una ventana de 24 h no se extrapola para inventar FEQ anual. Los tres estudios anuales sí cubren calendario completo, aunque perfil y coeficientes sean experimentales.

## 6. Storage físico y control temporal

kWRated limita potencia; kWhRated es capacidad energética. SOC_%=100·SOC_kWh/kWhRated. La reserva se calcula sobre capacidad nominal, no sobre energía inicial: en area_b, 20% de 700=140 kWh. El inversor kVA limita combinaciones P/Q. StorageController/InvControl habilitados se rechazan cuando no hay coordinación; no se desactivan silenciosamente.

DERMS usa battery_kw positivo para cargar; el motor kW positivo para descargar: P_motor=−P_DERMS. Solicitada es intención; aplicada refleja propiedad/estado nativo y observada viene del terminal. En reposo, una consigna cero puede dar potencia negativa por pérdidas. No debe describirse como carga fallida sin mirar estado y pérdidas.

SolveSnap confirma un punto eléctrico sin integrar energía. El paso temporal avanza exactamente un intervalo y lee SOC antes/después. Resolver varias veces sin distinguir integración podría descargar dos veces; las pruebas temporales protegen esta frontera. Cada candidato reconstruye su contexto: no hereda SOC final de un competidor.

Ejemplo real: B0-all, paso 36, 17:30–18:00 local, Storage.area_b. E_antes=398.9999988601 kWh, P_observada=40.0000000004 kW, eficiencia=0.95, pérdidas nominales=0.5% de 100 kW=0.5 kW. Para este estado Discharging/configuración, el balance manual es E_después=398.9999988601−0.5·(40.0000000004+0.5)/0.95=377.6842093862 kWh, coincidente con OpenDSS. Es auditoría del ensayo, no una sustitución universal del modelo o de su curva de inversor.

En B2-all, mismo paso, area_b está Idling por indisponibilidad: consigna=0, observada≈−0.5 kW y E_antes=E_después=292.4210210608 kWh. En ese estado el consumo de reposo se alimenta de la red; descontarlo otra vez del SOC sería incorrecto. Fuente B0: DERMS/data/runtime/review_checked/manual_checks/manual_electrical.json; B2: controlled_results.json, candidates[B2-all].steps[35].storage.

PV interviene en la física y se observa en steps[].pv. DERMS no lo recorta en este flujo; cargas flexibles tampoco están actuadas. La capacidad genérica del MILP para curtail/flex no demuestra una acción nativa de esos dispositivos.

## 7. Qué optimiza el MILP y cómo interviene el TKG

Este MILP no es flujo óptimo de potencia del alimentador. Para cada recurso usa un perfil energético supuesto, con carga constante ligada al kW nominal del recurso y tarifa de ensayo según reloj local. Todavía no usa previsión calibrada por cliente ni sensibilidades nodales. Genera planes reproducibles; OpenDSS decide después si son eléctricamente aceptables.

Variables por intervalo: carga c, descarga d, importación/exportación, recorte PV, energía prevista e y carga flexible; binarias de modo de batería/red y activación flexible. En research PV del plan es cero y se requieren cero slots flexibles. Las capacidades genéricas siguen en ensayos anteriores sin implicar actuadores nuevos.

```text
E_plan,t = E_plan,t-1 + eta_c*c_t*Delta_t - d_t*Delta_t/eta_d
0 <= c_t <= P_c,max*u_t
0 <= d_t <= P_d,max*(1-u_t)
E_min,t <= E_plan,t <= E_max
P_import - P_export = carga + flex + carga_bat - descarga_bat - PV + recorte
```

El objetivo energético combina compra/venta, throughput y términos opcionales de pico/recorte. Research usa peso energía=1, batería=0.01, pico/curtail=0. La política experimental limita carga a 30% y descarga a 40% del kW nominal. La energía terminal prevista debe ser al menos 70% de la inicial. Ese 70% es restricción PLANNED; el filtro físico actual comprueba reserva/capacidad nativas, pero no constituye validación adicional de aquella meta terminal. No confundirla con reserva de 20% de capacidad.

SPARQL se ejecuta antes de optimize(). UNAVAILABLE pone a cero límites de potencia previstos en su vigencia; maxKW limita potencia y minSOC eleva reserva. Ante eventos solapados cualquier indisponibilidad domina, se toma mínima potencia y máxima reserva. El usuario aporta esas condiciones: guardarlas en RDF no las transforma en mediciones de campo.

Identidad y enlaces busFrom/busTo proceden del motor. downstream_resources recorre conectividad desde el bus de salida del activo crítico. No calcula sensibilidad de tensión/corriente ni distancia geográfica. Criticidad es un peso configurable, 10 para el activo escogido y 1 para otros por defecto, ASSUMED_USER_WEIGHT. No se infiere automáticamente criticidad socioeconómica ni correspondencia CIM.

Grupos: idle, all, downstream, individuales y overrated. B0 no impone restricciones semánticas. B1 bloquea Storage.central. B2 añade indisponibilidad de Storage.area_b entre 17–20 h. Comparten caso, demanda, fecha y energía inicial; tienen decisiones admisibles distintas. La búsqueda finita/deduplicada selecciona menor J entre válidos: no recorre todos los horarios ni demuestra óptimo global.

J=sum_k w_k X_k/R_k. X: sobreexceso ponderado pu²·h, utilización crítica pu²·h, tensión fuera de banda pu²·h, throughput AC kWh, pérdidas kWh y costo supuesto AUD. Pesos overload/utilization/voltage/throughput/losses/cost: 100,1,100,0.01,0.01,0. Referencias: 1,24,1,1000,1000,1000, con las unidades correspondientes. Dividir por referencias produce J adimensional. Son elecciones del ensayo, no escalas universales.

Si un candidato es plenamente factible, overload y voltage valen cero: el filtro ya eliminó violaciones. Utilización crítica diferencia estrés relativo dentro de límites; throughput/pérdidas son secundarios. Costo tiene peso cero aunque se exporte. SAIDI/SAIFI no son claves permitidas. Si nadie pasa: NO_FEASIBLE_CANDIDATE, no «el menos malo» rebautizado como factible.

Recomputación B0-all. Fuente: controlled_results.json, candidates[B0-all].assessment. Componentes con overload/voltage cero y costo peso cero:

```text
J_util = 115.8368470048207 / 24
       = 4.826535291867529
J_bat  = 0.01 * 1276.144619759691 / 1000
       = 0.012761446197597
J_loss = 0.01 * 866.5623939723432 / 1000
       = 0.008665623939723
J_total = 4.847962362004849
```

Esta suma audita el score sin reimplementar física.

## 8. Qué hace realmente Ollama

Se detectó el ejecutable en LOCALAPPDATA/Programs/Ollama/ollama.exe: versión 0.40.19, llama3.2:latest, 3.2B Q4_K_M. No se descargó otro modelo ni se inició segundo servicio. La ausencia inicial en PATH era propia de la terminal heredada, no falta de instalación.

RAG lee reliability_searches en SQL y grafos RDF si se solicita activo/ventana. Cada hecho contiene ID, valor, unidad, corrida, candidato, fuente, modelo y, cuando corresponde, instante/horizonte anual. Disponibilidad es ASSUMED; SOC/potencia nativos son SIMULATED; J es DERIVED. NO_DATA es ausencia. Un activo inexistente ya no recibe índices generales ajenos.

El modelo recibe hasta 16 hechos y esquema JSON que solo admite claim_ids. El backend valida ámbito/lista permitida, elimina duplicados y renderiza valores originales. No acepta números inventados, texto como telemetría ni citas de otro candidato. El ámbito se valida antes de inferencia. Se registra /api/chat, modelo, eval_count y duración, sin prompts completos o credenciales.

Se aprobaron 20 casos: 15 con inferencia real y cinco de ausencia/rechazo preventivo/fallback. Ejemplos: disponibilidad UNAVAILABLE y SOC=292.4210210608 kWh de area_b a las 17:30; consigna=0 y observada≈−0.5 kW; SAIDI=0.4809091477272729 h/cliente/año y SAIFI=0.15830304924242428 interrupciones/cliente/año. IDs/latencias: DERMS/docs/validation/ollama_real_results.json, corrida 8de8ad67-d1ec-47b7-93fb-56567ec2504f.

Una pregunta compuesta puede omitir métricas: ocurrió con J más índices y disponibilidad más SOC. Se verificó cada dato con preguntas atómicas. El diseño prioriza hechos citables, pero no asegura cobertura semántica de toda pregunta. Sin servicio/modelo se conserva fallback; la desconexión se ensayó con un puerto loopback sin servicio, sin matar Ollama. Las propuestas de pesos son PROPOSAL_REQUIRES_APPROVAL y no se aplican automáticamente.

## 9. Resultados separados por experimento

### 9.1 Estudio anual histórico verificable

Fuentes: MOTOR/docs/research/evidence/annual_summary.json y DERMS/docs/publication/EVIDENCE_FOR_DIGEST/canonical_annual_results.json. Tres escenarios de 8760 intervalos horarios, 26280 convergentes, perfil analítico. En esta revisión no se reejecutaron tres años completos porque se verificaron los artefactos equivalentes y su identidad. No se presentan como mediciones nuevas.

| Escenario anual | Cabecera sobrecargada h | Máxima U cabecera | SAIDI h/cliente/año | SAIFI interrupciones/cliente/año |
|---|---|---|---|---|
| Sin despacho | 2347 | 1.238185769 | 0.480910288949 | 0.158303429650 |
| Distribuidos | 2293 | 1.231181318 | 0.480910276489 | 0.158303425496 |
| Centralizado | 2285 | 1.231181415 | 0.480910273207 | 0.158303424402 |

Reducciones: 54/2347*100=2.300809544% y 62/2347*100=2.641670217%. Son 54/62 h de alivio, no eliminación. Todos siguen VIOLATION_REMAINS. Las pequeñas diferencias de índices son sensibilidad ASSUMED_EQ4, no beneficio calibrado. La zona base sin ajuste tiene SAIDI=0.4809091477272729 y SAIFI=0.15830304924242428. No comparar esas diferencias con otra red ni con Tabla II del original.

Tiempos históricos: 30.732/35.512/33.079 s de pared; CPU de proceso 30.203/34.875/32.500 s; RSS pico de proceso 126.734/237.094/247.301 MiB. Campos wall_seconds, process_cpu_seconds y peak_process_rss_mb. No son garantías de tiempo real ni consumo aislado por job cuando existe concurrencia.

### 9.2 Comparación diaria y revisión HTTP

16 candidatos canónicos: B0 cinco factibles/uno rechazado; B1 cuatro/uno; B2 cuatro/uno. Trece completados de 48 pasos/30 min, 624 intervalos. Tres overrated se rechazan por superar kWRated. Mejores: B0-all=4.847962362004849, B1-all=4.869600447629475 y B2-all=4.869362926184498. Se reprodujeron en la interfaz normal, corrida 106d9358-ce70-494e-ac7b-4dbe419eccf7; la respuesta observada registró 15.621 s.

Índices base iguales entre controles: las tasas no cambian. El efecto del grafo es la restricción y operación, no reducción demostrada de SAIDI. A las 17:30 B0 descarga area_b a 40 kW; B2 la mantiene Idling. Corriente máxima de cabecera: 269.7239367 A frente a 302.4170217 A. Transformador xfm1: 0.53639072 frente a 0.60092757 pu. Retirar un recurso útil puede aumentar esfuerzo; no es ventaja eléctrica automática del TKG.

El manual ejecutó además dos pasos de una hora total con +10/−10 kW para comprobar contrato, idempotencia y aislamiento. No sustituye 24 h ni un año. Con demanda 1.2 se obtuvo NO_FEASIBLE_CANDIDATE; quitar el evento temporal cambió planes. Fuentes: DERMS/data/runtime/review_checked/manual_checks/native_series.json, no_feasible.json y window_changed.json. commands_log.json confirma 17 operaciones/comprobaciones sin secretos.

### 9.3 Auditoría aritmética

Línea: max(259.0379269,181.1508157,269.7239367)/450=0.5993865261 pu. Transformador: max(268.1953608/500,265.2530948/500)=0.5363907216 pu. El balance SOC del apartado 6 y J del apartado 7 coinciden con JSON dentro de tolerancias. Son comprobaciones aritméticas sobre lecturas nativas, no otro motor eléctrico.

## 10. Límites y decisiones pendientes

| Estado | Límite | Efecto y siguiente verificación |
|---|---|---|
| BLOCKED | Faltan TYN_201 exacto, perfiles y posiciones originales | Importar revisión/licencia/hash antes de reproducir el artículo |
| BLOCKED | Hot-spot y calibración ausentes | No afirmar envejecimiento real ni mejora calibrada |
| FAIL anual físico | Persisten sobrecargas/tensiones fuera de límite | Reportar mitigación parcial; revisar dimensionamiento con datos defendibles |
| DEFERRED | Forecast, criticidad y tarifa asumidos | Sustituir por previsión y criticidad justificadas |
| DEFERRED | Meta terminal solo planificada | Si se exige físicamente, agregar chequeo nativo y revalidar |
| DEFERRED | Fingerprint no certifica toda dependencia | Registrar cierre completo de fuentes y valores |
| DEFERRED | RDFLib reconstruye dataset en memoria | Medir consultas con más estados; no inferir escalabilidad |
| NOT_RUN | AWS, Docker build, multi-host | Revisar por separado; sin despliegue autorizado |
| NOT_RUN | Resume exacto tras caída | Reconciliación/reinicio, sin replay ciego |
| NOT_ACTUATED | PV/flex y maniobras en optimizador principal | No atribuirles consignas; Storage sí actuado |
| FAIL histórico lint | Ruff global conserva deuda anterior | Ver conteo final, sin ocultar reglas ni editar ejemplos originales |
| NOT_CONFIRMED | Descarga CSV del navegador | El automatizador no confirmó el archivo; exportación por archivo/API disponible |

HTTP 200 no elimina estos límites. COMPLETED significa fin del trabajo; FEASIBLE_OBSERVED exige el filtro definido. SIMULATED no es medido, ASSUMED no es publicado y NOT_EVALUATED no es cero.

## 11. Verificación, concurrencia e integridad

Entornos observados: Python 3.12.16, AltDSS-Python 0.2.4 y DSS C-API 0.14.5/OpenDSS SVN 3723. Ollama 0.40.19 y llama3.2:latest se consultaron directamente. Regresión final: 111 pruebas del motor, 66 de DERMS y 2 JavaScript aprobadas; sin skips. Ruff DERMS y cambios del motor, Biome (26 archivos) y Vite aprobados. Ruff global del motor conserva 121 incidencias históricas; el bundle de Vite avisa >500 kB. JUnit, logs y matriz acompañan la entrega. No confundir un mock de error con inferencia del modelo instalado.

El laboratorio tiene procesos separados y JWT/Bearer activos. Las credenciales efímeras permanecen en un archivo local ignorado para consultas explícitas, no en informes/frontend. Se comprueban puertos libres. El backend 8088/Vite 5173 usa base experimental explícita, sin sustituir data/runtime/derms.sqlite ni secretos existentes.

Se corrigieron problemas comprobados de ámbito de evidencia y traducción RPC: activo inexistente sin datos ajenos, rechazo de otras corridas/candidatos/ventanas y conservación de 409. Las pruebas negativas y repetición HTTP distinguen reparación de documentación. Checkpoints guardan evidencia, no estado nativo restaurable. La sesión y registro de jobs siguen en memoria; hay que exportar antes de eliminar volúmenes.

Inicio de esta revisión: MOTOR 8c9dfc6 y DERMS a4a1178. El registro final adjunto identifica revisiones de cierre. Se preservan D1/D2/D3 y canónicos. Rollback con commits de reversión revisados, nunca reset/clean/stash ni borrar SQLite. Revertir código no debe eliminar evidencias.

## 12. Qué debes observar y por qué

Selecciona IEEE13 research y Validar e inventariar. Espera READY, 15 clientes, tres Storage, Fuse.research_head y zona research. Confirma presencia de datos requeridos, no veracidad de campo. Examina rating/fingerprint antes de modificar condiciones.

Ejecuta 24 h/30 min, conserva run_id y compara B0/B1/B2. Comprueba estados iniciales iguales y un overrated rechazado. Ejes deben tener fecha ISO/zona, no solo índices. Mira kWh y porcentaje juntos; reconoce consumo de reposo con consigna cero.

Selecciona transformador y línea, revisa A/kVA y utilización con denominadores correctos. El color del grafo es presentación, no cálculo. overload_hours es acumulado; no mezclar la duración diaria con 2347 h anuales.

Consulta TKG de area_b durante indisponibilidad. La restricción debe citar RDF y el SOC un estado del motor. Pide una métrica por vez a Ollama para verificar cobertura. Exige CITED_CLAIMS_ONLY, /api/chat e IDs del run/candidato; una narración convincente sin evidencia no valida nada.

Modifica demanda, ventana o criticidad, crea UUID nuevo y compara entradas antes de interpretar J. Cambiar el problema no demuestra mejora causal del algoritmo. La guía contiene comandos, diagnóstico y checklist para registrar lo observado personalmente.

## Glosario pedagógico

| Término | Significado práctico |
|---|---|
| DER | Recurso energético distribuido coordinable |
| DERMS | Coordinador que propone y compara consignas de DER |
| BESS | Batería, inversor y sistema de almacenamiento |
| SOC | Energía almacenada kWh o porcentaje de capacidad |
| QSTS | Flujos cuasiestáticos cronológicos con estado temporal |
| OpenDSS | Motor de circuito y confiabilidad nativa |
| AltDSS | Interfaz/contextos DSS-Extensions empleados |
| CIM | Modelo común de información; no se infiere desde nombres DSS |
| RDF | Triples sujeto/predicado/objeto con identidades y tipos |
| SPARQL | Lenguaje para consultar estados/relaciones del grafo |
| KG/TKG | Conocimiento y conocimiento con vigencia temporal |
| MILP | Optimización lineal con variables continuas y binarias/enteras |
| SAIDI | Duración media anual h/cliente/año |
| SAIFI | Frecuencia media anual interrupciones/cliente/año |
| pu | Magnitud dividida por su base |
| FaultRate | Tasa por longitud/año o por equipo/año |
| Hot-spot | Temperatura local crítica, requiere método/medición |
| FAA | Aceleración relativa de envejecimiento |
| FEQ | Aceleración equivalente ponderada por horas |
| EnergyMeter | Zona nativa de ramas/clientes evaluables |
| Worker | Proceso que posee el contexto eléctrico |
| Sesión | Identidad de contexto/asignación, distinta de job/cartera |
| Idempotencia | Igual comando confirmado no repite efecto |
| Fingerprint | Huella del ámbito de propiedades serializadas |
| Throughput | Integral de magnitud de potencia, indicador de uso/ciclado |
| As-of | Consulta de lo vigente en un instante |
| Reconciliación | Determinar confirmación antes de reintentar ante incertidumbre |
