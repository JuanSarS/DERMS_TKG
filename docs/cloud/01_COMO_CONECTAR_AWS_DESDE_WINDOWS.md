# 01. Conectar AWS desde Windows

Corte: 4 de diciembre de 2026, Bogotá. Este procedimiento usa el stack existente; no despliega, escala ni destruye recursos. Las instrucciones de despliegue históricas no forman parte de este cierre.

Raíces: motor `C:/Universidad/Monitoria/DT_OpenDSS_cloud`; DERMS `C:/Universidad/Maestria/DERMS_TKG_reliability`. Entorno comprobado: PowerShell 7.6.9, Python 3.12.16 de cada .venv, Node 24.22.3, dependencias ya existentes. Instalar desde Windows vacío: NOT_RUN. No activar venv ni cambiar políticas globales.

## 1. Terminal de comprobación: identidad y estado

Prerrequisito: AWS CLI y perfil opendss-deployer ya autenticado. Ejecute:

```powershell
Set-Location C:/Universidad/Monitoria/DT_OpenDSS_cloud
git status --short --branch
git log -1 --format='%H %cI %s'
./scripts/check_opendss_aws_readonly.ps1 -Profile opendss-deployer -Region us-east-2 -Stack opendss-thesis-main -Output data/runtime/cloud_validation/aws_readonly_user.json
Get-FileHash data/runtime/cloud_validation/aws_readonly_user.json -Algorithm SHA256
```

EJECUTADO_AWS: se comprobó el mismo wrapper con salida aws_readonly_final.json. Solo invoca STS y operaciones describe/list, además de GET público. La identidad de cuenta/ARN no se imprime; no lee Secrets Manager ni credenciales AWS para incluirlas en reportes. Si el perfil expiró, autentíquese localmente con su mecanismo habitual y repita la lectura; no modifique IAM. BLOCKED/exit2 exige detener pruebas mutantes.

Resultado real: CREATE_COMPLETE, API desired/running 1/1, workers 3/3, sin pendientes. Se comparan contra DesiredCount, no se exige siempre tres. Se lee cada task definition activa y el digest de cada contenedor RUNNING, contrastado con ECR. API revisión 13, worker revisión 12, tags f55c582. El tag coincide con el manifiesto local, pero un manifiesto del PC aislado no demuestra qué ejecuta ECS. La evidencia indica identidad de imágenes en un instante, no atestación criptográfica del código fuente.

Origen confirmado: https://d25wustiq9433y.cloudfront.net. No sustituir por el CloudFront histórico ni por direcciones privadas de Fargate. El comprobador no utiliza deploy_cloud.ps1 ni destroy_cloud.ps1.

## 2. Configuración privada de DERMS

Prerrequisito: cuenta de OpenDSS Cloud. El usuario creó `C:/Universidad/Maestria/DERMS_TKG_reliability/secrets/opendss.local.json`; la autenticación real pasó. Contiene base_url, username y password. No copie ese archivo a Git ni al navegador. No se muestran sus valores. Si necesita crearlo en otra máquina, use esos nombres de campo con su cuenta y la URL anterior; los ejemplos no son contraseñas utilizables.

En la terminal desde la que iniciará DERMS:

```powershell
Set-Location C:/Universidad/Maestria/DERMS_TKG_reliability
$env:MOTOR_REPO='C:/Universidad/Monitoria/DT_OpenDSS_cloud'
$env:DERMS_RESEARCH_REMOTE_ENABLED='true'
$env:DERMS_RESEARCH_REMOTE_ALLOWED_ORIGIN='https://d25wustiq9433y.cloudfront.net'
$env:DERMS_DEPLOYMENT_EVIDENCE='C:/Universidad/Monitoria/DT_OpenDSS_cloud/data/runtime/cloud_validation/aws_readonly_user.json'
.venv/Scripts/python.exe -m scripts.remote_probe
```

EJECUTADO_AWS con el mismo origen y evidencia final. Esperado HEALTHY, AUTH_SUCCESS y research_ieee13 en catálogo. Sin flag, investigación remota queda bloqueada por defecto. Se conserva HTTP local para las pruebas anteriores. El permiso usa hostname exacto/HTTPS/443, no sufijos o comodines. Rechaza userinfo, query, fragmentos, path base y redirecciones; no desactiva TLS. Nunca acepta una URL libre del formulario.

