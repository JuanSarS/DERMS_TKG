# 03. Resultados, cambios y límites del cierre cloud

Fecha4 diciembre2026. Inicio motor f55c5827f4c3f95709a9711649f317f7076d3cd1, rama codex/motor-opendss-confiabilidad; DERMS9faded8d77528cbb5e9b37b33f2262621185787d, rama codex/reliability-derms-tkg. Se conservó el cambio previo de base_url en secrets/opendss.example.json fuera de los commits. Las revisiones locales de cierre se indican en el manifiesto final/Git; no son automáticamente las imágenes AWS.

## Qué cambió en código y por qué

| Archivo | Cambio comprobable |
|---|---|
| MOTOR/scripts/check_opendss_aws_readonly.py y .ps1 | Lecturas STS/CloudFormation/ECS/ECR y health/OpenAPI; evidencia sanitizada, comparación DesiredCount y digests reales, salida no cero si BLOCKED; no despliega |
| DERMS/backend/app/integrations/research_destination.py | Única política común de origen local/HTTPS explícito,hostname exacto,sin userinfo/path/query/fragment/redirect; metadata pública ECS/ECR con procedencia |
| integrations/reliability_motor.py | Aplica la misma política a todas las llamadas research;404 de job/series se clasifica CONTEXT_LOST, sin migración silenciosa |
| integrations/research_cloud.py | Verifica catálogo y seis rutas research/v1 antes de crear cartera/preflight cloud |
| integrations/opendss_http.py | Timeout HTTP y presupuesto de reintentos GET separados;429/502/503/504 y fallos transitorios con límites;Retry-After sin reintento temprano;POST nunca se reenvía;refresh de JWT solo repite GET seguro |
| integrations/opendss_auth.py | Prohíbe redirección también al autenticar;no envía contraseña al host de Location |
| settings.py | Flags/allow-origin/polling/timeouts exclusivamente servidor; no modifica secretos ni configuración desde UI |
| services/research_portfolio.py | Timeout total de cartera,deadline de job,poll3s/backoff/jitter opcional,límite de candidatos,journal de UUID/spec hash/IDs/progreso;recupera páginas con avance;valida cantidad/fechas/fingerprint/SOC;cierres conservadores y procedencia RDF |
| api/research.py | Endpoints aditivos connection,portfolio-jobs/progreso,export JSON/CSV y GET de job nativo existente;registro SQL antes de202,una cartera activa,consulta sin duplicar comandos;preflight/import comparten permiso |
| main.py | Conserva códigos HTTP confirmados, incluido409; distingue destino bloqueado/contexto perdido/contrato incompatible |
| frontend/src/pages/study.js | Origen cloud explícito,IDs separados,selector B0/all,seguimiento asíncrono,consulta de ID existente,limpieza de resultados anteriores,unidades/índices anuales y explicación citada |
| scripts/smoke_research_aws.py | Prueba nativa de1h tipada,lectura sola opcional,paginación,SOC,401/409 e idempotencia,salida2 si falla o hay incertidumbre |
| scripts/smoke_derms_aws.py | B0 previo y B0/B1/B2 acotados,preflight real y persistencia habitual; no crea worker local |
| scripts/export_cloud_run.py,verify_cloud_results.py,cloud_ui.ps1 | Exportación por run,comprobaciones aritméticas/temporales de resultados y arranque/cierre Windows con PIDs propios verificados |
| tests/test_research_cloud.py | Orígenes/entrypoints,reintentos,refresh,redirección,POST incierto,deadline,progreso/exportación y procedencia RDF; MOCK/unitarios, no AWS |

No se cambiaron las ecuaciones del motor ni se requirió otro despliegue. Se preservaron contratos anteriores y módulos heredados. El digest y los documentos previos de14 páginas no se reescribieron: este cierre se añade como anexo.

## Qué se ejecutó realmente

