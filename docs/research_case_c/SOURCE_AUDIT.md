# Auditoría de fuentes — Caso C

Título del digest: **Temporal Knowledge Graph-Assisted DERMS for Traceable Reliability-Aware Decision Support in Distribution Networks**.

Auditoría local iniciada el 6 de diciembre de 2026 (America/Bogota). Se leyó completo
el texto OOXML, las ecuaciones OMML, ambas tablas y la bibliografía de
`C:\Universidad\Tesis Maestria\Quantifying_DERMS_performance_v0.docx`.
Es la versión accesible, no se presume idéntica a `v0(2)`.
La extracción y SHA-256 se conservan en `data/runtime/case_c/manuscript_extraction.json`;
no se redistribuye el manuscrito. Esta ejecución no verificó números de página mediante render.
Los números de sección, ecuación y tabla son los localizadores usados aquí.
El manuscrito orienta la auditoría; las referencias originales son las citas del digest.

| Aseveración | Fuente | DOI/URL | Ecuación/figura | Unidades | Aplicabilidad | Verificación | Decisión |
|---|---|---|---|---|---|---|---|
| Carga y vida de aislamiento del transformador | IEEE C57.91-2025 | https://standards.ieee.org/ieee/C57.91/7163/ ; doi:10.1109/IEEESTD.2026.11421671 | Guía de carga; manuscrito (1),(2) | hot-spot °C; FAA, FEQ adimensionales | Transformadores sumergidos en aceite mineral; parámetros térmicos necesarios | Alcance y edición verificados en catálogo; texto normativo completo no disponible | TRANSFORMER_AGING_NOT_EVALUATED sin temperaturas; ninguna conversión automática FAA→FaultRate |
| Corriente y temperatura de conductor | IEEE 738-2023 | https://standards.ieee.org/ieee/286/10207/ | Alcance de norma | A, °C, viento, radiación | Conductor aéreo desnudo y meteorología específica | Alcance verificado; no se ejecuta modelo térmico sin entradas | I/NormAmps es utilización, no temperatura ni tasa de falla |
| Sobrecargas y operación de protecciones | Gilvanejad, Abyaneh, Mazlumi (2013) | https://doi.org/10.1049/iet-gtd.2013.0085 | Resumen y estudio IEEE34; tablas de protecciones | ocurrencias/año; corrientes y curvas de carga | Modelo estocástico de cargas y disparos por protección | Metadatos/resumen y texto público recuperado parcialmente | Contexto físico; no verifica los coeficientes de Tabla I |
| Sobrecarga y envejecimiento de líneas de transmisión | Liu, Cruzat, Kopsidas (2017) | https://doi.org/10.1109/PTC.2017.7980857 ; https://research.manchester.ac.uk/en/publications/impact-of-transmission-line-overloads-on-network-reliability-and-/ | Metodología Monte Carlo secuencial; IEEE14/RTS96 | exposición, rating, confiabilidad | Transmisión; no transferencia directa a IEEE13 distribución | Título, autores, DOI y resumen verificados | Referencia [21] pertinente al tema; rangos numéricos de Tabla I NO verificados |
| Transformadores/cables bajo renovables | Wang et al. (2023) | https://doi.org/10.1109/GridEdge54130.2023.10102733 ; https://www.energy.ca.gov/sites/default/files/2025-01/CEC-500-2025-007.pdf | Publicación referenciada por informe CEC | degradación dependiente de equipo | Caso específico con datos térmicos | Identidad bibliográfica verificada; coeficientes no inspeccionados en texto completo | Contexto, no calibración de incrementos de falla |
| Tabla I atribuida a [21,22] | Bibliografía del manuscrito, [22] Kaas et al., pronóstico de carga | https://arxiv.org/abs/2607.01966 | Tabla I; referencias [21],[22] | Tabla dice incremento por hora; no precisa longitud | Pronóstico de demanda no establece los coeficientes de Tabla I | Título, autores y resumen arXiv verificados; estudia pronósticos de 200 feeders, sin soporte verificado para esos coeficientes | [22] no constituye soporte verificado para coeficientes; UNCALIBRATED_SENSITIVITY |
| Cálculo anual nativo | EPRI OpenDSS | https://opendss.epri.com/DoReliabilityCalc.html ; https://opendss.epri.com/MetersFFloatInterface1.html | DoReliabilityCalc(false), índices de zona | SAIFI interrupciones/cliente/año; SAIDI h/cliente/año | Zonas radiales cubiertas, clientes y tasas explícitos, protecciones | Documentación oficial y ejecución real; fixture analítica separada | Índices esperados condicionados al modelo, no interrupciones observadas |

## Transcripción y dimensiones de las cuatro expresiones

