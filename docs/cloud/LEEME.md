# Revisión operativa cloud — índice

La integración real se comprobó el 4 de diciembre de 2026. No se desplegó infraestructura ni se hizo push. El motor AWS continuó usando sus imágenes f55c582, verificadas por digests activos/ECR. Los commits locales de cierre se registran en VERSIONES_Y_HASHES.json; no se deben confundir con imágenes desplegadas.

1. [Conectar desde Windows](01_COMO_CONECTAR_AWS_DESDE_WINDOWS.md): lectura AWS, identidad, configuración privada, permiso HTTPS y prueba nativa.
2. [Ejecutar, observar y exportar](02_EJECUCION_COMPLETA_DERMS_TKG_OLLAMA.md): B0/B1/B2, interfaz, TKG, Ollama, exportación y cierre.
3. [Resultados, cambios y limitaciones](03_RESULTADOS_Y_LIMITACIONES.md): qué se cambió por archivo, números verificables, problemas y alcance.
4. [Diagnóstico y reconciliación](04_DIAGNOSTICO_Y_RECUPERACION.md): errores y consulta de IDs sin duplicar consignas.
5. [Checklist personal](05_CHECKLIST_USUARIO.md): casillas para su propia revisión.
6. [Matriz de aceptación](evidence/acceptance_matrix.csv), [regresión](evidence/regression.json) y evidencias sanitizadas en evidence/.

El anexo de la entrega previa está en C:/Universidad/Maestria/DERMS_TKG_reliability/docs/final_user_review/ANEXO_VALIDACION_AWS.md. Los documentos locales anteriores y el digest quedaron intactos; se comprobaron sus hashes.

Evidencia completa local, no publicada: C:/Universidad/Maestria/DERMS_TKG_reliability/data/runtime/cloud_validation/. SQL/RDF habitual: C:/Universidad/Maestria/DERMS_TKG_reliability/data/runtime/derms.sqlite. Exportación final del run completo: export_final_20261204/ dentro de cloud_validation. Son 95.830 quads en 17 grafos; se verificó la carga NQ. Los dumps completos y las credenciales no forman parte del paquete rastreado por Git.

Scripts: MOTOR/scripts/check_opendss_aws_readonly.ps1; DERMS/scripts/smoke_research_aws.py, smoke_derms_aws.py, cloud_ui.ps1, export_cloud_run.py y verify_cloud_results.py. Se ejecutan desde sus respectivas raíces, usando el Python .venv. Consulte los pasos literales antes de repetir: requieren carpeta nueva y evidencia ECS/ECR fresca.

Estado al cerrar: procesos locales de interfaz detenidos, Ollama preservado, sesiones cloud propias cerradas y datos conservados. AWS permanece activo y puede seguir generando costos. Las carteras usan driver local en memoria: reiniciar la UI no reanuda automáticamente un job ni un contexto nativo.

Los archivos sensibles seguidos por Git se señalan en el informe. No se inspeccionaron sus valores ni se rotaron credenciales sin autorización. El cambio previo del usuario en secrets/opendss.example.json permanece fuera de estos commits.
