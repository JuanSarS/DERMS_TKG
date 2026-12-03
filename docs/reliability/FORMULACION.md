# Formulación y límites

`reliability_objective` implementa la suma normalizada de SAIDI, SAIFI, costo y throughput con referencias positivas y pesos no negativos suministrados explícitamente. Este cálculo aún no está conectado a la selección de candidatos. El candidato actual procede del MILP energético existente con disponibilidad consultada en RDF y se etiqueta `ENERGY_SURROGATE_NOT_RELIABILITY_OPTIMUM`; no demuestra óptimo de confiabilidad. No se inventaron sensibilidades eléctricas ni envejecimiento térmico de transformadores.

El motor calcula ajuste lineal experimental de falla con calibración aportada por el usuario. El horizonte de QSTS es una ventana explícita, mientras SAIDI y SAIFI son estimaciones anuales por zona basadas en las tasas proporcionadas. No extrapolar la exposición de un día a un año sin método y datos validados.

## Continuación: búsqueda finita

`POST /api/reliability-search` recibe el contrato anterior más `request_id`, `references` y `weights` para `saidi`, `saifi`, `cost`, `throughput`, `variants` con 2–5 variantes de pesos del MILP y `calibration_window_description`. Cada variante se ejecuta contra el motor en serie; la referencia se vuelve a ejecutar para cada variante. Solo los candidatos con convergencia, lectura de Storage, SOC, tensiones extremas y utilización de líneas disponibles y dentro de límites se puntúan con J. Los demás se registran como `REJECTED` o `INCOMPLETE`. El resultado es `BEST_EVALUATED_NOT_GLOBAL`; se utiliza desempate por orden de variante. No se extrapola la ventana a un año. La J cambia la selección, no la formulación interna del MILP.

La prueba sintética con el motor evaluó dos candidatos y ambos fueron rechazados por sobrecarga deliberada; no demuestra un candidato viable ni optimización global. Se requieren más datos para validar transformadores y SOC posterior al paso.
