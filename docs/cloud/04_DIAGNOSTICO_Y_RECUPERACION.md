# 04. Diagnóstico y recuperación sin duplicar comandos

Anote siempre run_id, session_id, job_id, origen, fingerprint y fecha. Los journals se conservan en data/runtime/cloud_validation y en la tabla reliability_searches de la base habitual. Nunca adjunte contraseñas, JWT, cookies ni archivos privados de acceso.

| Síntoma | Qué significa y qué hacer | Prueba realizada |
|---|---|---|
| BLOCKED_REMOTE_DESTINATION | Falta permiso explícito o la URL no coincide. Configure únicamente el backend. No use comodines, redirecciones ni verify=False. Deténgase antes de simular. | Mocks de orígenes y de los tres puntos de entrada; destino permitido probado en AWS |
| HEALTHY pero no puede operar | Health es pública. Compruebe catálogo autenticado, contrato y preflight. | AWS real |
| CONFIGURED | El destino está permitido; todavía no demuestra autenticación ni física. | UI y configuración reales |
| 401 / AUTH_ERROR | Revise la cuenta privada. GET puede renovar JWT; un POST incierto no se repite. | 401 anónimo AWS; caducidad con mocks |
| 403 | Cuenta, rol, propiedad u origen sin permiso. Revise el acceso legítimo; no modifique IAM ni desactive autenticación. | Regresión y mocks; otra cuenta AWS NOT_RUN |
| NOT_SUPPORTED | Falta caso o contrato. No sustituya research_ieee13 por IEEE13 genérico. | Catálogo y contrato AWS reales |
| CONTRACT_INCOMPATIBLE | Faltan rutas research/v1. Compare versiones activas y espere la corrección autorizada del despliegue. | Gate y pruebas de contrato |
| 404 de job / CONTEXT_LOST | El contexto conocido no está disponible, o la sesión ya se cerró. Consulte SQL/RDF. No migre la sesión a otro worker. | Error específico en tests; cierres propios reales |
| 409 | UUID repetido con contenido distinto o cartera ya activa. Consulte el ID existente. | AWS nativo y driver local sobre AWS |
| 412 / DEPLOYMENT_UNVERIFIED | Falta evidencia ECS/ECR fresca del mismo origen. Repita el checker de lectura y actualice la ruta privada del backend. | Gate antes de crear contexto |
| 422 | Petición inválida: fecha, perfil, límites o esquema. Corrija y conserve el fallo anterior. | Contratos y regresión |
| 429 | Límite de tasa. GET respeta Retry-After dentro de su presupuesto. Si debe esperar más, termina sin reintentar temprano. | Transporte simulado; no se saturó AWS |
| 502 / 503 / 504 / NETWORK_ERROR | Comunicación transitoria. GET reintenta con límites; POST no. Consulte journal e IDs antes de actuar. | Mocks; no se mataron workers ECS |
| RECONCILIATION_REQUIRED | Se desconoce la confirmación o el job sigue activo al vencer el plazo. Consulte ese mismo job. | Pérdida de respuesta y deadline en tests; consulta por ID en UI |
| RUNNING tras reiniciar backend | SQL persiste, pero el driver local no es una cola durable. No envíe otra vez la solicitud. | Registro antes de 202 y recuperación SQL comprobados |
| MISSING_MODEL_DATA | Faltan ratings, tasas, clientes, protecciones u otros datos. Lea elemento, campo y unidad; no certifique defaults. | Regresión; el modelo AWS utilizado dio READY |
| Fingerprint distinto | Modelo o propiedades diferentes. Compare inventario y fuentes antes de comparar J. | Fingerprint local/cloud coincidente |
| SOC no vuelve al inicial | Hay eficiencia y pérdidas. Lea kWh antes/después y modo de operación; no integre otra vez en DERMS. | Prueba física AWS de 1 h |
| requested=0, observed negativo | En Idling las pérdidas pueden alimentarse desde la red. Compare estado y SOC. | B2 real AWS |
| COMPLETED con sobrecargas | Terminó el cálculo; no implica factibilidad. Conserve VIOLATION_REMAINS. | Filtro y regresión; candidatos rechazados AWS |
| NO_FEASIBLE_CANDIDATE | Ningún candidato cumple restricciones. No renombre al menos malo como factible. | Local histórico y tests; campaña cloud adicional NOT_RUN |
| SAIDI constante | Las tasas base no cambiaron. No invente un beneficio calibrado por observar menor corriente. | B0/B1/B2 reales |
| Última corrida: ninguna | Ese puntero corresponde al flujo anterior. Consulte el request_id de research. | UI y SQL reales |
| WSS DISCONNECTED | El flujo research usa HTTP y polling. Revise progreso GET; ese mensaje no demuestra fallo AWS. | UI real |
| Ollama READY pero sin explicación | READY solo acredita conexión y modelo. Ejecute explain y revise citas y contadores. | Ollama real |
| NO_DATA | No hay hechos del ámbito solicitado. Revise candidato, activo, ventana y base de datos. | Pruebas reales y mocks |
| UNAVAILABLE / MODEL_MISSING | Consulte 11434/api/tags y configuración local. No descargue otro modelo automáticamente. | Servicio real y fallback; sin reinstalación |
| No aparece descarga del navegador | Use export_cloud_run y verifique archivos/hashes. | Exportación API/archivo PASS; descarga de botón NOT_RUN |
| 8088 / 5173 ocupados | Inspeccione PID y ruta. Cierre solo su proceso anterior; el launcher no lo sustituye automáticamente. | Windows real |
| Vite/npm no funciona | Use Node y el binario Vite de node_modules. No instale paquetes silenciosamente. | Windows real |
| Mucha memoria al consultar RDF | RDFLib reconstruye el dataset en memoria. Reduzca alcance y mida antes de escalar. | Limitación explícita |

