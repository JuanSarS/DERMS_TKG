# Compatibilidad con el motor

Base `3d3216f` (`origin/fix/builtin-ieee13-tkg-proxy`), descendiente de `origin/feature/coupled-derms-tkg` y `origin/Patch`; rama `codex/reliability-derms-tkg`. La carpeta original master no se modificó. Motor consultado: `DT_OpenDSS_cloud/docs/reliability/ENGINE_CONTRACT.md`, cambios locales sin despliegue confirmado.

| Contrato | Consumo | Estado |
|---|---|---|
| Inicio, avance y reinicio interactivo | `ReliabilityMotor` | PASS con ASGI motor real |
| Telemetría de líneas, estrés y evaluación zonal | `reliability_runner` | PASS con fixture sintético |
| Storage individual | Conversión de signo y lectura posterior | PASS con fixture sintético |
| capacidades, PV, transformadores, planes 24 h | Motor no ofrece contrato equivalente completo | NOT_SUPPORTED |
| AWS | El adaptador solo admite localhost | NOT_RUN |

El motor requiere sesión ya creada; el fixture original no tiene Storage. La prueba copia el fixture a una carpeta temporal y añade una batería sintética en esa copia. No cambia archivos del motor ni sube modelos. La ampacidad sintética se reduce para probar una sobrecarga.
