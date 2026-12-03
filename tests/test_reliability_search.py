from backend.app.services.reliability_search import assess_candidate, select_candidate


def test_operational_objective_ignores_annual_indices_and_rejects_overload():
    from backend.app.services.reliability_objective import OPERATIONAL_UNITS
    scenario = {"battery": {"capacity_kwh": 10, "min_soc_kwh": 1, "max_soc_kwh": 9},
                "limits": {"voltage_min_pu": 0.95, "voltage_max_pu": 1.05},
                "tariff": {"peak_start_slot": 0, "peak_end_slot": 1, "buy_peak_aud_per_kwh": 1, "sell_aud_per_kwh": 0}}
    def report(saidi, utilization):
        return {"stages": ["DISPATCH_QSTS"], "storage_element": "Storage.bess",
                "commands": [{"status": "APPLIED", "converged": True}],
                "scenarios": {"derms_qsts": [{"converged": True, "min_voltage_pu": 0.99, "max_voltage_pu": 1.01,
                    "duration_hours": 0.5, "loss_kw": 0.1, "total_kw": -1,
                    "storage": [{"asset_id": "Storage.bess", "soc_after_percent": 50, "observed_kw": 0}],
                    "assets": [{"asset_id": "Line.a", "utilization": utilization}]}],
                    "derms": {"zone": {"saidi_hours_per_customer_year": saidi}}}}
    refs = dict.fromkeys(OPERATIONAL_UNITS, 1)
    weights = {**dict.fromkeys(OPERATIONAL_UNITS, 0), "utilization": 1}
    candidates = [{"candidate_id": "a", "report": report(1, .8)}, {"candidate_id": "b", "report": report(30, .4)}]
    for c in candidates:
        c["assessment"] = assess_candidate(c["report"], scenario, refs, weights)
    assert select_candidate(candidates)["candidate_id"] == "b"
    candidates[1]["report"]["scenarios"]["derms_qsts"][0]["assets"][0]["utilization"] = 1.2
    candidates[1]["assessment"] = assess_candidate(candidates[1]["report"], scenario, refs, weights)
    assert candidates[1]["assessment"]["status"] == "REJECTED"
    assert select_candidate(candidates)["candidate_id"] == "a"


def test_named_dataset_sparql_preserves_historical_graph():
    from rdflib import Graph, Literal, URIRef

    from backend.app.services.reliability_dataset import build_dataset, query_asset_interval

    old = Graph()
    old.add((URIRef("urn:old"), URIRef("urn:p"), Literal("preserved")))
    search = {"candidates": [{"candidate_id": "a", "assessment": {"status": "FEASIBLE_OBSERVED", "objective": 1},
        "report": {"scenarios": {"derms_qsts": [{"interval_start_utc": "2026-01-01T00:00:00Z",
            "interval_end_utc": "2026-01-01T00:30:00Z", "assets": [{"asset_id": "Line.tail", "utilization": 0.9}]}]}}}]}
    ds = build_dataset("demo", search, historical={"urn:history": old})
    assert len(ds.graph(URIRef("urn:history"))) == 1
    rows = query_asset_interval(ds, "Line.tail", "2026-01-01T00:00:00Z", "2026-01-01T01:00:00Z")
    assert len(rows) == 1 and rows[0]["utilization"] == 0.9


def test_search_checkpoint_prevents_replay(tmp_path):
    from backend.app.persistence.sqlite_store import Store

    store = Store(tmp_path / "search.sqlite")
    assert store.begin_reliability_search("a", {"sample": 1})
    store.checkpoint_reliability_search("a", "CANDIDATE_RUNNING", {"candidate_id": "x"})
    assert not store.begin_reliability_search("a", {"sample": 1})
    saved = store.get_reliability_search("a")
    assert saved["status"] == "RUNNING"
    assert saved["events"][0]["stage"] == "CANDIDATE_RUNNING"
    assert store.get_meta("last_good_run") is None


