# Contenedor preparado, build/run NOT_RUN

Dockerfile separa build Vite y backend Python, conserva bind/guardas loopback,
usuario sin privilegios y almacenamiento /app/data/runtime. No contiene secretos.
Las referencias base son tags, no imágenes fijadas por digest: fijarlas después
de revisión de seguridad/despliegue. No se ejecutó docker build ni docker run.

Comandos de revisión futura, no ejecutados:

```powershell
docker build -t derms-tkg:experimental .
```

El prototipo permite exclusivamente loopback. No publicar 0.0.0.0 ni quitar
prevent_exposure para usar un bridge Docker. Una ejecución Linux con red host
podría conectar motor/Ollama loopback después de revisión del entorno; soporte
de host networking en Windows debe verificarse antes, no se configura aquí.
Montar persistencia en /app/data/runtime con UID 10001 y credenciales solo por
secrets/*.local.json de solo lectura en runtime. No usar fixtures del smoke
como autenticación de producción. Manager motor continúa single replica.
AWS, TLS externo, puertos, permisos/volúmenes y failover requieren revisión;
no hay despliegue autorizado ni se declara imagen construida.