1. `F_AA = exp(15000/383.15 - 15000/(T_HS+273.15))`. Las constantes térmicas
   del numerador se interpretan en kelvin; `383.15 K` es la referencia `110 °C`.
   El exponente y FAA son adimensionales. La implementación existente reproduce la
   expresión del manuscrito. No se afirma conformidad completa C57.91 por esta sola fórmula.
2. `F_EQ = Σ_i(F_AA,i * t_i)/8760`. `t_i` en horas y denominador en h/año de
   exposición: promedio anual adimensional. Un subconjunto de horas no representa un año.
   Esta implementación exige año no bisiesto completo de 8760 pasos horarios;
   rechaza 8784 en vez de truncar silenciosamente un año bisiesto.
3. `lambda_T,new = lambda_T,old * F_EQ,new/F_EQ,old`. La razón es adimensional,
   FEQ de referencia positivo y tasas fallas/equipo/año. Es una hipótesis de mapeo
   del manuscrito: **TRANSFORMER_RATE_SENSITIVITY**, no ley validada por IEEE C57.91.
   No se evalúa aquí por falta de hot-spot y constantes térmicas independientes.
4. `lambda_L,new = lambda_L,0 + Δlambda_overload * h_overload/8760`.
   Para cerrar dimensiones, el incremento debe tener las unidades de la tasa base.
   La Tabla I dice «por hora» y no especifica longitud; ese texto no determina una
   conversión única. La política existente EQ4_ANNUAL_RATE_ASSUMPTION interpreta
   explícitamente los números como `κ` en fallas/milla/año para exposición anual
   completa, integra por bandas y convierte a la unidad nativa (`ft` en este modelo).
   Se etiqueta **MODEL-CONDITIONAL SENSITIVITY**, no estimación calibrada.

## Tabla I, bandas y política explícita

| Exceso sobre rating | Utilización u=I/NormAmps | Rango transcrito | LOW | NOMINAL_ASSUMED | HIGH |
|---|---|---|---|---|---|
| Sin exceso | u≤1 | No incremento | 0 | 0 | 0 |
| 0–10% | 1<u≤1.10 | No cubierto por tabla | 5e-6 | 5e-6 | 5e-6 |
| 10–30% | 1.10<u≤1.30 | 0.001×10^-4 a 0.05×10^-4 | 1e-7 | 2.55e-6 | 5e-6 |
| 30–50% | 1.30<u≤1.50 | 0.1×10^-4 a 0.5×10^-4 | 1e-5 | 3e-5 | 5e-5 |
| >50% | u>1.50 | 1×10^-4 a 5×10^-4 «o más» | 1e-4 | 3e-4 | 5e-4 |

La columna 0–10% conserva `slight_upper_bound` de la política desplegada: es un
supuesto conservador, no un dato de la fuente. Puede producir una discontinuidad
en u=1.10 para LOW/NOMINAL; se documenta, no se declara monotonicidad universal
respecto a intensidad. El mismo historial repetido no reduce tasas y multiplicar
sus horas no reduce el incremento. HIGH no es una cota superior física.
NOMINAL_ASSUMED es el punto medio elegido para explorar incertidumbre; no es media
empírica. No hay interpolación ni clipping de u; faltantes de corriente/rating
invalidan exposición. `u=1.20` significa 20% de exceso. Los límites compartidos
usan el bin inferior. La sensibilidad 0–10% limitada es una restricción del contrato
desplegado que conviene ampliar en trabajo posterior.

## Modelo, datos y comparabilidad

Se usa `research_ieee13` ya desplegado, con 15 cargas-clientes y tres BESS simulados.
No reproduce el alimentador del manuscrito de 1396 clientes/608 BESS. El perfil
2025 es **ASSUMED_ANALYTIC_FULL_YEAR**, no medición de un año ni 24 h repetidas.
El manifiesto local del motor declara el equivalente de regulador, ratings,
tasas, reparaciones, ubicaciones BESS y PV supuestos. No hay meteorología medida;
no se calcula temperatura de conductor ni hot-spot. Se mantienen idénticos
clientes, modelo, PV no actuada, topología, reparaciones y protecciones entre casos.
El motor reconstruye un contexto aislado por trabajo; la evidencia verifica SOC
inicial idéntico, huella del modelo, versión, perfil y readback real de descarga.
El despacho es un plan finito con pérdidas inactivas del 0.5% nominal declaradas
en el DSS; el SOC proyectado es supuesto de planificación, el SOC nativo decide
factibilidad. No se usan tarifas AUD ni demanda constante del MILP económico.

C0 son tasas fijas. C1 es QSTS sin acción con tasas actualizadas por sensibilidad.
C2 solo es una decisión válida si cumple límites físicos; las candidatas fallidas
se conservan como comparadores diagnósticos y no se presentan como seleccionadas.
Los índices no se suman por hora. Una ventana corta conserva exposición y marca
las tasas/índices derivados de estrés como NOT_EVALUATED.
