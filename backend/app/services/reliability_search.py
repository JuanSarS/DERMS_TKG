"""Finite search over MILP candidates evaluated through the real motor contract."""
from copy import deepcopy
from math import isfinite

from backend.app.services.reliability_objective import reliability_objective
from backend.app.services.reliability_runner import run_reliability


def assess_candidate(report, scenario, references, weights):
    reasons = []
    missing = []
    if "RELIABILITY_EVALUATED" not in report.get("stages", []):
        return {"status": "INCOMPLETE", "reasons": [report.get("reason", "Evaluación incompleta")]}
    steps = report.get("scenarios", {}).get("derms_qsts", [])
    commands = report.get("commands", [])
    if not steps or len(steps) != len(commands):
        missing.append("Faltan intervalos o confirmaciones Storage.")
    battery = scenario["battery"]
    capacity = battery["capacity_kwh"]
    if capacity <= 0:
        raise ValueError("Capacidad BESS inválida")
    lower = 100 * battery["min_soc_kwh"] / capacity
    upper = 100 * battery["max_soc_kwh"] / capacity
    for step, command in zip(steps, commands, strict=False):
        if not step.get("converged") or not command.get("converged") or command.get("status") != "APPLIED":
            reasons.append("Solución o consigna no confirmada.")
        soc = command.get("soc_percent")
        if soc is None or not isfinite(soc):
            missing.append("SOC no disponible.")
        elif not lower - 1e-6 <= soc <= upper + 1e-6:
            reasons.append("SOC fuera de límites.")
        vmin, vmax = step.get("min_voltage_pu"), step.get("max_voltage_pu")
        if vmin is None or vmax is None or not isfinite(vmin) or not isfinite(vmax):
            missing.append("Tensión pu no disponible.")
        elif vmin < scenario["limits"]["voltage_min_pu"] or vmax > scenario["limits"]["voltage_max_pu"]:
            reasons.append("Tensión fuera de límites.")
        assets = step.get("assets") or []
        if not assets or any(a.get("utilization") is None or not isfinite(a["utilization"]) for a in assets):
            missing.append("Rating o utilización de línea no disponible.")
        elif any(a["utilization"] > 1 for a in assets):
            reasons.append("Sobrecarga de línea.")
    if missing:
        return {"status": "INCOMPLETE", "reasons": list(dict.fromkeys(missing + reasons))}
    if reasons:
        return {"status": "REJECTED", "reasons": list(dict.fromkeys(reasons))}
    zone = report["scenarios"]["derms"].get("zone")
    metrics = report.get("dispatch", {}).get("metrics", {})
    if not zone or "energy" not in metrics or "battery" not in metrics:
        return {"status": "INCOMPLETE", "reasons": ["Faltan índices anuales, costo o throughput."]}
    values = {"saidi": zone["saidi_hours_per_customer_year"],
              "saifi": zone["saifi_interruptions_per_customer_year"],
              "cost": metrics["energy"], "throughput": metrics["battery"]}
    components = {key: weights[key] * values[key] / references[key] for key in values}
    return {"status": "FEASIBLE_OBSERVED", "reasons": [], "values": values,
            "objective": reliability_objective(values, references, weights), "components": components}


def select_candidate(candidates):
    valid = [item for item in candidates if item.get("assessment", {}).get("status") == "FEASIBLE_OBSERVED"]
    return min(valid, key=lambda item: (item["assessment"]["objective"], item["candidate_id"])) if valid else None


async def search_reliability(remote, spec, references, weights, variants, checkpoint=None):
    # The caller provides a calibrated window interpretation: no annualization is performed.
    if not spec.get("calibration_window_description"):
        return {"status": "INCOMPLETE", "reason": "Falta metodología de calibración para la ventana.", "candidates": []}
    reliability_objective(dict(saidi=0, saifi=0, cost=0, throughput=0), references, weights)
    candidates = []
    for i, variant in enumerate(variants):
        candidate_id = f"candidate-{i + 1:02d}"
        configured = deepcopy(spec)
        for term, weight in variant.items():
            configured["objective"]["terms"][term]["weight"] = weight
        if checkpoint:
            checkpoint("CANDIDATE_RUNNING", {"candidate_id": candidate_id, "index": i})
        report = await run_reliability(remote, configured)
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
    return {"status": "EXPERIMENTAL" if best and len(candidates) == len(variants) else "INCOMPLETE",
            "selection_scope": "BEST_EVALUATED_NOT_GLOBAL", "best_candidate_id": best["candidate_id"] if best else None,
            "candidates": candidates, "references": references, "weights": weights,
            "calibration_window_description": spec["calibration_window_description"]}
