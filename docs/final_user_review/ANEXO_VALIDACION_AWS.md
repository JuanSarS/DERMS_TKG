# Anexo: validación real AWS — 4 de diciembre de 2026

Este anexo complementa los informes locales de 14 páginas sin modificarlos ni cambiar sus resultados. Tampoco modifica el digest ni su validación científica.

Se ejecutó DERMS en Windows contra https://d25wustiq9433y.cloudfront.net mediante HTTPS autenticado y los API Manager/workers AWS existentes. Se incorporó permiso remoto explícito, desactivado por defecto, con hostname exacto, TLS verificado y sin redirecciones ni URL libre en UI. No se desplegó ni cambió infraestructura.

Se verificaron stack CREATE_COMPLETE, API 1/1, workers 3/3, task definitions y digests activos contra ECR para las imágenes f55c582. No se infirió la versión remota desde el PC. El tag es referencia de despliegue, no atestación del código fuente. El fingerprint coincide con el ensayo local.

La prueba nativa de 1 h y dos intervalos usó el job 4d1d0eaf-a9c1-428d-8d83-26b4c12b671d. Storage.area_b siguió 420 → 414.473675747 → 418.986175429 kWh. GET preservó el SOC base; 401 anónimo y conflicto 409 pasaron.

B0 diario: run 3f746396-c5bc-42ca-98d1-a69ea58a5153, 26.539 s. Comparación B0/B1/B2: run 27458866-681b-49d6-a5d6-84f9cef0840f, 70.420 s, 16 candidatos, 13 factibles, tres rechazados y 624 pasos. Las J ganadoras fueron 4.8479623605105155, 4.869600445915926 y 4.86936292459278. Los estados iniciales equivalen a 1200/420/2400 kWh. SQL/RDF se conserva en data/runtime/derms.sqlite. El grafo cambió consignas; SAIDI/SAIFI base permanecieron iguales con tasas asumidas.

La UI 5173/backend 8088, sin worker local, lanzó el B0 457b755f-ecca-411b-812f-3e3bd2cf5b96, de 36.262 s, y lo recuperó por ID tras una recarga. El driver final con registro antes de 202 se comprobó con el run 03224b2c-3e1f-47f5-b5cb-2f8800d9ad86, una prueba corta de 1 h. Ollama pasó 20 casos, con 15 inferencias reales, sobre la nueva comparación AWS. La explicación en UI citó el SAIDI de su propia corrida y registró 42 tokens evaluados.

Las guías, diagnóstico, matriz y evidencias sanitizadas están en C:/Universidad/Maestria/DERMS_TKG_reliability/docs/cloud/. Empiece por 01_COMO_CONECTAR_AWS_DESDE_WINDOWS.md y 02_EJECUCION_COMPLETA_DERMS_TKG_OLLAMA.md. La ruta local anterior usa 19102; la ruta cloud usa 8088/5173 sin launcher local.

Permanecen los límites científicos y operativos: TYN_201 no reproducido, falta de calibración y hot-spot real, sin failover SOC garantizado, año AWS nuevo NOT_RUN, meta energética terminal solo PLANNED, PV/flex sin actuación y búsqueda finita sin óptimo global. Para las nuevas corridas se añadieron triples de procedencia cloud, jobs, imágenes e índices posteriores, sin alterar observaciones físicas ni resultados SQL.

Seguridad: el motor tiene seguidos secrets/aws/opendss-deployer_credentials.csv y secrets/aws/passwords.txt. No se leyeron sus valores. Si son reales, requieren rotación y saneamiento del historial antes de publicar. El cambio previo de secrets/opendss.example.json en DERMS quedó fuera del commit. No hubo push, merge, cambios de infraestructura ni envío académico.
