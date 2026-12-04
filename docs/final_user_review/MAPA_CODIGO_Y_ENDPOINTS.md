# Mapa de código y endpoints verificados

Raíces absolutas: C:\Universidad\Monitoria\DT_OpenDSS_cloud y C:\Universidad\Maestria\DERMS_TKG_reliability. Estados de uso derivados de importaciones/endpoints/tests, no de cobertura completa de producción. No se marca NO_USADO_VERIFICADO sin evidencia suficiente; no se retiró código por intuición.

## MOTOR módulos

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\auth.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\jobs.py; services\api_manager\main.py; services\simulation_worker\security.py; services\api_manager\auth\dependencies.py; services\api_manager\auth\jwt.py; services\api_manager\auth\routes.py; services\api_manager\auth\users.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\platform\settings.py; services\api_manager\security\routes.py; services\api_manager\api\routes\interactive.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\errors.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\__init__.py; packages\simulation_core\engine.py; packages\simulation_core\research.py; packages\simulation_core\topology_catalog.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\custom_models.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\api\routes\interactive.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\execution.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\interactive.py; packages\contracts\results.py; packages\contracts\worker_api.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\execution\factory.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\execution\__init__.py; services\api_manager\orchestration\container.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py.

- Línea 48: `prepare_session(self)` -> ExecutorSessionInfo.
- Línea 57: `submit(self, job, progress_handler)` -> SimulationResult.
- Línea 64: `status(self, job_id)` -> JobStatus.
- Línea 70: `cancel(self, job_id)` -> JobStatus.
- Línea 76: `session_info(self, session_id)` -> ExecutorSessionInfo.
- Línea 82: `close_session(self, session_id)` -> None.
- Línea 88: `interactive(self, session_id, command)` -> WorkerInteractiveReply.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\interactive.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\execution.py; packages\simulation_core\engine.py; packages\simulation_core\research.py; services\api_manager\main.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\api\routes\interactive.py.

- Línea 27: `limit_steps(self)` -> 'InteractiveStart'.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\jobs.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\execution.py; packages\contracts\progress.py; packages\contracts\results.py; packages\contracts\worker_api.py; packages\contracts\__init__.py; packages\simulation_core\research.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\platform\settings.py.

- Línea 62: `validate_simulation_configuration(self)` -> 'SimulationJob'.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\model_catalog.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\simulation_core\model_catalog.py; packages\simulation_core\topology_catalog.py; services\api_manager\api\routes\models.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\models.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\execution.py; packages\contracts\interactive.py; packages\contracts\jobs.py; packages\contracts\ports.py; packages\contracts\research.py; packages\contracts\results.py; packages\contracts\worker_api.py; packages\simulation_core\engine.py; packages\simulation_core\model_catalog.py; packages\simulation_core\topology_catalog.py; services\api_manager\main.py; services\simulation_worker\executor.py.

- Línea 121: `validate_numeric_values(cls, values)` -> object.
- Línea 132: `validate_profile_values(self)` -> 'QSTSSolveRequest'.
- Línea 155: `to_config(self)` -> 'QSTSConfig'.
- Línea 183: `validate_type_configuration(self)` -> 'SolveRequest'.
- Línea 223: `total_steps(self)` -> int.
- Línea 231: `validate_profile(self)` -> 'QSTSConfig'.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\ports.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 12: `identity(self)` -> int.
- Línea 15: `solve(self, session_id, topology)` -> SolveResponse.
- Línea 18: `solve_qsts(self, config, progress_callback)` -> QSTSResult.
- Línea 25: `set_load_multiplier(self, load_multiplier)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\progress.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\execution.py; packages\contracts\models.py; packages\contracts\ports.py; packages\contracts\__init__.py; packages\simulation_core\engine.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\simulation_worker\settings.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\reliability.py

USADO. Propiedades/zonas -> DoReliabilityCalc/índices/faltantes; conserva y restaura tasas.

Invocadores/referencias estáticas: packages\contracts\interactive.py; packages\simulation_core\engine.py; packages\simulation_core\reliability.py; packages\simulation_core\research.py; services\simulation_worker\executor.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\api\routes\interactive.py; tests\test_interactive_qsts.py; tests\test_physical_storage_transformer.py; tests\test_reliability_native.py; tests\test_research_studies.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\research.py

USADO. Query/StudySpec o HTTP -> estudios/series/evidencia; contrato aditivo.

Invocadores/referencias estáticas: packages\contracts\interactive.py; packages\contracts\model_catalog.py; packages\simulation_core\research.py; packages\simulation_core\research_stress.py; services\simulation_worker\executor.py; services\api_manager\api\routes\interactive.py; tests\test_research_studies.py.

- Línea 57: `aligned(self)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\results.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\execution.py; packages\contracts\interactive.py; packages\contracts\__init__.py; packages\simulation_core\engine.py; services\simulation_worker\executor.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\platform\metrics.py; services\api_manager\api\routes\interactive.py; services\api_manager\api\routes\simulations.py.

- Línea 42: `validate_result_payload(self)` -> 'SimulationResult'.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\version.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\jobs.py; packages\contracts\models.py; packages\contracts\progress.py; packages\contracts\reliability.py; packages\contracts\results.py; packages\contracts\__init__.py; packages\simulation_core\engine.py; packages\simulation_core\research.py; services\api_manager\main.py; services\simulation_worker\executor.py; services\simulation_worker\main.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\worker_api.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\simulation_worker\main.py; services\api_manager\execution\remote_executor.py.

- Línea 36: `from_executor_info(cls, info)` -> 'WorkerSessionInfo'.
- Línea 49: `to_executor_info(self)` -> ExecutorSessionInfo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\custom_dss.py

USADO. En MOTOR valida importación; en DERMS genera ZIP de ensayo anterior. No son la misma función.

Invocadores/referencias estáticas: services\simulation_worker\executor.py.

- Línea 46: `_tokens(line)` -> list[str].
- Línea 60: `_named_values(tokens)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 78: `_value(values)` -> str.
- Línea 93: `_file_reference(workspace, directory, values, extensions)` -> Path.
- Línea 102: `_quote_path(path)` -> str.
- Línea 109: `_properties(tokens, element, workspace, directory)` -> str.
- Línea 148: `custom_model_commands(workspace, master)` -> list[str]. Expand local includes and send only checked circuit commands to AltDSS.
- Línea 153: `read_script(script, active)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\engine.py

USADO. DSS/configuración -> estado eléctrico; invocado por executor; única física nativa.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\execution.py; packages\contracts\jobs.py; packages\contracts\models.py; packages\contracts\reliability.py; packages\simulation_core\research.py; services\simulation_worker\executor.py; services\api_manager\orchestration\simulation_service.py; tests\test_interactive_qsts.py; tests\test_physical_storage_transformer.py; tests\test_qsts_engine.py; tests\test_reliability_native.py.

