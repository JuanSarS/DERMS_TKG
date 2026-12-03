"""Bounded operational orchestration. Every electrical state comes from OpenDSS."""
from copy import deepcopy
from uuid import UUID

from backend.app.integrations.opendss_http import UpstreamError
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.services.dispatcher import optimize
from backend.app.services.operational_tkg import resolve_constraints


class IncompleteRun(Exception):
    pass


async def run_reliability(remote, spec, checkpoint=None):
    result = {"status": "PARTIAL", "source_kind": "SIMULATED", "stages": [], "scenarios": {},
              "storage_element": spec["storage_element"]}
    try:
        session = str(UUID(spec["session_id"]))
        motor = ReliabilityMotor(remote, checkpoint=checkpoint)
        profile, scenario = spec["profile"], deepcopy(spec["scenario"])
        scenario["storage_element"] = spec["storage_element"]
        rows, count = profile["records"], len(profile["records"])
        if not 1 <= count <= 48 or count != scenario["time_steps"]:
            raise IncompleteRun("El horizonte debe contener entre 1 y 48 intervalos coherentes.")
        multipliers = spec["engine_load_multipliers"]
        if len(multipliers) != count or any(x <= 0 for x in multipliers):
            raise IncompleteRun("Se requiere un perfil de multiplicadores explícito para el motor.")
        config = {"duration_hours": count * scenario["step_minutes"] / 60,
                  "step_minutes": scenario["step_minutes"], "profile_source": "values",
                  "load_multipliers": multipliers, "execution_mode": "manual", "telemetry": True,
                  "simulation_start": rows[0]["timestamp"]}
        # start sets the configuration; restart reconstructs the entire native context,
        # including Storage, controls and clock, even after a previous candidate.
        started = await motor.start(session, config)
        state = await motor.restart(session, started["run_id"])
        run = state["run_id"]
        initial = await motor.set_storage(session, run, 0, spec["storage_element"], spec["storage_bus"], 0)
        result["initial_storage"] = initial
        if initial.get("status") != "APPLIED" or initial.get("soc_kwh") is None:
            raise IncompleteRun("Storage inicial no disponible con SOC físico en kWh.")
        if "battery" in scenario:
            scenario["battery"]["initial_soc_kwh"] = initial["soc_kwh"]
            if abs(scenario["battery"]["capacity_kwh"] - initial["capacity_kwh"]) > 1e-6:
                raise IncompleteRun("La capacidad del plan no coincide con Storage del modelo.")
        baseline = []
        for index in range(count):
            step = (await motor.step(session, run, index))["result"]
            if not step.get("converged") or not step.get("assets"):
                raise IncompleteRun("QSTS base sin convergencia o telemetría.")
            baseline.append(step)
        result["scenarios"]["baseline_qsts"] = baseline
        result["stages"].append("BASELINE_QSTS")
        inputs = deepcopy(spec.get("reliability_inputs")) or None
        async def indices(run_id, overrides=None):
            try:
                return await motor.evaluate(session, run_id, overrides)
            except UpstreamError as exc:
                if exc.code == "HTTP_422":
                    return {"status": "NOT_EVALUATED", "reason": str(exc)}
                raise
        base_indices = await indices(run, inputs)
        result["scenarios"]["baseline"] = base_indices
        if base_indices.get("status") == "ZONE_ONLY":
            result["stages"].append("RELIABILITY_BASELINE")
        # Thermal adjustments are optional and require an explicit experimental
        # calibration. They never affect physical candidate generation or scoring.
        history_request = None
        if inputs and spec.get("calibration_source") and spec.get("increment_per_overload_hour") is not None:
            asset = spec["stress_asset"]
            selected = next(x for x in inputs["assets"] if x["element"].casefold() == asset.casefold())
            history_request = {"asset_id": asset, "horizon_hours": config["duration_hours"],
                "lambda_base": selected["fault_rate"], "lambda_unit": spec["lambda_unit"],
                "increment_per_overload_hour": spec["increment_per_overload_hour"],
                "calibration_source": spec["calibration_source"]}
            history = await motor.history(session, {**history_request, "run_id": run})
            result["scenarios"]["baseline_stress"] = history
            if history.get("status") == "EVALUATED":
                adjusted = deepcopy(inputs)
                next(x for x in adjusted["assets"] if x["element"].casefold() == asset.casefold())["fault_rate"] = history["lambda_adjusted"]
                result["scenarios"]["degraded"] = await indices(run, adjusted)
        if "resolved_tkg_context" in spec:
            context = spec["resolved_tkg_context"]
        else:
            context, _ = resolve_constraints(profile, scenario, spec.get("operational_events", []))
        result["tkg_context"] = context
        result["stages"].append("TKG_CONTEXT_READY")
        dispatch = optimize(profile, scenario, spec["objective"], operational_context=context)
        for row in dispatch["rows"]:
            row["battery_kw"] *= spec.get("dispatch_scale", 1.0)
        result["dispatch"] = dispatch
        result["optimization_scope"] = "OPERATIONAL_FINITE_SEARCH"
        result["stages"].append("OPTIMIZING")
        restarted = await motor.restart(session, run)
        candidate_run = restarted["run_id"]
        fresh = await motor.set_storage(session, candidate_run, 0, spec["storage_element"], spec["storage_bus"], 0)
        result["candidate_initial_storage"] = fresh
        if any(fresh.get(k) != initial.get(k) for k in ("soc_kwh", "capacity_kwh", "state")):
            raise IncompleteRun("Condiciones iniciales de candidatos no equivalentes.")
        candidate, commands = [], []
        result["commands"], result["scenarios"]["derms_qsts"] = commands, candidate
        for index, row in enumerate(dispatch["rows"]):
            applied = await motor.set_storage(session, candidate_run, index, spec["storage_element"],
                                              spec["storage_bus"], row["battery_kw"])
            commands.append(applied)
            if applied.get("status") == "NOT_SUPPORTED":
                await motor.stop(session, candidate_run)
                result.update(status="REJECTED", reason=applied.get("message", "Consigna no soportada por el modelo"))
                return result
            if applied.get("status") != "APPLIED" or not applied.get("converged"):
                raise IncompleteRun("Storage no existe o la consigna no converge.")
            step = (await motor.step(session, candidate_run, index))["result"]
            candidate.append(step)
        result["stages"].append("DISPATCH_QSTS")
        overrides = inputs
        if history_request:
            history = await motor.history(session, {**history_request, "run_id": candidate_run})
            result["scenarios"]["derms_stress"] = history
            if history.get("status") == "EVALUATED":
                overrides = deepcopy(inputs)
                next(x for x in overrides["assets"] if x["element"].casefold() == spec["stress_asset"].casefold())["fault_rate"] = history["lambda_adjusted"]
        result["scenarios"]["derms"] = await indices(candidate_run, overrides)
        result["scenarios"].setdefault("derms_stress", {"status": "NOT_EVALUATED", "reason": "No calibration; no annualization"})
        if result["scenarios"]["derms"].get("status") == "ZONE_ONLY":
            result["stages"].append("RELIABILITY_EVALUATED")
        result["status"] = "SIMULATED_PENDING_ASSESSMENT"
    except (UpstreamError, IncompleteRun, KeyError, ValueError, StopIteration) as exc:
        result["reason"] = str(exc)
        if isinstance(exc, UpstreamError):
            result["status"] = "NOT_SUPPORTED" if exc.code == "NOT_SUPPORTED" else "RECONCILIATION_REQUIRED"
    return result
