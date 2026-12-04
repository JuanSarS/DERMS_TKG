# Contribuciones demostradas y límites

## Resultados ajenos
Tabla II pertenece al manuscrito proporcionado, publicación no confirmada.
Se conserva en paper_reference_only.csv, no se usa para ajustar salidas ni J.
No se calculan diferencias contra esa tabla porque no hay modelos comparables.

## Resultados nuevos verificables del prototipo
Motor con escenarios asíncronos, datos DSS explícitos, tres Storage físicos,
telemetría por activo, confiabilidad nativa con transformadores y trazabilidad.
Tres ejecuciones anuales públicas y una comparación controlada B0/B1/B2 real HTTP;
RDF persistente altera planes antes de simular. Candidatos factibles y rechazados
se conservan con contexto/SOC inicial equivalente. UI ejecutada sin JSON manual,
curvas nativas, red y exportación. Ollama con citas limitadas a afirmaciones
verificadas y degradación determinista probado con mocks.

Se demuestra ejecución física y efecto de restricciones temporales sobre decisiones.
No se demuestra mejora real de SAIDI/SAIFI, calibración de fallas, vida útil térmica,
óptimo global, causalidad del grafo sobre confiabilidad, equivalencia al artículo,
escalabilidad cloud ni operación en tiempo real. La mitigación anual aún conserva
violaciones; el ensayo de 24 h sí selecciona decisiones factibles bajo límites
explícitos. Los índices base iguales entre B0/B1/B2 son un resultado válido.

## Datos originales pendientes
Master.dss y todos los Redirect de la revisión exacta TYN_201; perfiles horarios
brutos y asignación por cliente; clasificación/longitud/rating y fallas/reparación
por activo; 1396 clientes y topología/protecciones exactas (60 fusibles/reconectador);
608 ubicaciones BESS e inversores, curva de carga por cliente; bus verificable del
BESS 6MW/18MWh a 1.56km; parámetros térmicos, ambiente, hot-spot y referencia;
política calibrada y aclaración dimensional Tabla I/ecuación 4; configuración de
restauración y licencia/versión de archivos. Sin ellos PAPER_REFERENCE_NOT_REPLICATED.

## Futuro verificable
Importar originales con checksum y licencia, ejecutar mismo protocolo, contrastar
resultados solo con periodos/modelos comparables. Validar hot-spot con método y
parámetros defendibles; medir escalamiento multi-host; validar Ollama real local;
redactar digest honesto, revisar anonimato y plantilla antes del envío por el usuario.
