# Smoke final Ollama Windows — NOT_RUN con servicio real

Contrato mock y seguridad: tests/test_research_ollama.py. Ninguna instalación,
descarga de modelos ni configuración privada se realizó durante el cierre.
Fuente oficial de instalación: https://docs.ollama.com/windows y
https://github.com/ollama/ollama/blob/main/docs/windows.mdx .

## Preparación por el usuario

Descargar https://ollama.com/download/OllamaSetup.exe y ejecutar el instalador.
Alternativa de comandos (solo cuando el usuario decida instalar/descargar):

```powershell
Invoke-WebRequest https://ollama.com/download/OllamaSetup.exe -OutFile "$env:TEMP/OllamaSetup.exe"
Start-Process -FilePath "$env:TEMP/OllamaSetup.exe" -Wait
ollama --version
# Si no está ya iniciado: ejecutar ollama serve en otra terminal.
ollama pull llama3.2
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Crear secrets/ollama.local.json (ignorado por Git), sin sobrescribir una
configuración existente, con JSON:

```json
{"enabled":true,"base_url":"http://127.0.0.1:11434","model":"llama3.2"}
```

No exponer Ollama a interfaces externas. Reiniciar el backend habitual después
de configurar. Consultar una corrida persistida, no un ID de otro directorio SQLite:

```powershell
$dermsBase = 'http://127.0.0.1:8088'
$studyRun = 'UUID_DE_CORRIDA_GUARDADA'
Invoke-RestMethod "$dermsBase/api/research/v1/portfolios/$studyRun/evidence?candidate_id=B2-all"
Invoke-RestMethod -Method Post "$dermsBase/api/research/v1/portfolios/$studyRun/explain?candidate_id=B2-all"
```

Aceptar solo explicación CITED_CLAIMS_ONLY con IDs existentes, unidades/horizonte
y valores del artefacto SQL/RDF. El modelo selecciona IDs; el backend renderiza
sus valores, no permite que el LLM invente números. Datos ausentes permanecen
NO_DATA/NOT_EVALUATED. UNAVAILABLE/DISABLED devuelve evidencia determinista y
NOT_RUN para generación real. El smoke HTTP aislado usa fixtures y no sustituye
esta prueba con la configuración real del backend.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_research_ollama.py tests/test_research_portfolio.py -q
```

Si el modelo responde con texto libre, IDs falsos o campos extra, la validación
rechaza la respuesta y conserva hechos deterministas. No ejecuta propuestas.