- Línea 40: `_complex_values(raw)` -> list[ComplexValue].
- Línea 58: `_percentile(values, percentile)` -> float.
- Línea 90: `__init__(self, topology_path, load_multiplier)` -> None.
- Línea 123: `identity(self)` -> int. Python identity used only by automated isolation tests.
- Línea 128: `load_multiplier(self)` -> float.
- Línea 131: `set_load_multiplier(self, load_multiplier)` -> None.
- Línea 134: `set_storage_power(self, element, bus, kw)` -> StorageResult.
- Línea 161: `model_summary(self, topology)` -> ModelSummary.
- Línea 176: `_terminals(self, obj, buses)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 192: `close(self)` -> None. Release the native circuit before the session is removed.
- Línea 197: `solve(self, session_id, topology)` -> SolveResponse.
- Línea 240: `begin_qsts(self, config, process)` -> QSTSSequence. Initialize daily mode once. Subsequent steps retain the solution and controls.
- Línea 250: `advance_qsts(self, sequence)` -> QSTSStepResult.
- Línea 359: `advance_interactive(self, sequence)` -> InteractiveStepResult.
- Línea 366: `branch_catalog(self)` -> tuple[list[NetworkBranch], dict[str, str]].
- Línea 392: `switch_state(self, element)` -> SwitchState.
- Línea 405: `operate_switch(self, element, action)` -> SwitchState.
- Línea 415: `solve_qsts(self, config, progress_callback)` -> QSTSResult. Run QSTS steps on this engine's already-loaded OpenDSS context.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\model_catalog.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\simulation_core\topology_catalog.py; services\api_manager\api\routes\models.py.

- Línea 16: `builtin_models(networks_root)` -> dict[str, BuiltinModel].

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\qsts_profiles.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\simulation_core\engine.py; tests\test_qsts_engine.py.

- Línea 37: `synthetic_mixed_daily_profile(step_count, step_minutes)` -> list[float]. Generate a deterministic linearly interpolated daily profile.
- Línea 64: `qsts_profile(profile_source, step_count, step_minutes, load_multiplier)` -> list[float] | None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\reliability.py

USADO. Propiedades/zonas -> DoReliabilityCalc/índices/faltantes; conserva y restaura tasas.

Invocadores/referencias estáticas: packages\contracts\interactive.py; packages\simulation_core\engine.py; packages\simulation_core\research.py; services\simulation_worker\executor.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\api\routes\interactive.py; tests\test_interactive_qsts.py; tests\test_physical_storage_transformer.py; tests\test_reliability_native.py; tests\test_research_studies.py.

- Línea 13: `model_reliability_inputs(ctx)` -> sin anotación; revisar contrato/return del cuerpo. Read compiled properties, including Redirect/Compile; fail closed on defaults.
- Línea 60: `evaluate_reliability(ctx, data)` -> ReliabilityResult.
- Línea 67: `missing(reason)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\research.py

USADO. Query/StudySpec o HTTP -> estudios/series/evidencia; contrato aditivo.

Invocadores/referencias estáticas: packages\contracts\interactive.py; packages\contracts\model_catalog.py; packages\contracts\research.py; packages\simulation_core\research_stress.py; services\simulation_worker\executor.py; services\api_manager\api\routes\interactive.py; tests\test_research_studies.py.

- Línea 33: `storage_state(engine)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 52: `preflight(engine)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 159: `__init__(self, root)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 164: `query(self, session_id, runtime, command)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 273: `_public(job)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 276: `_execute(self, job, runtime, spec)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 461: `cancel_session(self, session_id)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\research_stress.py

USADO. Utilización/hot-spot -> exposición, FAA/FEQ/tasas con unidades y calendario.

Invocadores/referencias estáticas: packages\simulation_core\research.py; services\api_manager\api\routes\interactive.py; tests\test_research_studies.py.

- Línea 22: `annual_hours(start)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 34: `faa(hotspot_c)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 40: `adjusted_line_rate(base, increment_integral, year_hours, length_unit)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 46: `transformer_rate(base, trace, dt, year_hours)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 69: `line_increment(utilization, dt, policy)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\thermal_history.py

USADO. Explicit, dimensionally bounded stress accounting; no thermal model is implied.

Invocadores/referencias estáticas: services\api_manager\api\routes\interactive.py; tests\test_reliability_native.py; tests\test_thermal_history.py.

- Línea 49: `evaluate_stress(data)` -> AssetStressHistory. Apply a caller-supplied linear exposure factor, not a native DSS result.
- Línea 71: `stress_from_qsts(steps)` -> sin anotación; revisar contrato/return del cuerpo. Derive exposure from confirmed, consecutive OpenDSS line observations.
- Línea 27: `validate_horizon_and_calibration(self)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\topology_catalog.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\simulation_worker\topology_resolver.py; tests\test_interactive_qsts.py.

- Línea 16: `resolve_builtin_topology(name)` -> Path.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\audit_research_source.py

USADO. Local DOCX structural audit. Never uploads manuscript contents.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 11: `main()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 25: `ast(n)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\build_research_case.py

USADO. Build an explicitly assumed research overlay on the provisioned public IEEE13.

No original test feeder files are edited. This is not TYN_201 or paper replication.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 20: `profile(year, minutes)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 41: `main()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\import_research_manifest.py

USADO. Validate original DSS/profile bundles without changing simulation code.

The model must pass the existing untrusted-DSS validator. No model is executed by
this importer. Use the existing authorized /models/custom ZIP endpoint to publish it.

Invocadores/referencias estáticas: tests\test_research_studies.py.

- Línea 18: `validate_bundle(manifest_path)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\replay_stress_sensitivity.py

USADO. Native annual post-evaluation from recorded QSTS; explicit policy sensitivity.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 21: `replay(folder)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\run_research_evidence.py

USADO. Sequential public-feeder scenarios, full calendar, canonical native evidence.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 23: `main()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\api\routes\interactive.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\execution.py; packages\contracts\interactive.py; packages\simulation_core\engine.py; packages\simulation_core\research.py; services\api_manager\main.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py.

