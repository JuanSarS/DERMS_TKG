"""Audit persisted AWS physics and operational selection; no new motor commands."""

import json
from datetime import timedelta
from pathlib import Path

from backend.app.contracts.research import PortfolioRequest
from backend.app.services.research_portfolio import (
    assess_portfolio,
    constraints_asof,
    downstream_resources,
    knowledge_graph,
)


def main():
    root = Path("data/runtime/cloud_validation")
    result = json.loads((root / "all_20261204_01/result.json").read_text())
    request = PortfolioRequest.model_validate(result["request"])
    inventory = result["preflight"]
    ds, gid = knowledge_graph(inventory, request, result["request_id"])
    graph = ds.graph(gid)
    selected = downstream_resources(inventory, request.critical_asset)
    checks = []
    initial = [(s["element"], s["soc_kwh"]) for s in inventory["storage"]]
    for candidate in result["candidates"]:
        contexts = {}
        for resource in inventory["storage"]:
            rows = []
            for i in range(48):
                context = (
                    constraints_asof(
                        graph,
                        result["model_fingerprint"],
                        resource["element"],
                        request.start + timedelta(minutes=i * 30),
                    )
                    if candidate["control"] == "B2"
                    else {"availability": "AVAILABLE"}
                )
                if candidate["control"] in {"B1", "B2"} and resource["element"].casefold() in {
                    r.casefold() for r in request.static_unavailable
                }:
                    context = {**context, "availability": "UNAVAILABLE"}
                rows.append(context)
            contexts[resource["element"].casefold()] = (None, rows)
        native = candidate["native"]
        job = {"status": "COMPLETED" if native else "FAILED", "result": native}
        assessed = assess_portfolio(
            job, candidate["steps"], inventory, request, selected, contexts, candidate["control"]
        )
        assert assessed["status"] == candidate["assessment"]["status"]
        if native:
            assert [(s["element"], s["soc_kwh"]) for s in native["initial_storage"]] == initial
            assert abs(assessed["objective"] - candidate["assessment"]["objective"]) < 1e-10
            assert (
                not {"SAIDI", "SAIFI", "saidi", "saifi"} & candidate["assessment"]["weights"].keys()
            )
        checks.append(
            {
                "candidate_id": candidate["candidate_id"],
                "job_id": candidate["job_id"],
                "status": assessed["status"],
                "native_steps": len(candidate["steps"]),
                "J": assessed.get("objective"),
                "initial_soc_equivalent": bool(native),
            }
        )
    best = {
        k: next(c for c in result["candidates"] if c["candidate_id"] == v["best_candidate_id"])
        for k, v in result["controls"].items()
    }

    def storage(control):
        return next(
            s
            for s in best[control]["steps"][35]["storage"]
            if s["asset_id"].casefold() == "storage.area_b"
        )

    assert storage("B0")["requested_kw"] > 0 and storage("B2")["requested_kw"] == 0
    assert storage("B0")["state"] == "Discharging" and storage("B2")["state"] == "Idling"
    report = {
        "status": "PASS",
        "execution": "EJECUTADO_AWS_RESULTS_RECOMPUTED_LOCALLY",
        "run_id": result["request_id"],
        "model_fingerprint": result["model_fingerprint"],
        "initial_soc_kwh": initial,
        "candidates": checks,
        "window_1730_local": {"B0": storage("B0"), "B2": storage("B2")},
        "J": {k: v["assessment"]["objective"] for k, v in best.items()},
        "annual_base_indices": best["B2"]["native"]["reliability"]["zone"],
        "scope": "Physical values from AWS; J recalculated from persisted telemetry; no calibrated reliability improvement",
    }
    (root / "physical_checks.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print("AWS persisted physics / timestamps / initial SOC / TKG / operational J audit PASS")


if __name__ == "__main__":
    main()
