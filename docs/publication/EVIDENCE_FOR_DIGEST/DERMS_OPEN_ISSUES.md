# Pendientes explícitos

- BLOCKED científico: mismos datos originales enumerados en EVIDENCE_FOR_DIGEST/contributions_and_limits.md. No reproducimos Tabla II ni mejora calibrada real.
- NOT_RUN: Ollama real. Mocks y recuperación evidencial implementados; protocolo Windows preparado.
- NOT_RUN: AWS, Docker build, escalamiento multi-host y revisión de despliegue. Tres procesos HTTP locales no prueban disponibilidad distribuida ni tiempo real.
- NOT_RUN: recuperación nativa tras muerte del worker. El journal evita replay ciego; contexto perdido exige reconciliación/reinicio explícito. No auto-failover stateful.
- FAIL del escenario anual como solución plenamente factible: reduce horas de sobrecarga, aún conserva violaciones. El estudio controlado 24 h sí selecciona planes factibles con límite de tensión supuesto 1.06 pu.
- FAIL: Ruff global del motor mantiene 122 diagnósticos heredados; Ruff DERMS y código research nuevo pasan.
- Advertencias no bloqueantes: deprecaciones RDFLib/FastAPI/pytest-asyncio y bundle Vite >500 kB; no se cambiaron dependencias para ocultarlas.
- NOT_ACTUATED: PV/cargas flexibles. Sin correspondencias CIM inventadas: identidad DSS estable dentro del fingerprint del modelo.
- Criticidad/precios/perfil/dimensionamiento DER son supuestos configurables, no calibraciones del alimentador real. No se atribuye a TKG una reducción de J o SAIDI que no ocurrió.
- No se redactó digest ni se realizó envío IASAM. Revisar plantilla, anonimato y validez científica antes de publicar.
