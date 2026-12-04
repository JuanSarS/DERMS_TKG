# 05. Checklist personal de operación cloud

Marque después de observar cada resultado. La evidencia automática no reemplaza su revisión. Complete el archivo o ID propio y sus comentarios.

| Comprobación | Observé | No observé | Evidencia / ID | Limitación / comentarios |
|---|---|---|---|---|
| Rama, commit y cambios propios conservados | [ ] | [ ] | | |
| Archivos sensibles seguidos por Git revisados localmente | [ ] | [ ] | | No imprimir valores; rotar si corresponde |
| Lectura AWS: stack y DesiredCount estables | [ ] | [ ] | | No desplegar |
| Digests API y worker coinciden con ECR | [ ] | [ ] | | Un tag no es atestación de fuente |
| CloudFront exacto y TLS verificado | [ ] | [ ] | | Sin redirecciones |
| Permiso privado; cloud bloqueado por defecto | [ ] | [ ] | | No configurar URL en navegador |
| Catálogo autenticado contiene research_ieee13 | [ ] | [ ] | | No sustituir por IEEE13 genérico |
| Preflight READY, 15 clientes y tres Storage | [ ] | [ ] | | Modelo experimental |
| Líneas, transformadores, protección y zona explícitos | [ ] | [ ] | | Tasas asumidas |
| Prueba nativa: dos intervalos +10/−10 kW | [ ] | [ ] | | kW y kWh son distintos |
| SOC antes/después, reserva y eficiencias | [ ] | [ ] | | La física procede de OpenDSS |
| GET no avanza SOC y comando es idempotente | [ ] | [ ] | | POST incierto no se repite |
| B0 de 24 h antes de la comparación completa | [ ] | [ ] | | Revisar convergencia y límites |
| B0/B1/B2 con energía inicial equivalente | [ ] | [ ] | | No heredar SOC final |
| Evento RDF de 17–20 cambia area_b | [ ] | [ ] | | No garantiza menor J |
| Candidatos factibles y rechazados con motivos | [ ] | [ ] | | Sin óptimo global |
| J calculada sin SAIDI/SAIFI | [ ] | [ ] | | Pesos y referencias explícitos |
| Fechas, zona y resolución de gráficos | [ ] | [ ] | | Horas reales, no índices |
| Corriente, rating y utilización por devanado | [ ] | [ ] | | Transformadores por kVA |
| SAIDI/SAIFI anuales y NOT_CALIBRATED | [ ] | [ ] | | No índices instantáneos |
| Origen AWS y evidencia ECS/ECR en pantalla | [ ] | [ ] | | Identidad comprobada en un instante |
| Run, sesión y jobs separados en progreso | [ ] | [ ] | | Consultar antes de repetir |
| SQL/RDF en base habitual después de reiniciar UI | [ ] | [ ] | | Driver no se reanuda automáticamente |
| Ollama real con citas del mismo ámbito | [ ] | [ ] | | READY no es inferencia |
| Ausencia de datos produce NO_DATA | [ ] | [ ] | | No completar valores ausentes |
| JSON/CSV/RDF exportados y hashes comprobados | [ ] | [ ] | | No publicar dumps privados |
| Cierre de PIDs propios conserva archivos | [ ] | [ ] | | AWS y Ollama siguen activos |
| Limitaciones aceptadas antes de uso científico | [ ] | [ ] | | TYN_201 y calibración ausentes |

Pruebas de regresión: 114 Python DERMS, 111 Python motor y dos JavaScript aprobadas; consulte JUnit y el manifiesto final. Los mocks de transporte están separados de las pruebas AWS.

NOT_RUN: instalación desde cero, importación custom AWS, 403 con otra cuenta AWS, failover destructivo, nueva simulación anual y descarga automatizada de botones del navegador. El informe 03 explica qué afirmaciones permiten las pruebas realizadas.