- Línea 90: `research_call(session_id, query, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 102: `research_preflight(session_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 107: `research_capabilities(session_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 112: `research_storage(session_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 117: `research_start(session_id, spec, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 122: `research_status(session_id, job_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 127: `research_cancel(session_id, job_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 132: `research_stress(session_id, job_id, user)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 138: `research_series(session_id, job_id, user, asset_id, after_step, limit)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 145: `reliability(session_id, command, user)` -> ReliabilityResult.
- Línea 153: `storage(session_id, element, command, user)` -> StorageResult.
- Línea 158: `thermal_history(session_id, request, user)` -> AssetStressHistory.
- Línea 172: `start(session_id, request, user)` -> InteractiveState.
- Línea 177: `state(session_id, user)` -> InteractiveState | None.
- Línea 183: `step(session_id, command, user)` -> InteractiveStepResponse.
- Línea 188: `run(session_id, command, user)` -> InteractiveState.
- Línea 193: `pause(session_id, command, user)` -> InteractiveState.
- Línea 198: `resume(session_id, command, user)` -> InteractiveState.
- Línea 203: `interval(session_id, command, user)` -> InteractiveState.
- Línea 208: `mode(session_id, command, user)` -> InteractiveState.
- Línea 213: `stop(session_id, command, user)` -> InteractiveState.
- Línea 218: `restart(session_id, command, user)` -> InteractiveState.
- Línea 223: `results(session_id, user, after_step, run_id)` -> list[InteractiveStepResult].
- Línea 234: `network(session_id, user, run_id)` -> list[NetworkBranch].
- Línea 243: `switches(session_id, user)` -> list[SwitchState].
- Línea 248: `switch_state(session_id, element, user)` -> SwitchState.
- Línea 257: `operate_switch(session_id, element, command, user)` -> SwitchOperation.
- Línea 264: `history(session_id, user, run_id, limit)` -> list[SwitchOperation].
- Línea 273: `participants(session_id, user)` -> list[Participant].
- Línea 278: `set_participant(session_id, username, request, user)` -> Participant.
- Línea 292: `remove_participant(session_id, username, user)` -> None.
- Línea 48: `get_route_handler(self)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 51: `translate_errors(request)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\execution\factory.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\jobs.py; packages\contracts\models.py; packages\contracts\progress.py; packages\contracts\reliability.py; packages\contracts\research.py; packages\contracts\results.py; packages\simulation_core\engine.py; services\simulation_worker\executor.py; services\api_manager\orchestration\container.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py.

- Línea 5: `build_simulation_executor()` -> SimulationExecutor.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\execution\remote_executor.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\api_manager\execution\factory.py; services\api_manager\execution\worker_pool.py; services\api_manager\execution\__init__.py; services\api_manager\api\routes\models.py; services\api_manager\api\routes\simulations.py; tests\test_custom_models.py; tests\test_interactive_qsts.py.

- Línea 41: `__init__(self)` -> None.
- Línea 45: `_client(self)` -> httpx.AsyncClient.
- Línea 56: `prepare_session(self)` -> ExecutorSessionInfo.
- Línea 89: `submit(self, job, progress_handler)` -> SimulationResult.
- Línea 125: `status(self, job_id)` -> JobStatus.
- Línea 135: `cancel(self, job_id)` -> JobStatus.
- Línea 145: `session_info(self, session_id)` -> ExecutorSessionInfo.
- Línea 155: `close_session(self, session_id)` -> None.
- Línea 162: `interactive(self, session_id, command)` -> WorkerInteractiveReply.
- Línea 188: `_raise_prepare_error(self, response)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\execution\worker_discovery.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\api_manager\execution\factory.py; services\api_manager\execution\worker_pool.py; services\api_manager\platform\settings.py; tests\unit\execution\test_worker_discovery.py.

- Línea 11: `endpoints(self)` -> list[str].
- Línea 18: `endpoints(self)` -> list[str].
- Línea 24: `__init__(self)` -> None.
- Línea 40: `endpoints(self)` -> list[str].

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\execution\worker_pool.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\api_manager\execution\factory.py; tests\test_interactive_qsts.py; tests\test_research_studies.py.

- Línea 36: `__init__(self, endpoints)` -> None.
- Línea 57: `_sync_workers(self)` -> list[str].
- Línea 77: `_choose_worker(self, exclude)` -> str.
- Línea 106: `_mark_unhealthy(self, endpoint)` -> None.
- Línea 115: `prepare_session(self)` -> ExecutorSessionInfo.
- Línea 159: `_binding(self, session_id)` -> WorkerBinding.
- Línea 166: `_recoverable(exc)` -> bool.
- Línea 188: `submit(self, job, progress_handler)` -> SimulationResult.
- Línea 259: `status(self, job_id)` -> JobStatus.
- Línea 263: `interactive(self, session_id, command)` -> WorkerInteractiveReply.
- Línea 274: `cancel(self, job_id)` -> JobStatus.
- Línea 278: `session_info(self, session_id)` -> ExecutorSessionInfo.
- Línea 371: `close_session(self, session_id)` -> None.
- Línea 382: `health_probe(self)` -> dict[str, object].
- Línea 413: `metrics_snapshot(self)` -> dict[str, object].

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\executor.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\errors.py; packages\contracts\execution.py; packages\contracts\worker_api.py; services\simulation_worker\main.py; services\api_manager\execution\factory.py; services\api_manager\execution\remote_executor.py; services\api_manager\execution\worker_pool.py; services\api_manager\execution\__init__.py; services\api_manager\orchestration\container.py; services\api_manager\orchestration\interactive_service.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\api\routes\interactive.py.

- Línea 85: `__init__(self)` -> None.
- Línea 110: `prepare_session(self)` -> ExecutorSessionInfo.
- Línea 178: `submit(self, job, progress_handler)` -> SimulationResult.
- Línea 192: `_submit_job(self, runtime, job, progress_handler)` -> SimulationResult.
- Línea 278: `_submit_snapshot(self, runtime, job, cancel_event)` -> SimulationResult.
- Línea 310: `_submit_qsts(self, runtime, job, cancel_event, progress_handler)` -> SimulationResult.
- Línea 408: `status(self, job_id)` -> JobStatus.
- Línea 419: `cancel(self, job_id)` -> JobStatus.
- Línea 445: `session_info(self, session_id)` -> ExecutorSessionInfo.
- Línea 458: `close_session(self, session_id)` -> None.
- Línea 473: `interactive(self, session_id, command)` -> WorkerInteractiveReply.
- Línea 489: `_apply_interactive(self, runtime, command)` -> WorkerInteractiveReply.
- Línea 552: `_require_session(self, session_id)` -> LocalExecutionSession.
- Línea 564: `_session_info(self, runtime)` -> ExecutorSessionInfo.
- Línea 579: `_recycle_if_needed(self, runtime, result)` -> None.
- Línea 324: `progress_callback(step_result, step, total_steps)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\main.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: packages\contracts\jobs.py; packages\simulation_core\custom_dss.py; services\api_manager\orchestration\custom_models.py; tests\test_builtin_models.py; tests\test_collaboration_access.py; tests\test_custom_models.py; tests\test_health.py; tests\test_interactive_qsts.py; tests\test_reference_ieee13.py; tests\test_simulations.py; tests\test_ws_basic.py; tests\security\test_auth.py.

- Línea 53: `health()` -> WorkerHealthResponse.
- Línea 64: `prepare_session(request, _)` -> WorkerSessionInfo.
- Línea 96: `session_info(session_id, _)` -> WorkerSessionInfo.
- Línea 121: `close_session(session_id, _)` -> None.
- Línea 131: `interactive(session_id, command, _)` -> WorkerInteractiveReply.
- Línea 151: `job_status(job_id, _)` -> WorkerJobStatusResponse.
- Línea 176: `cancel_job(job_id, _)` -> WorkerJobStatusResponse.
- Línea 200: `execute_job(request, _)` -> StreamingResponse.
- Línea 207: `event_stream()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 212: `on_progress(progress)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\security.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\api_manager\main.py; services\simulation_worker\main.py; services\api_manager\auth\dependencies.py; services\api_manager\auth\routes.py; services\api_manager\execution\worker_pool.py; services\api_manager\platform\logging_config.py; services\api_manager\platform\settings.py; services\api_manager\security\events.py; services\api_manager\security\routes.py; services\api_manager\api\routes\simulations.py; tests\security\test_proxy_headers.py; tests\security\test_worker_auth.py.

- Línea 12: `require_worker_token(authorization)` -> None.

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\settings.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\api_manager\main.py; services\simulation_worker\executor.py; services\simulation_worker\main.py; services\api_manager\auth\dependencies.py; services\api_manager\auth\routes.py; services\api_manager\execution\factory.py; services\api_manager\execution\worker_pool.py; services\api_manager\orchestration\custom_models.py; services\api_manager\orchestration\simulation_service.py; services\api_manager\platform\settings.py; services\api_manager\security\events.py; services\api_manager\api\routes\simulations.py.


### C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\topology_resolver.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: services\simulation_worker\executor.py.

- Línea 16: `resolve_worker_topology(topology)` -> tuple[Path, Path | None].

### C:\Universidad\Monitoria\DT_OpenDSS_cloud\tests\test_research_studies.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 31: `config()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 41: `test_manuscript_math_units_and_calendar()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 72: `test_original_bundle_import_and_checksum_rejection(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 109: `test_public_preflight_and_multiple_storage_24h(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 181: `test_research_api_worker_pool_and_authorization(lab)` -> sin anotación; revisar contrato/return del cuerpo.

## MOTOR todos los archivos cambiados respecto de d8976f7

Incluye datos/documentos/tests; que un archivo esté cambiado no implica cambio funcional. No se retiraron archivos deliberadamente.

- C:\Universidad\Monitoria\DT_OpenDSS_cloud\.gitattributes
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\data\research\ieee13\Master.dss
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\data\research\ieee13\annual_profile.csv
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\data\research\ieee13\manifest.json
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\release\FINAL_ACCEPTANCE.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\release\OPEN_ISSUES.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\reliability\ENGINE_CONTRACT.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\research\01_SOURCE_AUDIT.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\research\ENGINE_RESEARCH_V1.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\research\evidence\annual_summary.json
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\research\evidence\sensitivity_summary.json
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\research\source_parameters.json
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\validation\GLOBAL_RUFF_DEBT.csv
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\validation\MANUAL_REVIEW_20261203.md
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\docs\validation\manual_review_motor_tests.xml
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\interactive.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\model_catalog.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\contracts\research.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\reliability.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\research.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\packages\simulation_core\research_stress.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\audit_research_source.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\build_research_case.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\import_research_manifest.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\replay_stress_sensitivity.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\scripts\run_research_evidence.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\Dockerfile
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\api\routes\interactive.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\api_manager\execution\remote_executor.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\Dockerfile
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\services\simulation_worker\executor.py
- C:\Universidad\Monitoria\DT_OpenDSS_cloud\tests\test_research_studies.py
## DERMS módulos

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\coupled.py

USADO. API local: ejecutar flujo TKG/MILP + modelos custom IEEE13 QSTS.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\persistence\sqlite_store.py; backend\app\services\coupled_runner.py; backend\app\services\coupled_tkg.py; backend\app\services\evidence_context.py; backend\app\services\explanation.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py.

- Línea 27: `coupled_run(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\dependencies.py

USADO. Servicios compartidos y seguridad local basada en loopback.

Invocadores/referencias estáticas: backend\app\api\coupled.py; backend\app\api\experiments.py; backend\app\api\llm.py; backend\app\api\objectives.py; backend\app\api\reliability.py; backend\app\api\research.py; backend\app\api\sessions.py; backend\app\api\simulations.py; backend\app\api\snapshots.py; backend\app\api\status.py.

- Línea 8: `services(request)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 12: `require_mutation(request)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\experiments.py

USADO. Corridas demostrativas offline separadas de la conexión confirmada.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\simulations.py; tests\test_local_api.py.

- Línea 12: `offline(s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 17: `compare(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 30: `baselines()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\graph.py

USADO. Exploración RDF/CIM, as-of bitemporal y SELECT acotado.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\reliability.py; backend\app\api\simulations.py; backend\app\persistence\sqlite_store.py; backend\app\services\cim_import.py; backend\app\services\coupled_runner.py; backend\app\services\coupled_tkg.py; backend\app\services\evidence_context.py; backend\app\services\experiments.py; backend\app\services\operational_tkg.py; backend\app\services\orchestrator.py; backend\app\services\rdf_store.py.

- Línea 19: `cim()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 24: `asof(run_id, at, known_at)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 43: `sparql(request)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 51: `graph_nodes(run_id, limit)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\llm.py

USADO. Consultas locales LLM; el contexto lo decide el servidor, no el navegador.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\research_smoke.py; backend\app\api\status.py.

- Línea 16: `llm_status()` -> sin anotación; revisar contrato/return del cuerpo. Distingue servicio disponible de modelo efectivamente instalado.
- Línea 22: `llm_explain(request, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 30: `llm_propose(request, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\objectives.py

USADO. Configurable sin reescribir el optimizador; cambios quedan versionados en corridas.

Invocadores/referencias estáticas: backend\app\main.py.

- Línea 17: `get_objective()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 22: `put_objective(objective)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\reliability.py

USADO. Propiedades/zonas -> DoReliabilityCalc/índices/faltantes; conserva y restaura tasas.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\research.py; backend\app\contracts\research.py; backend\app\integrations\reliability_motor.py; backend\app\persistence\sqlite_store.py; backend\app\services\builtin_proxy.py; backend\app\services\evidence_context.py; backend\app\services\reliability_dataset.py; backend\app\services\reliability_evidence.py; backend\app\services\reliability_objective.py; backend\app\services\reliability_runner.py; backend\app\services\reliability_search.py.

- Línea 33: `reliability_run(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 50: `reliability_search(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 115: `reliability_search_status(request_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 125: `reliability_asset_evidence(request_id, asset_id, start, end, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 149: `explain_reliability_search(request_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 175: `persistent_asset_evidence(asset_id, start, end, s)` -> sin anotación; revisar contrato/return del cuerpo. Query one asset across preserved runs in the persistent logical dataset.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\research.py

USADO. Query/StudySpec o HTTP -> estudios/series/evidencia; contrato aditivo.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\research_smoke.py; backend\app\api\reliability.py; backend\app\contracts\research.py; backend\app\integrations\ollama_http.py; backend\app\services\evidence_context.py; backend\app\services\llm_service.py; backend\app\services\research_portfolio.py; backend\app\services\research_rag.py; tests\test_research_portfolio.py.

- Línea 13: `create_portfolio(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 21: `read_portfolio(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 33: `cases(s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 38: `inspect_case(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 48: `import_model(request, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 73: `explain_portfolio(run_id, question, candidate_id, asset_id, start, end, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 96: `portfolio_evidence(run_id, candidate_id, asset_id, start, end, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\sessions.py

USADO. Consulta remota y creación de sesiones, sin eliminar sesiones ajenas.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\integrations\opendss_http.py.

- Línea 16: `models(s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 21: `list_sessions(s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 26: `new_session(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\simulations.py

USADO. Ejecución QSTS remota, historial y verificación eléctrica honestamente diferenciada.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\research.py; backend\app\integrations\opendss_http.py; backend\app\integrations\opendss_ws.py; backend\app\integrations\reliability_motor.py; backend\app\services\electrical_check.py; backend\app\services\research_portfolio.py; backend\app\services\snapshot_runner.py; tests\test_operational_motor_demo.py; tests\test_reliability_real_motor.py; tests\test_snapshot_patch.py; tests\test_upstream_contract.py.

- Línea 18: `get_or_404(store, run_id)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 26: `list_runs(s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 31: `create_run(payload, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 56: `run_detail(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 61: `run_steps(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 66: `dispatch(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 93: `verify(run_id, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\snapshots.py

USADO. Nueva ruta local para snapshots OpenDSS, sin tocar el servicio remoto.

Invocadores/referencias estáticas: backend\app\main.py; tests\test_snapshot_endpoint_patch.py.

- Línea 13: `execute_snapshot(request, s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\status.py

USADO. Estado de OpenDSS independiente de último dato confirmado.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\research_smoke.py; backend\app\api\coupled.py; backend\app\api\llm.py; backend\app\api\reliability.py; backend\app\api\research.py; backend\app\api\simulations.py; backend\app\api\snapshots.py; backend\app\contracts\llm.py; backend\app\contracts\scenario.py; backend\app\integrations\ollama_http.py; backend\app\integrations\opendss_auth.py.

- Línea 14: `status(s)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\contracts\research.py

USADO. Query/StudySpec o HTTP -> estudios/series/evidencia; contrato aditivo.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\research_smoke.py; backend\app\api\reliability.py; backend\app\api\research.py; backend\app\integrations\ollama_http.py; backend\app\services\evidence_context.py; backend\app\services\llm_service.py; backend\app\services\research_portfolio.py; backend\app\services\research_rag.py; tests\test_research_portfolio.py.

- Línea 20: `calendar(self)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 68: `valid(self)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\ollama_http.py

USADO. Hechos/pregunta -> JSON de citas/fallback; nunca órdenes eléctricas.

Invocadores/referencias estáticas: backend\app\research_smoke.py; backend\app\api\llm.py; backend\app\api\reliability.py; backend\app\api\research.py; backend\app\api\status.py; backend\app\services\llm_service.py; tests\test_llm.py; tests\test_ollama_diagnostics_patch.py; tests\test_reliability_search.py; tests\test_research_ollama.py.

- Línea 15: `__init__(self, config, client)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 19: `_base(self)` -> str.
- Línea 35: `_matches(configured, installed)` -> bool.
- Línea 40: `status(self)` -> dict.
- Línea 89: `_chat(self, messages)` -> dict.
- Línea 120: `explain(self, evidence, question)` -> dict.
- Línea 237: `suggest_weights(self, evidence, question, current)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\opendss_auth.py

USADO. Autenticación REST del OpenDSS original; el JWT nunca sale hacia el navegador.

Invocadores/referencias estáticas: backend\app\integrations\opendss_http.py.

- Línea 15: `__init__(self, config)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 20: `token_for(self, client)` -> str.
- Línea 38: `expire(self)` -> None.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\opendss_http.py

USADO. Adaptador de contratos REST QSTS; solo opera tras /health y autenticación.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\research_smoke.py; backend\app\integrations\opendss_ws.py; backend\app\integrations\reliability_motor.py; backend\app\services\coupled_runner.py; backend\app\services\health_monitor.py; backend\app\services\orchestrator.py; backend\app\services\reliability_runner.py; backend\app\services\snapshot_runner.py; backend\app\services\ws_recovery.py; tests\test_health_freeze.py; tests\test_local_api.py.

- Línea 13: `__init__(self, code, message)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 19: `__init__(self, config, client)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 29: `health(self)` -> dict.
- Línea 41: `_get_token(self)` -> str.
- Línea 49: `request(self, method, path)` -> dict | list.
- Línea 68: `checked(self, method, path)` -> dict | list.
- Línea 74: `models(self)` -> dict | list.
- Línea 77: `sessions(self)` -> dict | list.
- Línea 80: `create(self, topology)` -> dict.
- Línea 85: `solve(self, session_id, payload)` -> dict.
- Línea 90: `results(self, session_id)` -> dict.
- Línea 93: `detail(self, session_id)` -> dict.
- Línea 96: `aclose(self)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\opendss_ws.py

USADO. Suscripción WSS con el subprotocolo JWT implementado por la API original.

Invocadores/referencias estáticas: backend\app\services\orchestrator.py; backend\app\services\snapshot_runner.py; backend\app\services\ws_recovery.py; tests\test_upstream_contract.py.

- Línea 10: `websocket_url(base_url, session_id)` -> str.
- Línea 16: `connect_ws(remote, session_id)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\reliability_motor.py

USADO. Typed calls for the experimentally verified OpenDSS interactive contract.

Invocadores/referencias estáticas: backend\app\api\research.py; backend\app\services\reliability_runner.py; backend\app\services\research_portfolio.py; tests\test_reliability_integration.py.

- Línea 9: `motor_kw(derms_battery_kw)` -> float. DERMS: charge positive; OpenDSS: discharge positive.
- Línea 15: `__init__(self, remote, checkpoint)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 22: `call(self, method, path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 35: `start(self, session, config)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 38: `step(self, session, run, expected)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 42: `restart(self, session, run)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 45: `stop(self, session, run)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 48: `set_storage(self, session, run, expected, element, bus, battery_kw)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 53: `history(self, session, request)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 56: `evaluate(self, session, run, inputs)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\main.py

USADO. FastAPI local que enlaza el laboratorio con OpenDSS Cloud sin modificarlo.

Invocadores/referencias estáticas: backend\app\research_smoke.py; backend\app\services\reliability_evidence.py; tests\test_local_api.py; tests\test_operational_motor_demo.py; tests\test_reliability_real_motor.py; tests\test_snapshot_endpoint_patch.py.

- Línea 41: `lifespan(app)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 72: `prevent_exposure(request, call_next)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 80: `remote_error_handler(_request, exc)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 113: `home()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\research_smoke.py

USADO. Isolated local HTTP laboratory; does not read local credential files.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 8: `create_app()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 37: `local_token()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 49: `health()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 53: `status()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 61: `frontend()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\ausgrid.py

USADO. Contrato CSV normalizado con potencia media, zona horaria y SHA256.

Invocadores/referencias estáticas: backend\app\api\coupled.py; backend\app\api\simulations.py; backend\app\contracts\scenario.py; backend\app\services\experiments.py; backend\app\services\tkg_builder.py; tests\test_ausgrid.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py; tests\test_dispatch.py; tests\test_qsts_flow.py; tests\test_tkg.py.

- Línea 13: `parse_profile(path)` -> dict.
- Línea 46: `default_profile()` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\baselines.py

USADO. Comparación B0 temporal relacional vs B1 RDF estático vs B2 TKG RDF.

Invocadores/referencias estáticas: backend\app\api\experiments.py; tests\test_baselines.py.

- Línea 14: `compare_baselines()` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\builtin_proxy.py

LEGACY_COMPATIBLE. Plan agregado -> LoadMult en ruta antigua; LEGACY, no Storage físico.

Invocadores/referencias estáticas: backend\app\api\coupled.py; backend\app\services\coupled_runner.py; tests\test_builtin_proxy.py.

- Línea 18: `proxy_multipliers(profile, scenario, reference_qsts, dispatch_rows)` -> tuple[list[float], dict]. Translate net-power *assumptions* into feeder-wide load multipliers.
- Línea 106: `fixed_policy_rows(profile, scenario)` -> list[dict]. Same PV and fixed flexible demand as the non-optimized cost baseline.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\cim_import.py

USADO. Importa el RDF/XML CIM100 auténtico aportado por el usuario.

Invocadores/referencias estáticas: backend\app\api\graph.py; backend\app\api\reliability.py; backend\app\api\status.py; backend\app\services\tkg_builder.py; tests\test_reliability_search.py; tests\test_tkg.py.

- Línea 13: `load_cim()` -> Graph.
- Línea 20: `cim_catalog()` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\comparisons.py

USADO. Diferencia optimización vs control y comparación temporal RDF/SQL sin atribuciones falsas.

Invocadores/referencias estáticas: backend\app\api\simulations.py; backend\app\services\coupled_runner.py; backend\app\services\experiments.py.

- Línea 6: `baseline(profile, scenario, objective)` -> dict.
- Línea 39: `compare_dispatch(profile, scenario, objective, dispatch)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\constraints.py

USADO. Verificación independiente SOC, balance, eficiencia y programación flexible.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\services\builtin_proxy.py; backend\app\services\coupled_runner.py; backend\app\services\dispatcher.py; backend\app\services\operational_tkg.py; backend\app\services\reliability_runner.py; backend\app\services\research_portfolio.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py; tests\test_dispatch.py; tests\test_reliability_integration.py; tests\test_reliability_search.py.

- Línea 4: `validate_dispatch(rows, scenario)` -> list[str].

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\coupled_runner.py

LEGACY_COMPATIBLE. Ensayo antiguo custom/proxy -> comparación; invocado por api/coupled y tests.

Invocadores/referencias estáticas: backend\app\api\coupled.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py.

- Línea 29: `check_electrical(results, scenario)` -> dict. Comprueba convergencia y límites en los valores agregados retornados por OpenDSS.
- Línea 53: `compare_remote(baseline, optimized, scenario)` -> dict.
- Línea 97: `__init__(self)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 103: `_upload_model(self, package)` -> str. Sube ZIP + valida master en worker; no modificar el OpenDSS original.
- Línea 127: `_remote_qsts(self, job_id, profile, scenario, objective, package, label)` -> dict.
- Línea 146: `_builtin_qsts(self, job_id, profile, scenario, objective, label, multipliers)` -> dict. Use existing builtin IEEE13 only, with the upstream QSTS REST/WSS flow.
- Línea 175: `_execute_builtin_proxy(self, job_id, profile, scenario, objective, resource_scale, events)` -> None. Execute baseline, optimized MILP and repeat QSTS as a *load proxy*.
- Línea 280: `execute(self, job_id, profile, scenario, objective)` -> None. Proxy IEEE13 integrado por defecto; DSS custom es explícitamente opcional.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\coupled_tkg.py

LEGACY_COMPATIBLE. Prueba semántica: enlaza evidencia de restricciones, decisiones y QSTS verificado.

Invocadores/referencias estáticas: backend\app\services\coupled_runner.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py.

- Línea 14: `build_coupled_graph(run, operational, report)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\custom_dss.py

LEGACY_COMPATIBLE. En MOTOR valida importación; en DERMS genera ZIP de ensayo anterior. No son la misma función.

Invocadores/referencias estáticas: backend\app\api\coupled.py; backend\app\services\coupled_runner.py; backend\app\services\electrical_check.py; tests\test_coupled_tkg.py.

- Línea 23: `_number(value)` -> str.
- Línea 30: `_shape(name, multipliers, minutes)` -> str.
- Línea 39: `_baseline_rows(profile, scenario)` -> list[dict].
- Línea 55: `build_dispatch_zip(profile, scenario, dispatch, destination)` -> dict. Construye un ZIP ejecutable con circuitos DSS, LoadShape, Storage, PV y Load.
- Línea 185: `build_reference_zip(destination)` -> Path. Compatibilidad con la función anterior: circuito sin recursos añadidos.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\dispatcher.py

USADO. Perfil/contextos -> MILP energético PLANNED; no flujo de carga.

Invocadores/referencias estáticas: backend\app\api\simulations.py; backend\app\services\coupled_runner.py; backend\app\services\experiments.py; backend\app\services\reliability_runner.py; backend\app\services\reliability_search.py; backend\app\services\research_portfolio.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py; tests\test_dispatch.py; tests\test_reliability_search.py; tests\test_research_portfolio.py; tests\test_tkg.py.

- Línea 24: `tariff(scenario, index)` -> float.
- Línea 35: `optimize(profile, scenario, objective, operational_context)` -> dict.
- Línea 53: `at(step, key)` -> int.
- Línea 62: `add_constraint(terms, lb, ub)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\electrical_check.py

USADO. Matriz explícita de capacidad real de la API; no falsificar validación BESS.

Invocadores/referencias estáticas: backend\app\api\simulations.py; backend\app\api\status.py.

- Línea 4: `capability()` -> dict.
- Línea 15: `verify_dispatch(_run)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\evidence_context.py

USADO. Contexto RAG verificable: SQL y RDF de la corrida, nunca memoria inventada del modelo.

Invocadores/referencias estáticas: backend\app\api\llm.py; backend\app\services\llm_service.py; tests\test_evidence_patch.py.

- Línea 17: `_safe_run_path(run_id)` -> Path.
- Línea 25: `build_context(run, step, store)` -> dict. Evidencia acotada con referencias; no afirma que el TKG haya optimizado.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\experiments.py

USADO. Servicio para crear escenarios offline, sin alterar último resultado remoto verificado.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\experiments.py; backend\app\api\simulations.py; tests\test_local_api.py.

- Línea 11: `offline_experiment(store, objective)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\explanation.py

USADO. Explicación determinista que distingue simulación remota de despacho local.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\api\research.py; backend\app\services\evidence_context.py; backend\app\services\llm_service.py; tests\test_llm.py; tests\test_reliability_search.py.

- Línea 6: `evidence_packet(run, step)` -> dict.
- Línea 46: `deterministic_explanation(evidence)` -> str.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\health_monitor.py

USADO. Máquina de estado de conexión: salud, autenticación y degradación WS.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\services\orchestrator.py; backend\app\services\snapshot_runner.py; tests\test_qsts_flow.py; tests\test_snapshot_patch.py.

- Línea 7: `__init__(self, remote)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 13: `check(self, authenticate)` -> dict.
- Línea 25: `require_healthy(self)` -> None.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\llm_service.py

USADO. Construcción de contexto RDF/SQL y explicación Ollama con alternativa determinista.

Invocadores/referencias estáticas: backend\app\api\llm.py.

- Línea 8: `explain(run, question, step, store)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\objective_registry.py

USADO. Términos energéticos -> coeficientes/desglose; usado por dispatcher/comparisons.

Invocadores/referencias estáticas: backend\app\services\comparisons.py; backend\app\services\dispatcher.py; tests\test_objectives.py.

- Línea 8: `coefficient(obj, term)` -> float.
- Línea 13: `evaluate(obj, values)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\operational_tkg.py

LEGACY_COMPATIBLE. Eventos/perfil -> aserciones temporales y restricciones de recorridos anteriores.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\persistence\sqlite_store.py; backend\app\services\coupled_runner.py; backend\app\services\reliability_runner.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py; tests\test_reliability_search.py.

- Línea 23: `_instant(raw)` -> datetime.
- Línea 30: `build_operational_graph(profile, scenario, events)` -> Graph. Incorpora estados con procedencia y tiempos de vigencia explícitos.
- Línea 80: `operational_asof(graph, at)` -> dict. SPARQL: recupera la única aserción vigente, de forma conservadora.
- Línea 115: `resolve_constraints(profile, scenario, events)` -> tuple[list[dict], Graph].
- Línea 122: `load_events(file)` -> list[dict].
- Línea 130: `save_operational_graph(graph, folder)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\orchestrator.py

USADO. Ciclo salud→auth→REST sesión→WSS→REST solve→GET results→commit atómico.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\coupled.py; backend\app\api\simulations.py; backend\app\services\coupled_runner.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py; tests\test_qsts_flow.py.

- Línea 24: `__init__(self, remote, monitor, manager)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 29: `execute(self, run_id, scenario, profile)` -> None.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\profile_mapper.py

USADO. Mapeo explícitamente modelado del perfil del hogar a multiplicador GLOBAL QSTS.

Invocadores/referencias estáticas: backend\app\services\builtin_proxy.py; backend\app\services\coupled_runner.py; backend\app\services\custom_dss.py; backend\app\services\orchestrator.py; tests\test_ausgrid.py; tests\test_builtin_proxy.py; tests\test_qsts_flow.py.

- Línea 4: `to_multipliers(profile)` -> list[float].

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\qsts_bridge.py

USADO. Traduce eventos WS remoto al canal local sin confundirlos con resultados finales.

Invocadores/referencias estáticas: backend\app\services\orchestrator.py; backend\app\services\snapshot_runner.py.

- Línea 4: `normalize_event(run_id, event)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\rdf_store.py

USADO. Exporta RDF Turtle; usa `oxrdflib` solo si está instalado de forma explícita.

Invocadores/referencias estáticas: backend\app\api\graph.py; backend\app\services\coupled_tkg.py; backend\app\services\evidence_context.py; backend\app\services\sparql_queries.py; backend\app\services\tkg_builder.py; tests\test_tkg.py.

- Línea 8: `load_turtle(path)` -> Graph.
- Línea 15: `save_turtle(graph, path)` -> Path.
- Línea 23: `open_oxigraph(path)` -> sin anotación; revisar contrato/return del cuerpo. Se instala opcionalmente con `pip install -e '.[oxigraph]'`.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\reliability_dataset.py

USADO. One RDF dataset view combining preserved historical graphs and new observations.

Invocadores/referencias estáticas: backend\app\api\reliability.py; tests\test_operational_motor_demo.py; tests\test_reliability_search.py.

- Línea 11: `build_dataset(search_id, search, historical, cim_mapping)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 94: `query_asset_interval(dataset, asset_id, start, end, scenario)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\reliability_evidence.py

USADO. Named RDF graphs for this experimental run; existing graphs remain unchanged.

Invocadores/referencias estáticas: backend\app\persistence\sqlite_store.py; backend\app\services\evidence_context.py.

- Línea 8: `evidence_dataset(run_id, result)` -> Dataset.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\reliability_objective.py

USADO. Valores/pesos/referencias -> score adimensional operativo.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\contracts\research.py; backend\app\services\reliability_search.py; backend\app\services\research_portfolio.py; tests\test_operational_motor_demo.py; tests\test_reliability_integration.py; tests\test_reliability_search.py.

- Línea 11: `reliability_objective(values, references, weights)` -> float. Compatibility name with explicitly migrated operational terms.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\reliability_runner.py

LEGACY_COMPATIBLE. Contrato anterior de un Storage -> orquestación nativa acotada.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\services\reliability_search.py; tests\test_reliability_integration.py; tests\test_reliability_real_motor.py.

- Línea 15: `run_reliability(remote, spec, checkpoint)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 55: `indices(run_id, overrides)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\reliability_search.py

LEGACY_COMPATIBLE. Variantes anteriores -> candidatos filtrados operativamente, no SAIDI en J.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\api\research.py; backend\app\persistence\sqlite_store.py; backend\app\services\evidence_context.py; backend\app\services\research_portfolio.py; backend\app\services\research_rag.py; tests\test_operational_motor_demo.py; tests\test_reliability_real_motor.py; tests\test_reliability_search.py; tests\test_research_portfolio.py.

- Línea 10: `assess_candidate(report, scenario, references, weights)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 90: `select_candidate(candidates)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 95: `search_reliability(remote, spec, references, weights, variants, checkpoint)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\research_portfolio.py

USADO. Inventario/request -> RDF, planes, carteras, filtro físico y selección J.

Invocadores/referencias estáticas: backend\app\api\research.py; backend\app\services\research_rag.py; tests\test_research_portfolio.py.

- Línea 18: `asset_uri(fingerprint, name)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 22: `knowledge_graph(inventory, request, run_id)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 56: `constraints_asof(graph, fingerprint, resource, instant)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 86: `downstream_resources(inventory, target)` -> sin anotación; revisar contrato/return del cuerpo. Connectivity supplied by the motor; no CIM mapping is inferred.
- Línea 110: `resource_plan(resource, request, contexts)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 184: `run_portfolio(remote, store, request)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 390: `assess_portfolio(job, steps, inventory, request, selected, per_resource, control)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 474: `persist_portfolio(store, result)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\research_rag.py

USADO. SQL/RDF persistidos -> hechos por ámbito; no instrucciones libres.

Invocadores/referencias estáticas: backend\app\api\reliability.py; backend\app\api\research.py; backend\app\integrations\ollama_http.py; backend\app\services\evidence_context.py; backend\app\services\llm_service.py; tests\test_research_portfolio.py.

- Línea 12: `sql_claims(result, run_id, candidate_id)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 80: `retrieve(store, run_id, candidate_id, asset_id, start, end)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 189: `render_claims(claims)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\run_manager.py

USADO. Estado provisional/confirmado, canales vivos y señales de eventos limitadas.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\services\orchestrator.py; backend\app\services\snapshot_runner.py; tests\test_qsts_flow.py; tests\test_snapshot_patch.py.

- Línea 10: `__init__(self, store)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 15: `last_good(self)` -> dict | None.
- Línea 19: `broadcast(self, run_id, event)` -> None.
- Línea 29: `subscribe(self, run_id)` -> asyncio.Queue.
- Línea 34: `unsubscribe(self, run_id, q)` -> None.
- Línea 37: `launch(self, run_id, coro)` -> None.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\snapshot_runner.py

USADO. Ejecuta Snapshot IEEE13 remoto; nunca considera validada una consigna BESS local.

Invocadores/referencias estáticas: backend\app\main.py; backend\app\api\snapshots.py; tests\test_snapshot_patch.py.

- Línea 21: `__init__(self, remote, monitor, manager)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 26: `_watch_ws(self, ws, run_id)` -> None. Solo telemetría, nunca comandos. REST es la fuente final de verdad.
- Línea 38: `execute(self, run_id, topology, multiplier)` -> None.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\sparql_queries.py

USADO. Consulta temporal RDF con SPARQL SELECT y controles de tiempo de conocimiento.

Invocadores/referencias estáticas: backend\app\api\graph.py; backend\app\services\evidence_context.py; tests\test_evidence_patch.py; tests\test_security.py; tests\test_tkg.py.

- Línea 13: `query_asof(run_id, at, known_at)` -> list[dict].
- Línea 48: `safe_select(run_id, query)` -> dict.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\tkg_builder.py

USADO. TKG RDF reificado: intervalo, procedencia, tiempo de conocimiento y decisiones.

Invocadores/referencias estáticas: backend\app\api\graph.py; backend\app\api\simulations.py; backend\app\services\coupled_runner.py; backend\app\services\coupled_tkg.py; backend\app\services\evidence_context.py; backend\app\services\experiments.py; backend\app\services\operational_tkg.py; backend\app\services\orchestrator.py; backend\app\services\reliability_dataset.py; backend\app\services\snapshot_runner.py; tests\test_builtin_proxy.py; tests\test_coupled_tkg.py.

- Línea 17: `build_graph(run, profile, dispatch)` -> Path.
- Línea 82: `build_qsts_graph(run, result)` -> Path. TKG de resultados QSTS remotos, sin inferir tiempo de Ausgrid del reloj OpenDSS.
- Línea 123: `build_snapshot_graph(run, data)` -> Path. Evidencia RDF de snapshot eléctrico agregado, no de consignas BESS individuales.

### C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\ws_recovery.py

USADO. Reintento WSS sin reejecutar `/solve` y sin alterar last_good_run.

Invocadores/referencias estáticas: backend\app\services\orchestrator.py.

- Línea 12: `reconnect(remote, session_id, attempts)` -> sin anotación; revisar contrato/return del cuerpo. Restituye solo la suscripción a eventos; la simulación sigue en REST remoto.

### C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\build_iasam_package.py

USADO. Publication evidence from canonical native artifacts; no digest or submission.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 26: `digest(path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 30: `commit(root)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 34: `chart(title, series, xlabel, ylabel, width, height, xlabels)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 73: `architecture()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 132: `main()` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\build_review_code_map.py

USADO. Auditable code map from actual source references and live OpenAPI, not a usage profiler.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 44: `main(cached_openapi)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\run_iasam_http_demo.py

USADO. Actual loopback sockets: independent worker, manager, DERMS processes.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 20: `main()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 95: `get(url)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\validate_ollama_real.py

USADO. Real installed Ollama and persisted SQL/RDF acceptance; never downloads models.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 18: `run(args)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 38: `check(name, packet, question, predicate, api)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\tests\test_research_ollama.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 17: `transport(answer, available)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 42: `test_uncited_or_forged_claims_rejected(reply)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 56: `test_verified_claim_selection_and_injection_is_data()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 69: `test_unavailable_and_missing_data_are_deterministic()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 85: `test_scope_mismatch_rejected_before_model(key, value)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 18: `handle(request)` -> sin anotación; revisar contrato/return del cuerpo.

### C:\Universidad\Maestria\DERMS_TKG_reliability\tests\test_research_portfolio.py

USADO. Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto.

Invocadores/referencias estáticas: Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas..

- Línea 17: `inventory()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 36: `test_persisted_topology_and_temporal_restriction_change_multi_resource_plan(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 70: `test_rag_run_and_candidate_scope_never_returns_other_run(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 102: `test_uncertain_session_creation_is_journalled_without_retry(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 128: `test_tariff_vector_follows_actual_local_clock_over_multiple_days()` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 140: `test_unknown_asset_has_no_unrelated_sql_claims(tmp_path)` -> sin anotación; revisar contrato/return del cuerpo.
- Línea 109: `create(self, case)` -> sin anotación; revisar contrato/return del cuerpo.

## DERMS todos los archivos cambiados respecto de 3ba8c0b

Incluye datos/documentos/tests; que un archivo esté cambiado no implica cambio funcional. No se retiraron archivos deliberadamente.

- C:\Universidad\Maestria\DERMS_TKG_reliability\.dockerignore
- C:\Universidad\Maestria\DERMS_TKG_reliability\.gitattributes
- C:\Universidad\Maestria\DERMS_TKG_reliability\Dockerfile
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\reliability.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\api\research.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\contracts\research.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\integrations\ollama_http.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\main.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\research_smoke.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\dispatcher.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\evidence_context.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\llm_service.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\research_portfolio.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\backend\app\services\research_rag.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\REMOTE_API_CONTRACT.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\ollama\FINAL_SMOKE_WINDOWS.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\01_SOURCE_AUDIT.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\DERMS_FINAL_ACCEPTANCE.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\DERMS_OPEN_ISSUES.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\MOTOR_FINAL_ACCEPTANCE.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\MOTOR_OPEN_ISSUES.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\canonical_annual_results.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\canonical_controlled_results.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\contributions_and_limits.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\derms_pytest.xml
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\evidence_figures.pdf
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\experimental_protocol.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\figure_architecture.svg
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\figure_scenario_comparison.svg
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\figure_storage_soc.svg
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\figure_temporal_stress.svg
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\http_summary.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\motor_pytest.xml
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\paper_reference_only.csv
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\references_verified.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\reproduction_manifest.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\results_summary.csv
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\sensitivity_summary.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\source_parameters.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\EVIDENCE_FOR_DIGEST\verification_results.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\DIGEST_FACT_CHECK.csv
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\DIGEST_SHA256.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\DIGEST_VALIDATION.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\IASAM2027_Digest_Template_Overleaf.pdf
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\IASAM2027_Digest_Template_Word.docx
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\digest.pdf
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\digest.tex
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_DIGEST\references.bib
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_READINESS.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\publication\IASAM2027_evidence.zip
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\release\CONTAINER_REVIEW.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\release\FINAL_ACCEPTANCE.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\release\OPEN_ISSUES.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\validation\OLLAMA_REAL_20261203.md
- C:\Universidad\Maestria\DERMS_TKG_reliability\docs\validation\ollama_real_results.json
- C:\Universidad\Maestria\DERMS_TKG_reliability\frontend\src\main.js
- C:\Universidad\Maestria\DERMS_TKG_reliability\frontend\src\pages\study.js
- C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\build_iasam_package.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\build_review_code_map.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\run_iasam_http_demo.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\scripts\validate_ollama_real.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\tests\test_research_ollama.py
- C:\Universidad\Maestria\DERMS_TKG_reliability\tests\test_research_portfolio.py

## Endpoints actuales leídos de OpenAPI

Las respuestas de ejemplo están en EVIDENCIAS_MANUALES. Manager: JWT/propiedad/roles; worker interno: Bearer. DERMS: loopback y guardas de mutación. Las rutas auth aceptan credenciales exclusivamente servidor/local; no se publican ejemplos de tokens.

- MOTOR GET /health: Health; respuestas 200.
- MOTOR POST /auth/token: Login; respuestas 200,422.
- MOTOR GET /auth/me: Get Me; respuestas 200.
- MOTOR POST /auth/logout: Logout; respuestas 204.
- MOTOR GET /auth/users: List Users; respuestas 200.
- MOTOR GET /admin/security/events: Get Security Events; respuestas 200.
- MOTOR GET /admin/security/summary: Get Security Summary; respuestas 200.
- MOTOR GET /metrics: Consultar métricas internas de rendimiento; respuestas 200.
- MOTOR GET /models: List Models; respuestas 200.
- MOTOR POST /models/upload: Upload Model; respuestas 201,422.
- MOTOR GET /models/custom: List Custom Models; respuestas 200.
- MOTOR GET /models/custom/{model_id}: Custom Model; respuestas 200,422.
- MOTOR POST /models/custom/{model_id}/validate: Validate Model; respuestas 200,422.
- MOTOR GET /models/custom/{model_id}/files/{file_path}: Read Custom File; respuestas 200,422.
- MOTOR PUT /models/custom/{model_id}/files/{file_path}: Update Custom File; respuestas 200,422.
- MOTOR GET /simulations: List Simulations; respuestas 200.
- MOTOR POST /simulations: Create Simulation; respuestas 201,422.
- MOTOR GET /simulations/{session_id}/viewers: List Viewers; respuestas 200,422.
- MOTOR POST /simulations/{session_id}/viewers: Add Viewer; respuestas 200,422.
- MOTOR DELETE /simulations/{session_id}/viewers/{username}: Remove Viewer; respuestas 200,422.
- MOTOR POST /simulations/{session_id}/access-requests: Request Access; respuestas 202,422.
- MOTOR GET /simulations/{session_id}/access-requests: Access Requests; respuestas 200,422.
- MOTOR POST /simulations/{session_id}/access-requests/{username}/approve: Approve Access; respuestas 200,422.
- MOTOR DELETE /simulations/{session_id}/access-requests/{username}: Reject Access; respuestas 204,422.
- MOTOR GET /simulations/{session_id}: Get Simulation; respuestas 200,422.
- MOTOR DELETE /simulations/{session_id}: Delete Simulation; respuestas 204,422.
- MOTOR GET /simulations/{session_id}/results: Get Simulation Results; respuestas 200,422.
- MOTOR POST /simulations/{session_id}/solve: Solve Simulation; respuestas 200,422.
- MOTOR GET /simulations/{session_id}/research/v1/model/preflight: Research Preflight; respuestas 200,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/research/v1/capabilities: Research Capabilities; respuestas 200,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/research/v1/storage/state: Research Storage; respuestas 200,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/research/v1/reliability/scenarios: Research Start; respuestas 202,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/research/v1/scenario-status/{job_id}: Research Status; respuestas 200,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/research/v1/scenario-status/{job_id}/cancel: Research Cancel; respuestas 200,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/research/v1/stress/annual/{job_id}: Research Stress; respuestas 200,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/research/v1/asset-series/{job_id}: Research Series; respuestas 200,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/reliability/evaluate: Reliability; respuestas 200,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/controls/storage/{element}: Storage; respuestas 200,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/thermal-history: Thermal History; respuestas 200,401,403,404,409,422.
- MOTOR GET /simulations/{session_id}/participants: Listar operadores y espectadores de la sesión; respuestas 200,401,403,404,409,422.
- MOTOR PUT /simulations/{session_id}/participants/{username}: Invitar a un usuario o cambiar su rol; respuestas 200,401,403,404,409,422.
- MOTOR DELETE /simulations/{session_id}/participants/{username}: Revocar acceso a un participante; respuestas 204,401,403,404,409,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/start: Inicializar un QSTS interactivo; respuestas 200,401,403,404,409,429,503,422.
- MOTOR GET /simulations/{session_id}/qsts/interactive/state: Consultar tiempo simulado, intervalo real y estado del QSTS; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/step: Forzar un paso individual, incluso en modo automático; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/run: Iniciar la ejecución automática; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/pause: Pausar sin perder el estado eléctrico; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/resume: Reanudar en el modo configurado; respuestas 200,401,403,404,409,429,503,422.
- MOTOR PUT /simulations/{session_id}/qsts/interactive/interval: Cambiar el intervalo entre pasos en segundos reales; respuestas 200,401,403,404,409,429,503,422.
- MOTOR PUT /simulations/{session_id}/qsts/interactive/mode: Elegir avance manual o automático; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/stop: Detener el QSTS y conservar los resultados confirmados; respuestas 200,401,403,404,409,429,503,422.
- MOTOR POST /simulations/{session_id}/qsts/interactive/restart: Reiniciar desde el circuito inicial con un nuevo identificador de ejecución; respuestas 200,401,403,404,409,429,503,422.
- MOTOR GET /simulations/{session_id}/qsts/interactive/results: Consultar los resultados confirmados a partir de un paso; respuestas 200,401,403,404,409,429,503,422.
- MOTOR GET /simulations/{session_id}/qsts/interactive/network: Consultar ramas de líneas y transformadores del circuito; respuestas 200,401,403,404,409,429,503,422.
- MOTOR GET /simulations/{session_id}/controls/switches: Listar interruptores y su estado efectivo en OpenDSS; respuestas 200,401,403,404,409,503,422.
- MOTOR GET /simulations/{session_id}/controls/switches/{element}: Leer el estado efectivo de un interruptor; respuestas 200,401,403,404,409,503,422.
- MOTOR POST /simulations/{session_id}/controls/switches/{element}: Abrir o cerrar un interruptor entre pasos QSTS; respuestas 200,401,403,404,409,503,422.
- MOTOR GET /simulations/{session_id}/controls/history: Consultar las operaciones de interruptores más recientes; respuestas 200,401,403,404,409,503,422.
- DERMS GET /api/status: Status; respuestas 200.
- DERMS GET /api/models: Models; respuestas 200.
- DERMS GET /api/sessions: List Sessions; respuestas 200.
- DERMS POST /api/sessions: New Session; respuestas 200,422.
- DERMS GET /api/runs: List Runs; respuestas 200.
- DERMS POST /api/runs: Create Run; respuestas 202,422.
- DERMS GET /api/runs/{run_id}: Run Detail; respuestas 200,422.
- DERMS GET /api/runs/{run_id}/steps: Run Steps; respuestas 200,422.
- DERMS POST /api/runs/{run_id}/dispatch: Dispatch; respuestas 200,422.
- DERMS POST /api/runs/{run_id}/verify: Verify; respuestas 200,422.
- DERMS POST /api/snapshots: Execute Snapshot; respuestas 202,422.
- DERMS POST /api/coupled-runs: Coupled Run; respuestas 202,422.
- DERMS POST /api/reliability-runs: Reliability Run; respuestas 200,422.
- DERMS POST /api/reliability-search: Reliability Search; respuestas 200,422.
- DERMS GET /api/reliability-search/{request_id}: Reliability Search Status; respuestas 200,422.
- DERMS GET /api/reliability-search/{request_id}/asset-evidence: Reliability Asset Evidence; respuestas 200,422.
- DERMS POST /api/reliability-search/{request_id}/explain: Explain Reliability Search; respuestas 200,422.
- DERMS GET /api/reliability-assets/evidence: Persistent Asset Evidence; respuestas 200,422.
- DERMS POST /api/research/v1/portfolios: Create Portfolio; respuestas 200,422.
- DERMS GET /api/research/v1/portfolios/{run_id}: Read Portfolio; respuestas 200,422.
- DERMS GET /api/research/v1/cases: Cases; respuestas 200.
- DERMS POST /api/research/v1/preflight: Inspect Case; respuestas 200,422.
- DERMS POST /api/research/v1/import-model: Import Model; respuestas 200.
- DERMS POST /api/research/v1/portfolios/{run_id}/explain: Explain Portfolio; respuestas 200,422.
- DERMS GET /api/research/v1/portfolios/{run_id}/evidence: Portfolio Evidence; respuestas 200,422.
- DERMS GET /api/objective: Get Objective; respuestas 200.
- DERMS PUT /api/objective: Put Objective; respuestas 200,422.
- DERMS GET /api/graph/cim: Cim; respuestas 200.
- DERMS GET /api/graph/asof: Asof; respuestas 200,422.
- DERMS POST /api/graph/query: Sparql; respuestas 200,422.
- DERMS GET /api/graph/nodes: Graph Nodes; respuestas 200,422.
- DERMS POST /api/experiments/offline: Offline; respuestas 200.
- DERMS GET /api/experiments/compare: Compare; respuestas 200,422.
- DERMS GET /api/experiments/baselines: Baselines; respuestas 200.
- DERMS GET /api/llm/status: Llm Status; respuestas 200.
- DERMS POST /api/llm/explain: Llm Explain; respuestas 200,422.
- DERMS POST /api/llm/propose: Llm Propose; respuestas 200,422.
- DERMS GET /: Home; respuestas 200.
