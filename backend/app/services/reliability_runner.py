"""Experimental, bounded orchestration of real motor commands; no implicit retries."""

from copy import deepcopy
from uuid import UUID

from backend.app.integrations.opendss_http import UpstreamError
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.services.dispatcher import optimize
from backend.app.services.operational_tkg import resolve_constraints


class IncompleteRun(Exception):
    pass


async def run_reliability(remote, spec):
    """Return evidence even when a stage cannot be completed; never claim simulated data."""
    result = {"status": "PARTIAL", "source_kind": "ASSUMED", "stages": [], "scenarios": {}}
    try:
        # Do not allow user supplied arbitrary URL paths or mutate an arbitrary remote server.
        session = str(UUID(spec["session_id"]))
        motor = ReliabilityMotor(remote)
        profile, scenario = spec["profile"], spec["scenario"]
        rows = profile["records"]
        count = len(rows)
        if not 1 <= count <= 48 or count != scenario["time_steps"]:
            raise IncompleteRun("El horizonte debe contener entre 1 y 48 intervalos coherentes.")
        multipliers = spec["engine_load_multipliers"]
        if len(multipliers) != count or any(x <= 0 for x in multipliers):
            raise IncompleteRun("Se requiere un perfil de multiplicadores explícito para el motor.")
        config = {"duration_hours": count * scenario["step_minutes"] / 60,
                  "step_minutes": scenario["step_minutes"], "profile_source": "values",
                  "load_multipliers": multipliers,
                  "execution_mode": "manual", "telemetry": True,
                  "simulation_start": rows[0]["timestamp"]}
        state = await motor.start(session, config)
        run = state["run_id"]
        result["stages"].append("BASELINE_QSTS")
        baseline = []
        for index in range(count):
            reply = await motor.step(session, run, index)
            step = reply["result"]
            if not step.get("converged") or not step.get("assets"):
                raise IncompleteRun("QSTS base sin convergencia o telemetría de líneas.")
            baseline.append(step)
        result["scenarios"]["baseline_qsts"] = baseline
        inputs = deepcopy(spec["reliability_inputs"])
        base_indices = await motor.evaluate(session, run, inputs)
        result["scenarios"]["baseline"] = base_indices
        if base_indices.get("status") != "ZONE_ONLY":
            raise IncompleteRun("No hay datos suficientes para la confiabilidad base.")
        result["stages"].append("RELIABILITY_BASELINE")
        asset = spec["stress_asset"]
        selected = next((x for x in inputs["assets"] if x["element"].casefold() == asset.casefold()), None)
        if selected is None:
            raise IncompleteRun("No hay tasa base para el activo de estrés.")
        history_request = {"run_id": run, "asset_id": asset, "horizon_hours": config["duration_hours"],
                           "lambda_base": selected["fault_rate"], "lambda_unit": spec["lambda_unit"],
                           "increment_per_overload_hour": spec["increment_per_overload_hour"],
                           "calibration_source": spec["calibration_source"]}
        history = await motor.history(session, history_request)
        result["scenarios"]["baseline_stress"] = history
        if history.get("status") != "EVALUATED":
            raise IncompleteRun("El estrés base no dispone de cobertura completa.")
        adjusted = deepcopy(inputs)
        next(x for x in adjusted["assets"] if x["element"].casefold() == asset.casefold())["fault_rate"] = history["lambda_adjusted"]
        degraded = await motor.evaluate(session, run, adjusted)
        result["scenarios"]["degraded"] = degraded
        if degraded.get("status") != "ZONE_ONLY":
            raise IncompleteRun("El cálculo de confiabilidad degradada no está disponible.")
        result["stages"].extend(["THERMAL_BASELINE", "RELIABILITY_DEGRADED"])
        context, _ = resolve_constraints(profile, scenario, spec.get("operational_events", []))
        result["tkg_context"] = context
        result["stages"].append("TKG_CONTEXT_READY")
        dispatch = optimize(profile, scenario, spec["objective"], operational_context=context)
        result["dispatch"] = dispatch
        result["optimization_scope"] = "ENERGY_SURROGATE_NOT_RELIABILITY_OPTIMUM"
        result["stages"].append("OPTIMIZING")
        restarted = await motor.restart(session, run)
        candidate_run = restarted["run_id"]
        candidate, commands = [], []
        for index, row in enumerate(dispatch["rows"]):
            applied = await motor.set_storage(session, candidate_run, index, spec["storage_element"],
                                              spec["storage_bus"], row["battery_kw"])
            commands.append(applied)
            result["commands"] = commands
            if applied.get("status") != "APPLIED" or not applied.get("converged"):
                raise IncompleteRun("Storage no existe, no admite la consigna o no converge.")
            if applied.get("observed_kw") is None or abs(applied["observed_kw"] + row["battery_kw"]) > spec.get("readback_tolerance_kw", 0.1):
                raise IncompleteRun("La potencia observada no confirma la consigna.")
            step = (await motor.step(session, candidate_run, index))["result"]
            if not step.get("converged") or not step.get("assets"):
                raise IncompleteRun("QSTS candidato sin convergencia o telemetría.")
            candidate.append(step)
        result["scenarios"]["derms_qsts"] = candidate
        result["stages"].append("DISPATCH_QSTS")
        history_request["run_id"] = candidate_run
        candidate_history = await motor.history(session, history_request)
        result["scenarios"]["derms_stress"] = candidate_history
        if candidate_history.get("status") != "EVALUATED":
            raise IncompleteRun("El estrés candidato no dispone de cobertura completa.")
        adjusted = deepcopy(inputs)
        next(x for x in adjusted["assets"] if x["element"].casefold() == asset.casefold())["fault_rate"] = candidate_history["lambda_adjusted"]
        candidate_indices = await motor.evaluate(session, candidate_run, adjusted)
        result["scenarios"]["derms"] = candidate_indices
        if candidate_indices.get("status") != "ZONE_ONLY":
            raise IncompleteRun("El cálculo de confiabilidad candidato no está disponible.")
        result["stages"].append("RELIABILITY_EVALUATED")
        # Persistence and unified RDF evidence are not yet implemented.
        result["reason"] = "Falta integrar el dataset RDF con los grafos históricos y validar el objetivo de confiabilidad."
    except (UpstreamError, IncompleteRun, KeyError, ValueError) as exc:
        result["reason"] = str(exc)
        if isinstance(exc, UpstreamError) and exc.code == "NOT_SUPPORTED":
            result["status"] = "NOT_SUPPORTED"
    return result