async def test_ollama_context_contains_only_recorded_evidence(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from backend.app.api.reliability import explain_reliability_search
    from backend.app.integrations.ollama_http import Ollama
    from backend.app.persistence.sqlite_store import Store

    store = Store(tmp_path / "search.sqlite")
    assert store.begin_reliability_search("demo", {})
    report = {"status": "EXPERIMENTAL", "best_candidate_id": "one", "candidates": [{
        "candidate_id": "one", "assessment": {"objective": 0.5}, "report": {
            "scenarios": {"baseline": {"zone": {"saidi_hours_per_customer_year": 1.0}}},
            "commands": [], "tkg_context": [{"evidence_uri": "urn:evidence:availability"}]}}]}
    store.finish_reliability_search("demo", report)
    async def fake_explain(self, evidence, question):
        assert evidence["candidates"][0]["scenarios"]["baseline"]["zone"]["saidi_hours_per_customer_year"] == 1.0
        assert evidence["candidates"][0]["scenarios"]["derms"] == {"status": "NO_DATA"}
        return {"status": "MOCK", "answer": "SAIDI de referencia: 1,0 h/(cliente·año); candidato: sin datos."}
    monkeypatch.setattr(Ollama, "explain", fake_explain)
    response = await explain_reliability_search("demo", SimpleNamespace(store=store))
    assert response["explanation"]["status"] == "MOCK"
    assert response["evidence"]["candidates"][0]["tkg_context"][0]["evidence_uri"] == "urn:evidence:availability"


async def test_search_api_persists_and_rejects_duplicate(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from uuid import uuid4

    import pytest
    from fastapi import HTTPException
    from rdflib import Graph

    from backend.app.api.reliability import ReliabilitySearchRequest, reliability_search
    from backend.app.persistence.sqlite_store import Store

    async def fake_search(remote, spec, references, weights, variants, checkpoint=None):
        checkpoint("CANDIDATE_RUNNING", {"candidate_id": "one"})
        return {"status": "INCOMPLETE", "best_candidate_id": None, "candidates": []}

    monkeypatch.setattr("backend.app.services.reliability_search.search_reliability", fake_search)
    monkeypatch.setattr("backend.app.services.cim_import.load_cim", lambda: Graph())
    monkeypatch.setattr("backend.app.services.operational_tkg.resolve_constraints", lambda *args: ([], Graph()))
    monkeypatch.setattr("backend.app.services.operational_tkg.operational_asof", lambda *args: {})
    store = Store(tmp_path / "api.sqlite")
    payload = ReliabilitySearchRequest(session_id=str(uuid4()), profile={"records": []}, scenario={}, objective={},
        engine_load_multipliers=[1], reliability_inputs={}, stress_asset="Line.tail", lambda_unit="failures/mile/year",
        increment_per_overload_hour=0.1, calibration_source="ASSUMED", storage_element="Storage.bess", storage_bus="load",
        request_id=str(uuid4()), calibration_window_description="ASSUMED one hour",
        references=dict.fromkeys(("overload", "utilization", "voltage", "throughput", "losses", "cost"), 1),
        weights=dict.fromkeys(("overload", "utilization", "voltage", "throughput", "losses", "cost"), 1),
        variants=[{"battery": 0.1}, {"battery": 0.2}])
    service = SimpleNamespace(store=store, remote=object())
    response = await reliability_search(payload, service)
    assert response["status"] == "INCOMPLETE"
    assert store.get_reliability_search(payload.request_id)["events"][0]["stage"] == "CANDIDATE_RUNNING"
    with pytest.raises(HTTPException) as error:
        await reliability_search(payload, service)
    assert error.value.status_code == 409


def test_persistent_temporal_constraints_change_milp_and_can_be_removed(tmp_path):
    import json
    from pathlib import Path

    from rdflib import Dataset, URIRef

    from backend.app.persistence.sqlite_store import Store
    from backend.app.services.dispatcher import optimize
    from backend.app.services.operational_tkg import build_operational_graph, operational_asof

    scenario = json.loads(Path("config/scenario_ieee13.json").read_text(encoding="utf-8"))
    scenario["time_steps"] = 1
    scenario["flexible_load"].update(slots_required=0, earliest_slot=0, latest_slot=0)
    scenario["battery"]["terminal_min_kwh"] = 1
    scenario["tariff"].update(peak_start_slot=0, peak_end_slot=1)
    profile = {"records": [{"timestamp": "2026-01-01T00:00:00Z", "load_kw": 4, "pv_kw": 0}]}
    objective = json.loads(Path("config/objective.json").read_text(encoding="utf-8"))
    objective["terms"]["battery"]["weight"] = 0
    objective["terms"]["energy"]["weight"] = 1
    store = Store(tmp_path / "knowledge.sqlite")
    plans = []
    for i, events in enumerate(([], [{"start_step": 1, "end_step": 1, "state": "AVAILABLE", "max_discharge_kw": 0,
                                        "asset_criticality": {"Transformer.service": 4}}], [])):
        graph = build_operational_graph(profile, scenario, events)
        dataset = Dataset()
        graph_id = URIRef(f"urn:knowledge:{i}")
        for triple in graph:
            dataset.graph(graph_id).add(triple)
        store.merge_dataset(dataset)
        restored = Store(store.path).dataset().graph(graph_id)
        context = operational_asof(restored, profile["records"][0]["timestamp"])
        if i == 1:
            assert context["asset_criticality"]["transformer.service"] == 4
        plans.append(optimize(profile, scenario, objective, operational_context=[context])["rows"][0]["battery_kw"])
    assert plans[0] < -1
    assert abs(plans[1]) < 1e-8
    assert plans[2] == plans[0]
    assert len(list(Store(store.path).dataset().graphs())) >= 3
