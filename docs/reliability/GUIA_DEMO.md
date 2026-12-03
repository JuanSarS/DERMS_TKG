# Guía de demostración local

Desde la raíz de esta rama, con `.venv` y dependencias del proyecto y del motor instaladas:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
$env:MOTOR_REPO='C:\Universidad\Monitoria\DT_OpenDSS_cloud'
.\.venv\Scripts\python.exe -m pytest tests/test_reliability_real_motor.py -q -p no:faulthandler
.\.venv\Scripts\python.exe -m pytest tests -q -p no:faulthandler
node --test frontend/tests/*.test.js
```

La prueba ejecuta un motor real en memoria usando una copia temporal del fixture y añade a ella una batería sintética. No es una demostración de despliegue HTTP externo ni un alimentador de estudio. El endpoint de aplicación requiere un motor local en marcha y una sesión ya creada con medidor, protección, clientes, líneas y Storage compatibles; no inicia ni despliega servicios. La prueba utiliza su propio montaje ASGI para no modificar el motor.
