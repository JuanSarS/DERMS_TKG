"""Finite search over MILP candidates evaluated through the real motor contract."""
from copy import deepcopy
from math import isfinite

from backend.app.services.dispatcher import tariff
from backend.app.services.reliability_objective import OPERATIONAL_UNITS, reliability_objective
from backend.app.services.reliability_runner import run_reliability


def assess_candidate(report, scenario, references, weights):
    if report.get("status") == "REJECTED":
        return {"status": "REJECTED", "reasons": [report["reason"]]}
    reasons = []
    missing = []
    if "DISPATCH_QSTS" not in report.get("stages", []):
        return {"status": "INCOMPLETE", "reasons": [report.get("reason", "Evaluación incompleta")]}
    steps = report.get("scenarios", {}).get("derms_qsts", [])
    commands = report.get("commands", [])
    if not steps or len(steps) != len(commands) or len(steps) != scenario.get("time_steps", len(steps)):
        missing.append("Faltan intervalos o confirmaciones Storage.")
    battery = scenario["battery"]
    capacity = battery["capacity_kwh"]
    if capacity <= 0:
        raise ValueError("Capacidad BESS inválida")
    lower = 100 * battery["min_soc_kwh"] / capacity
    upper = 100 * battery["max_soc_kwh"] / capacity
    values = dict.fromkeys(OPERATIONAL_UNITS, 0.0)
    for index, (step, command) in enumerate(zip(steps, commands, strict=False)):
        if not step.get("converged") or not command.get("converged") or command.get("status") != "APPLIED":
            reasons.append("Solución o consigna no confirmada.")
        physical = next((s for s in step.get("storage", []) if s["asset_id"].casefold() == report.get("storage_element", "").casefold()), None)
        soc = physical.get("soc_after_percent") if physical else None
        if soc is None or not isfinite(soc):
            missing.append("SOC no disponible.")
        elif not lower - 1e-6 <= soc <= upper + 1e-6:
            reasons.append(f"{step.get('interval_start_utc')}: SOC fuera de límites.")
        contexts = report.get("tkg_context", [])
        context = contexts[index] if index < len(contexts) else {}
        if physical:
            kw = physical.get("observed_kw")
            if kw is None or not isfinite(kw):
                missing.append("Potencia Storage observada ausente.")
            elif ((context.get("availability") == "UNAVAILABLE" and abs(kw) > .6)
                  or kw > context.get("max_discharge_kw", float("inf")) + 1e-6
                  or -kw > context.get("max_charge_kw", float("inf")) + 1e-6):
                reasons.append(f"{step.get('interval_start_utc')}: consigna viola restricción TKG.")
            if physical.get("soc_after_kwh", float("inf")) < context.get("min_soc_kwh", 0) - 1e-6:
                reasons.append("Reserva temporal TKG incumplida.")
        if index == len(steps) - 1 and physical and physical.get("soc_after_kwh", float("inf")) < battery.get("terminal_min_kwh", 0) - 1e-6:
            reasons.append("SOC terminal observado insuficiente.")
        vmin, vmax = step.get("min_voltage_pu"), step.get("max_voltage_pu")
        if vmin is None or vmax is None or not isfinite(vmin) or not isfinite(vmax):
            missing.append("Tensión pu no disponible.")
        elif vmin < scenario["limits"]["voltage_min_pu"] or vmax > scenario["limits"]["voltage_max_pu"]:
            reasons.append("Tensión fuera de límites.")
        assets = step.get("assets") or []
        if not assets or any(a.get("utilization") is None or not isfinite(a["utilization"]) for a in assets):
            missing.append("Rating o utilización de línea no disponible.")
        elif any(a["utilization"] > 1 for a in assets):
            reasons.extend(f"{step.get('interval_start_utc')}: {a.get('asset_id')}: sobrecarga {a['utilization']:.6g} pu" for a in assets if a["utilization"] > 1)
    if missing:
        return {"status": "INCOMPLETE", "reasons": list(dict.fromkeys(missing + reasons))}
    if reasons:
        return {"status": "REJECTED", "reasons": list(dict.fromkeys(reasons))}
    for index, step in enumerate(steps):
        dt = step.get("duration_hours")
        if dt is None or not isfinite(dt) or dt <= 0:
            return {"status": "INCOMPLETE", "reasons": ["Duración física no disponible."]}
        context = report.get("tkg_context", [])
        criticality = context[index].get("asset_criticality", {}) if index < len(context) else {}
        for asset in step["assets"]:
            importance = criticality.get(asset["asset_id"].casefold(), 1.0)
            values["overload"] += importance * max(0, asset["utilization"] - 1) ** 2 * dt
            values["utilization"] += importance * asset["utilization"] ** 2 * dt
        lo, hi = scenario["limits"]["voltage_min_pu"], scenario["limits"]["voltage_max_pu"]
        values["voltage"] += (max(0, lo - step["min_voltage_pu"]) ** 2 + max(0, step["max_voltage_pu"] - hi) ** 2) * dt
        physical = next(s for s in step["storage"] if s["asset_id"].casefold() == report["storage_element"].casefold())
        values["throughput"] += abs(physical["observed_kw"]) * dt
        if step.get("loss_kw") is None or step.get("total_kw") is None:
            return {"status": "INCOMPLETE", "reasons": ["Pérdidas o potencia observada no disponibles."]}
        values["losses"] += step["loss_kw"] * dt
        imported = -step["total_kw"]
        values["cost"] += (max(0, imported) * tariff(scenario, index) - max(0, -imported) * scenario["tariff"]["sell_aud_per_kwh"]) * dt
    components = {key: weights[key] * values[key] / references[key] for key in values}
    return {"status": "FEASIBLE_OBSERVED", "reasons": [], "values": values, "units": OPERATIONAL_UNITS,
            "objective": reliability_objective(values, references, weights), "components": components}



