# Entrega de revisión personal

Fecha local: 3 de diciembre de 2026 (Bogotá). No se hizo push, despliegue ni envío académico.

1. Abra INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.pdf (14 páginas) para entender arquitectura, física, MILP, RDF, resultados y límites. Su fuente editable es el Markdown del mismo nombre.
2. Siga GUIA_PRUEBAS_Y_OPERACION_WINDOWS.md para copiar comandos; el PDF tiene 14 páginas y checklist imprimible. Parte de las dependencias existentes. No se afirma instalación desde cero.
3. COMANDOS_GUIA_VERIFICADOS.csv contiene los 26 bloques PowerShell, alcance y evidencia. Los 30 pasos incluyen además acciones UI. Señal/PIDs de cierre PASS; tecla física Ctrl+C, rollback, AWS y nueva ejecución anual completa NO_EJECUTADOS.
4. REGRESION_FINAL.json, derms_tests.xml y EVIDENCIAS_MANUALES contienen las comprobaciones realizadas. El JUnit del motor y deuda Ruff global están en C:/Universidad/Monitoria/DT_OpenDSS_cloud/docs/validation/.
5. MATRIZ_TRAZABILIDAD_Y_LIMITACIONES.csv contiene PASS/FAIL/BLOCKED/NOT_RUN. MAPA_CODIGO_Y_ENDPOINTS.md y los dos OpenAPI capturados permiten auditar módulos y contratos. Los snapshots API se capturaron antes de cerrar procesos; el mapa puede regenerarse con --cached-openapi.
6. La evidencia original de las corridas nuevas sigue en C:/Universidad/Maestria/DERMS_TKG_reliability/data/runtime/review_checked/. Es persistencia local ignorada por Git. El paquete rastreado incluye extractos sanitizados y hashes, nunca contraseñas, archivos privados de acceso, SQLite completa ni el volcado NQ de 42 MB. Para exportar RDF completo use los comandos de la guía desde su entorno local.

Ollama real: ../validation/OLLAMA_REAL_20261203.md y ollama_real_results.json; repetición independiente en EVIDENCIAS_MANUALES/ollama_repeated_real.json. Son 20 casos, 15 inferencias reales, modelo llama3.2:latest. NO_DATA/rechazos preventivos no se cuentan como inferencias.

Documento académico independiente: ../publication/IASAM2027_DIGEST/digest.pdf (4 páginas), digest.tex y references.bib. Solo para revisión humana; no enviado. Reglas/formato/fuentes y verificación numérica están en esa carpeta.

No se entrega DOCX del informe: se conservan fuentes Markdown y PDF inspeccionados; no había un renderizador Word/LibreOffice validado para comprobar fidelidad de un DOCX. El digest sí tiene fuente TEX editable.

Los resultados demuestran integración y mitigación experimental parcial. No validan calibración de tasas, TYN_201, datos originales de 1396 clientes, envejecimiento térmico real, óptimo global ni AWS. B0 puede obtener J menor que B2. Las condiciones del TKG cambian decisiones admisibles; no garantizan mejora de confiabilidad. La meta terminal 70% de energía inicial es PLANNED, no un chequeo nativo adicional. PV/flex no actuados por el optimizador principal.

Los servidores de esta revisión se cerraron preservando Ollama y los archivos. Para su revisión inicie el launcher autenticado en una carpeta nueva, como indica el paso 5. No reutilice una carpeta con stop.signal. Complete personalmente las casillas y revise parámetros, fuentes, límites y afirmaciones antes de cualquier publicación.
