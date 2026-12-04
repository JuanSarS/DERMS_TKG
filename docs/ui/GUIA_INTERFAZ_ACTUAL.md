# Interfaz actual: preparar, comparar y comprender

Actualización de 4 de diciembre de 2026. Solo se modificó frontend. No se repitieron pytest ni pruebas del motor: se compiló Vite y se comprobó el recorrido real en navegador.

La interfaz quedó corriendo en http://127.0.0.1:5173 con backend 8088, Ollama 11434 y motor AWS. No se hizo despliegue ni push. Las pantallas antiguas de optimización dejaron de estar disponibles en la navegación actual; se conserva la historia SQL/RDF.

## Ver la comparación ya calculada

Abra http://127.0.0.1:5173/?run=27458866-681b-49d6-a5d6-84f9cef0840f y pulse **Comparar resultados**. Este enlace recupera el estudio guardado: no inicia otra simulación. Verá 16 propuestas,13 factibles y 3 rechazadas.

- Recursos disponibles (B0): optimiza las baterías sin bloqueos adicionales de disponibilidad.
- Restricción fija (B1): añade el bloqueo permanente de la batería central.
- Restricciones temporales (B2): añade la ventana de indisponibilidad configurada mediante el grafo.

Las ocho gráficas superponen el mejor candidato factible de cada escenario. Cambie Batería para comparar y Línea o transformador para comparar. Se muestran energía kWh, SOC (%), potencia solicitada/observada kW, utilización%, tensión (pu), pérdidas (kW), corriente (A) y sobrecarga (h). El eje horizontal incluye fecha,hora y zona del estudio; el intervalo de24 h va de1 ene 00:00 a 2 ene 00:00. Las líneas discontinuas se explican debajo. Las leyendas permiten ocultar curvas por escenario dentro de cada gráfica.

Los detalles JSON quedan plegados en las secciones técnicas. La vista principal usa tarjetas, tablas y explicaciones. SAIDI/SAIFI siguen siendo estimaciones anuales de tasas asumidas, no resultados instantáneos ni mejora calibrada demostrada.

## Ejemplo rápido: ejecutar desde el formulario

1. Entre en Preparar simulación. Elija IEEE13 de investigación.
2. Para una prueba corta, ponga Duración=1 h, Intervalo=30 min y Qué quieres ejecutar=Recursos disponibles · prueba inicial(B0). Mantenga demanda 0.6 y tensión máxima 1.06 pu.
3. Pulse 1. Validar circuito y espere Circuito listo. Después pulse 2. Ejecutar simulación.
4. Observe el progreso. El ID se conserva en la URL y puede recuperarse con Abrir estudio. No repita el comando por una espera.
5. Para comparar los tres enfoques, use24 h y la opción Comparar los tres. La ventana predeterminada de area_b es17–20 hora local.

La prueba corta efectivamente ejecutada desde esta UI fue 5675fcb6-7b51-4589-83fc-fad3371e6437:6 propuestas, 5 factibles, 1 rechazada y 2 pasos por propuesta completada. J del ganador=0.16472265572537043. No compare esa J de1 h directamente con la de24 h.

## Grafo y explicación

En Conocimiento y explicación elija un candidato. Ver evidencia del grafo muestra una tabla solo de ese candidato y la batería/ventana configuradas. Las citas completas quedan plegadas. Pregunte, por ejemplo: «Cita el objetivo operativo J y explica su unidad» o «Cita SAIDI con su unidad anual». Pulse Explicar resultado con Ollama. Se verificó explicación real del estudio nuevo; los IDs largos y el JSON se conservan en Ver citas y trazabilidad.

Descargar resumen CSV y Descargar evidencia JSON usan los resultados persistidos. Se comprobó la descarga CSV en navegador. El botón PNG exporta la gráfica de energía comparada; su descarga no se repitió en este ajuste. La explicación y las evidencias no generan consignas eléctricas.

## Si los servicios están cerrados

Abra PowerShell 7. El archivo privado secrets/opendss.local.json ya debe contener su cuenta; no imprima credenciales.

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
./scripts/check_opendss_aws_readonly.ps1 -Output data/runtime/cloud_validation/aws_interfaz.json
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:DERMS_RESEARCH_REMOTE_ENABLED='true'
$env:DERMS_RESEARCH_REMOTE_ALLOWED_ORIGIN='https://d25wustiq9433y.cloudfront.net'
$env:DERMS_DEPLOYMENT_EVIDENCE='C:/Universidad/Monitoria/DT_OpenDSS_cloud/data/runtime/cloud_validation/aws_interfaz.json'
./scripts/cloud_ui.ps1 -Action Start -OutputDirectory data/runtime/cloud_validation/mi_interfaz_01
```

Use una carpeta de salida nueva en cada arranque. La lectura AWS actualiza la evidencia de versión, necesaria para crear estudios nuevos; no despliega nada. Abra http://127.0.0.1:5173. Si ya está corriendo, no lance otra copia.

Para cerrar los procesos dejados por esta revisión:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
./scripts/cloud_ui.ps1 -Action Stop -OutputDirectory data/runtime/cloud_validation/ui_friendly_20261204
```

Si inició mi_interfaz_01, use ese mismo directorio al detener. Se conservan SQL/RDF y archivos. AWS y Ollama no se apagan. Las instrucciones cloud completas permanecen en docs/cloud/.