## Consultar un ID existente

Prerrequisito: backend 8088 actualizado. Terminal en C:/Universidad/Maestria/DERMS_TKG_reliability:

```powershell
$runId='27458866-681b-49d6-a5d6-84f9cef0840f'
$record=Invoke-RestMethod "http://127.0.0.1:8088/api/research/v1/portfolios/$runId"
$record.status
$record.events | Select-Object -Last 5
```

EJECUTADO_LOCAL sobre SQL con observaciones AWS. Para otra corrida, descubra su UUID desde request.json o summary.json. No asuma que los IDs históricos todavía existen en el motor: las sesiones propias se cierran cuando todos los resultados ya fueron recuperados.

Si el journal muestra incertidumbre, recoja session_id y job_id de SESSION_CONFIRMED y COMMAND_CONFIRMED. En UI, despliegue «Consultar job nativo existente, sin reenviar comandos». El endpoint GET correspondiente exige dos UUID y solo consulta estado. No inicia, reinicia, cancela ni migra el trabajo. Si el worker se perdió, no hay native resume garantizado. La historia SQL sigue disponible.

No mate workers, no escale a cero ni destruya recursos para comprobar recuperación. Los fallos de transporte se ensayaron localmente con mocks. Una prueba de failover destructiva queda NOT_RUN.

## Cierre

Exporte JSON/CSV/RDF y conserve SQLite, modelos y manifiestos. El Stop de cloud_ui comprueba que no haya carteras SQL RUNNING y que los PIDs conserven su hora de creación. No borra datos. Ante RECONCILIATION_REQUIRED, preserve los IDs y resuelva el estado antes de nuevas consignas.

Cerrar 5173/8088 no apaga AWS ni Ollama. ECS, ALB, CloudFront, EFS y otros servicios pueden seguir generando costos. Una eliminación futura del stack puede borrar EFS/modelos: requiere decisión independiente y exportación previa. En este cierre no se ejecutaron despliegues, destrucción, cambios IAM, escalado, push, merge ni envío académico.
