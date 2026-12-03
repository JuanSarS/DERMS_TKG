# Formulación y límites

`reliability_objective` implementa la suma normalizada de SAIDI, SAIFI, costo y throughput con referencias positivas y pesos no negativos suministrados explícitamente. Este cálculo aún no está conectado a la selección de candidatos. El candidato actual procede del MILP energético existente con disponibilidad consultada en RDF y se etiqueta `ENERGY_SURROGATE_NOT_RELIABILITY_OPTIMUM`; no demuestra óptimo de confiabilidad. No se inventaron sensibilidades eléctricas ni envejecimiento térmico de transformadores.

El motor calcula ajuste lineal experimental de falla con calibración aportada por el usuario. El horizonte de QSTS es una ventana explícita, mientras SAIDI y SAIFI son estimaciones anuales por zona basadas en las tasas proporcionadas. No extrapolar la exposición de un día a un año sin método y datos validados.
