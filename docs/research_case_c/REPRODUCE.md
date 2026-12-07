# Caso C en Windows / PowerShell

Se usa el Python instalado en el PC, nunca el runtime de Codex. El entorno aislado
es `.venv-case-c` y no modifica ni reutiliza el `.venv` anterior. Las versiones
efectivamente utilizadas están fijadas en `requirements-case-c.lock.txt`.

## Ejecutar en este PC

```powershell
Set-Location C:\Universidad\Maestria\DERMS_TKG
.\scripts\run_case_c.ps1
```

El comando ejecuta un año no bisiesto de 8760 horas con el modelo remoto
`research_ieee13`, usando `secrets/opendss.local.json` exclusivamente en el servidor
Python. La URL pública se toma del JSON; si está vacía, se consulta el último
manifiesto local del repositorio del motor. No consulta ni modifica recursos AWS.
No imprime contraseñas ni tokens. Crea una sesión propia y la elimina al completar;
si falla conserva la sesión y los trabajos para poder reanudar. No elimina sesiones
ajenas. El reporte debe comprobar `session_cleanup`.

Desde otra instalación de Python 3.11+ compatible, crear el entorno una sola vez:

```powershell
.\scripts\setup_case_c.ps1 -PythonExe 'C:\ruta\a\su\python.exe'
.\scripts\run_case_c.ps1 -EngineRepo 'C:\Universidad\Monitoria\DT_OpenDSS_cloud'
```

El setup instala paquetes solo en el nuevo entorno. No ejecuta npm ni reformatea
código existente. Si el entorno ya existe se detiene sin sobrescribirlo. No se debe
copiar una carpeta venv de otro PC: se regenera con el intérprete de destino.
El lock probado corresponde a Windows x64 / Python 3.13; se recomienda esa versión.

Para un smoke de 24 horas, sin índices anuales derivados de estrés:

```powershell
.\scripts\run_case_c.ps1 -Hours 24
```

Para recuperar una ejecución interrumpida con los mismos parámetros:

```powershell
.\scripts\run_case_c.ps1 -Hours 8760 -Resume '.\results\research_case_c\<run_id>'
```

Se valida el request guardado, se reutiliza el identificador de trabajo y no se
reenvían trabajos ya completados. No se reanuda el estado temporal interno del
motor: se recupera el trabajo remoto existente. Si el worker/contexto se pierde,
la ejecución permanece incompleta y se requiere una ejecución nueva.

## Reconstruir tablas y certificados sin simular de nuevo

```powershell
.\.venv-case-c\Scripts\python.exe -X utf8 -m scripts.case_c_report `
  '.\results\research_case_c\<run_id>' `
  --engine-repo 'C:\Universidad\Monitoria\DT_OpenDSS_cloud'
```

Se vuelven a calcular bins, SOC, potencia observada, cobertura y tasas a partir de
todos los JSONL nativos. Se verifica SHA-256, cliente/modelo común e inicio energético
idéntico. La prueba analítica local utiliza OpenDSS/AltDSS real: dos líneas en serie,
10 clientes, SAIFI esperado 0.3 y SAIDI 0.8 h/cliente/año. También comprueba que la
descarga de BESS no altera confiabilidad a tasas y topología constantes.

La reconstrucción actualiza los reportes derivados, nunca las series/request/summary
nativas. Los hashes anteriores no se usan para legitimar una serie modificada.
`artifact_hashes.json` es el inventario de entrega; `implementation/` conserva copia
del generador y lock para identificar cambios posteriores al commit base.

## Verificaciones

```powershell
.\.venv-case-c\Scripts\python.exe -X utf8 -m pytest tests -q
.\.venv-case-c\Scripts\python.exe -X utf8 -m ruff check `
  backend/app/services/research_case_c.py scripts/case_c*.py tests/test_research_case_c.py
Set-Location C:\Universidad\Monitoria\DT_OpenDSS_cloud
& 'C:\Universidad\Maestria\DERMS_TKG\.venv-case-c\Scripts\python.exe' -X utf8 -m pytest tests -q
```

El smoke del motor acepta el mismo intérprete explícito:

```powershell
.\scripts\smoke_cloud.ps1 `
  -BaseUrl 'https://d1r7w1a8i2ptvu.cloudfront.net' `
  -PythonExe 'C:\Universidad\Maestria\DERMS_TKG\.venv-case-c\Scripts\python.exe'
```

Este último script también consulta metadatos AWS al finalizar y pide contraseña
si no existe `OPENDSS_SMOKE_PASSWORD`. No se necesita para regenerar el caso C.
Las pruebas individuales `smoke_test.py`, `qsts_api_smoke.py` y `qsts_ws_smoke.py`
usan el mismo Python y servicio; la contraseña no debe ponerse en la línea de comandos.

## Interpretación

Consultar `SOURCE_AUDIT.md` antes de usar números en el digest. Los índices son
esperados bajo una sensibilidad no calibrada; no son mejoras observadas de
interrupciones. El año es un perfil analítico supuesto, explícito y completo.
No se calcula hot-spot ni envejecimiento de transformadores sin entradas térmicas.
Si ninguna candidata cumple 0.95–1.05 pu, corriente ≤ rating y SOC/rating BESS,
`selected_action.json` devuelve `NO_FEASIBLE_CANDIDATE`. Las mejoras numéricas
de candidatas rechazadas son diagnósticas y no justifican recomendación operativa.
CERT04/CERT07 pueden fallar aunque el software y las corridas hayan finalizado.
El proceso devuelve error ante ejecución incompleta o validación corrupta; una
experiencia completa con limitaciones científicas queda `COMPLETED_WITH_LIMITATIONS`.