El origen público y los digests pueden mostrarse en UI. Contraseña, token y cookies permanecen en backend. El JWT se renueva en lecturas cuando caduca; un POST no se reenvía por una respuesta perdida. Si 401/403, revise cuenta/rol/configuración sin deshabilitar autenticación.

## 3. Lectura sola antes de crear sesiones

```powershell
.venv/Scripts/python.exe -m scripts.smoke_research_aws --read-only --output data/runtime/cloud_validation/user_readonly_01
Get-Content data/runtime/cloud_validation/user_readonly_01/journal.json
```

EJECUTADO_AWS en native_readonly_20261204. Esperado READ_ONLY_PASS, session_id/job_id nulos. Verifica catálogo autenticado y rutas research/v1 sin crear contexto ni simular. Use un directorio nuevo cada vez: los scripts se niegan a sobrescribir evidencia. La salud y el esquema por sí solos todavía no validan física.

## 4. Prueba física acotada

```powershell
.venv/Scripts/python.exe -m scripts.smoke_research_aws --output data/runtime/cloud_validation/user_native_01
Get-Content data/runtime/cloud_validation/user_native_01/journal.json
Get-Content data/runtime/cloud_validation/user_native_01/physical_summary.json
Get-FileHash data/runtime/cloud_validation/user_native_01/study_request.json -Algorithm SHA256
```

EJECUTADO_AWS: native_20261204_02, job 4d1d0eaf-a9c1-428d-8d83-26b4c12b671d, 8.5 s de pared. Esperado AWS_NATIVE_SMOKE_PASS/exit0. El StudySpec se valida con las clases del motor: 1 h, 30 min, inicio experimental 2025-01-01T00:00:00-05:00, demanda0.6, Storage.area_b +10/-10 kW nativos. Se descubren bus y recurso desde preflight. No se usa una batería ficticia local.

Resultados: 420 → 414.4736757469942 → 418.9861754286775 kWh; diferencia neta no nula por eficiencia/pérdidas. Observados +10.0000160807 y −9.99999932986 kW. Se validan dos pasos convergentes, líneas/transformadores, continuidad SOC, paginación de un paso por página y que GET no cambia la sesión base. El mismo comando/cuerpo conserva job_id; cuerpo distinto recibe409. Cliente separado sin cookie recibe401 en auth/me.

COMPLETED es término de ejecución; operational_status indica factibilidad. Una hora no permite envejecimiento anual: full_calendar_year=false y exposición de ventana. Los índices de tasas base siguen siendo anuales. No extrapole esta prueba a 8760 h.

Si la respuesta de un POST se pierde, el journal conserva UUID/spec hash/session/job conocidos y RECONCILIATION_REQUIRED. No repita el script en otra carpeta para intentar el mismo comando: consulte primero el ID. Una sesión propia se elimina solo cuando no hay trabajo incierto. No se toca infraestructura.

## Seguridad y costos

`git ls-files secrets` detectó en el motor los archivos seguidos secrets/aws/opendss-deployer_credentials.csv y secrets/aws/passwords.txt. No se inspeccionaron sus valores. Si contienen credenciales reales, deben revocarse/rotarse y sanearse del historial antes de nuevas publicaciones. No se borraron ni se modificó IAM. DERMS conserva fuera del commit el cambio previo del usuario en secrets/opendss.example.json.

ECS/Fargate, ALB, CloudFront, EFS, CloudWatch, ECR y almacenamiento pueden seguir generando costos mientras el stack esté activo. Este procedimiento agrega estudios acotados al stack existente; no crea infraestructura. Las lecturas y simulaciones no equivalen a apagar la nube. Una eventual eliminación del stack/EFS requiere decisión independiente y exportación previa de modelos/evidencia; no se ejecutó.

La cartera y el preflight cloud requieren además evidencia ECS/ECR válida y del mismo origen, con antigüedad máxima predeterminada de una hora. Si falta o caducó, DEPLOYMENT_UNVERIFIED/412 bloquea la creación de contextos. Repita la lectura del paso1 y actualice DERMS_DEPLOYMENT_EVIDENCE; no invente un SHA en la configuración.