| Área | Estado | Nivel y evidencia |
|---|---|---|
| Estado AWS y digests API/worker | PASS | EJECUTADO_AWS, aws_readonly_final.json |
| Health,autenticación,catálogo/OpenAPI | PASS | EJECUTADO_AWS,native_smoke_journal.json |
| Preflight,Storage,transformadores/zonas | PASS | EJECUTADO_AWS,native_preflight.json |
| Estudio nativo1h/2pasos | PASS | EJECUTADO_AWS,job4d1d0eaf-a9c1-428d-8d83-26b4c12b671d |
| B0 24h | PASS | EJECUTADO_AWS,run3f746396-c5bc-42ca-98d1-a69ea58a5153,26.539s |
| B0/B1/B2 24h | PASS | EJECUTADO_AWS,run27458866-681b-49d6-a5d6-84f9cef0840f,70.420s |
| UI5173/backend8088 y B0 nuevo | PASS | EJECUTADO_AWS/manualUI,run457b755f-ecca-411b-812f-3e3bd2cf5b96,36.262s |
| Driver final persistido antes de202 | PASS | EJECUTADO_AWS,run03224b2c-3e1f-47f5-b5cb-2f8800d9ad86,B0 de1h |
| SQL/RDF habitual,as-of y procedencia cloud | PASS | EJECUTADO_LOCAL sobre nuevas observaciones AWS; metadata adicional aditiva,sin recalcular ni alterar observaciones |
| Ollama sobre run AWS completo | PASS | OLLAMA_REAL_LOCAL,20casos/15inferencias;ollama_aws_results.json |
| Exportación JSON/CSV/RDF y recarga NQ | PASS | EJECUTADO_LOCAL sobre resultado AWS;export_manifest.json |
| 401 anónimo/409 comando distinto | PASS | EJECUTADO_AWS;cliente nuevo sin cookie y UUID persistido |
| 403 con otra cuenta AWS | NOT_RUN | No se creó ni modificó otra cuenta;permisos comprobados en tests existentes y mocks |
| 429/502/503/504,refresh/POST perdido | PASS | MOCK/transporte;no se provocaron fallos ECS ni interrupciones de infraestructura |
| Importación custom contra AWS | NOT_RUN | No fue necesaria:research_ieee13 ya estaba en catálogo;política/validación protegidas por regresión |
| Failover de SOC,destrucción/escala AWS | NOT_RUN | Fuera de este ensayo,no se promete native resume |
| Nueva simulación anual AWS | NOT_RUN | No necesaria para cierre acotado;24h no es año térmico |
| Beneficio calibrado SAIDI/SAIFI/TYN_201 | BLOCKED | Faltan datos originales,calibración y temperaturas;no se inventaron |

La matriz machine-readable y JUnit están en evidence/. Las respuestas completas privadas permanecen en data/runtime/cloud_validation y SQL habitual; no se publican dumps completos.

## Números verificables y significado

API1/1,workers3/3,running sin pending. Task definitions API:13 y worker:12;tags de ambos f55c582. Digests reales:

- API:sha256:13c71e44a2e5eda43bf8c20128b0c67431cc7cf2dbf08fd70006c54b6f569a2e.
- Worker:sha256:e93704d7f475029460575b5e3e6c948a5cd09edcef86cb39961481c8223d94ee.

Son lecturas del stack existente, no del SHA del PC. El fingerprint cloud75df4de3ab9cf1c46e95aff612406e8f222ba639ac0f61304074a8b2f0873b69 coincide con el ensayo local. Motor nativo:DSS C-API0.14.5/SVN3723/AltDSS0.2.4. Los últimos decimales eléctricos varían ligeramente entre entornos; no se exige igualdad bit a bit.

Prueba1h:Storage.area_b700kWh/100kW,reserva140kWh;420→414.473675747→418.986175429kWh. Observación terminal+10.000016081/−9.999999330kW. El SOC no vuelve exactamente al inicial por eficiencias/pérdidas. Los resultados incluyen losses_kwh,throughput,CPU/RSS de proceso y operational_status; ver native_physical_summary.json. Las métricas CPU/RSS no aíslan carga de un job si hay concurrencia en un worker.

| Control diario | Ganador evaluado | J adimensional AWS | job_id ganador |
|---|---|---|---|
| B0 | B0-all | 4.8479623605105155 | c8c86f4c-4b29-4c74-90fd-46f4f4de7d2a |
| B1 | B1-all | 4.869600445915926 | 4ccf13e9-6141-45dd-a825-68ed11c40d40 |
| B2 | B2-all | 4.86936292459278 | 0774f9a2-3713-46d5-a63a-851026ff52da |