def select_candidate(candidates):
    valid = [item for item in candidates if item.get("assessment", {}).get("status") == "FEASIBLE_OBSERVED"]
    return min(valid, key=lambda item: (item["assessment"]["objective"], item["candidate_id"])) if valid else None


async def search_reliability(remote, spec, references, weights, variants, checkpoint=None):
    reliability_objective(dict.fromkeys(OPERATIONAL_UNITS, 0), references, weights)
    candidates = []
    for i, variant in enumerate(variants):
        candidate_id = f"candidate-{i + 1:02d}"
        configured = deepcopy(spec)
        configured["dispatch_scale"] = variant.get("dispatch_scale", 1.0)
        for term, weight in variant.items():
            if term != "dispatch_scale":
                configured["objective"]["terms"][term]["weight"] = weight
        if checkpoint:
            checkpoint("CANDIDATE_RUNNING", {"candidate_id": candidate_id, "index": i})
        report = await run_reliability(remote, configured, checkpoint=checkpoint)
        item = {"candidate_id": candidate_id, "variant": variant, "report": report}
        try:
            item["assessment"] = assess_candidate(report, spec["scenario"], references, weights)
        except (KeyError, TypeError, ValueError) as exc:
            item["assessment"] = {"status": "INCOMPLETE", "reasons": [str(exc)]}
        candidates.append(item)
        if checkpoint:
            checkpoint("CANDIDATE_EVALUATED", item)
        # An interrupted or ambiguous motor call must not trigger another command.
        if item["assessment"]["status"] == "INCOMPLETE":
            break
    best = select_candidate(candidates)
    return {"status": "RECONCILIATION_REQUIRED" if any(c["report"].get("status") == "RECONCILIATION_REQUIRED" for c in candidates) else "EXPERIMENTAL" if best and len(candidates) == len(variants) else "NO_FEASIBLE_CANDIDATE" if all(c["assessment"]["status"] == "REJECTED" for c in candidates) else "INCOMPLETE",
            "selection_scope": "BEST_EVALUATED_NOT_GLOBAL", "best_candidate_id": best["candidate_id"] if best else None,
            "candidates": candidates, "references": references, "weights": weights,
            "calibration_window_description": spec.get("calibration_window_description", "NOT_EVALUATED")}