16 candidatos:13 factibles observados,3 rechazados por consignas superiores al rating,624 pasos convergentes recuperados. Cada uno parte de1200/420/2400kWh. B0 puede ganar con menor J al disponer de más recursos. El TKG cambia el problema admisible:area_b deja de descargar en17–20 y permanece Idling; no garantiza menor J ni mejora de confiabilidad. La auditoría vuelve a calcular J desde lecturas guardadas y valida secuencia temporal/fingerprint/energía inicial; no reimplementa flujo eléctrico.

Índices base iguales entre controles:SAIDI0.4809091477272729h/cliente/año,SAIFI0.15830304924242428interrupciones/cliente/año;zona research de15clientes experimentales. FaultRate/Repair/pctPerm son explícitos pero asumidos. Los15clientes no son los1396 del manuscrito. No hay reducción calibrada demostrada de índices en esta comparación.

## Problemas encontrados y cómo se trataron

La protección local-only impedía usar el motor AWS pese a una autenticación válida. Se sustituyó por permiso remoto explícito y exacto común a cartera/preflight/import. El polling0.3s era demasiado agresivo para nube;ahora parte de3s y admite backoff acotado. Se separaron deadlines y se hicieron explícitos los rechazos,origen e IDs.

La primera prueba de401 reutilizó un cliente con cookie autenticada y recibió200. Era un defecto del ensayo:se corrigió utilizando cliente anónimo independiente;se conservaron ambos journals y no se debilitó autenticación. Una ejecución inicial de pytest en entorno restringido no terminó;se interrumpió solo su árbol propio y se repitió con permisos locales normales:111pruebas del motor aprobadas. No se presenta la ejecución interrumpida como PASS.

Un backend8088 anterior no tenía los endpoints nuevos. Se identificó como DERMS,sin carteras RUNNING,se reemplazó y se verificó el arranque actualizado. La UI podía mostrar una salida anterior durante una nueva corrida;ahora limpia esa salida y conserva el UUID para consulta/reconciliación. No se creó otra infraestructura.

## Restricciones que permanecen

No hay forecast nodal calibrado ni OPF:el MILP usa perfil energético supuesto por recurso. Criticidad y tarifa son configurables;identidad DSS/conectividad vienen del motor,no se inventa CIM. La meta terminal70% inicial es PLANNED;la factibilidad nativa verifica reserva/capacidad, no esa meta adicional. PV/flex no son actuados por este optimizador.

El driver local y la afinidad/sesiones del manager siguen en memoria. El SQL conserva solicitudes y conocimiento,pero reiniciar un proceso no reanuda automáticamente un contexto nativo ni una cola durable. Ante pérdida de respuesta se conserva RECONCILIATION_REQUIRED y se consulta el job conocido;no se replica el POST ni se migra SOC a otro worker. Las sesiones inciertas no se eliminan automáticamente.

GET puede reintentar hasta3veces dentro de60s,por defecto. Respeta Retry-After;si supera el límite de espera/presupuesto,no reintenta temprano y reporta429. La petición HTTP tiene timeout propio y la cartera un plazo total;la UI no cambia esos parámetros de seguridad. Una cartera tiene tope configurable24candidatos,predeterminado;no se lanzó una campaña grande.

No se validaron nueva instalación,AWS de otro usuario/failover,escala multi-host de RDF,ni un modelo térmico real. RDFLib reconstruye dataset en memoria:conserve esta limitación al aumentar historia. El digest y su evaluación científica no forman parte de este cierre operativo. Revise credenciales seguidas por Git antes de futuras publicaciones;rotación/IAM/historial requieren intervención independiente.


Detalle numérico de la prueba nativa de una hora: minV=1.0000128700020563 pu, maxV=1.0581452013472596 pu, pérdidas=37.49267522166713 kWh, throughput AC total Storage=14.000011209964914 kWh y operational_status=FULLY_FEASIBLE para los límites 0.95–1.06 pu. Ese throughput incluye los terminales de los tres Storage y su consumo en reposo; no es solo el cambio de energía de area_b. El cálculo nativo informó 0.066398 s de pared, 0.048930 s de CPU de proceso y pico RSS 173.8125 MiB; el smoke completo tomó 8.5 s incluyendo HTTP, validaciones y polling. No confundir estos tiempos.

El cliente Windows verifica TLS hacia CloudFront. No se cambió el tránsito interno del stack ni se afirma cifrado TLS extremo a extremo CloudFront→ALB→worker.
