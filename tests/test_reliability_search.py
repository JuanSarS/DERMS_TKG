from backend.app.services.reliability_search import assess_candidate, select_candidate


def test_reliability_objective_changes_best_feasible_candidate():
    scenario = {"battery": {"capacity_kwh": 10, "min_soc_kwh": 1, "max_soc_kwh": 9},
                "limits": {"voltage_min_pu": 0.95, "voltage_max_pu": 1.05}}
    def report(saidi, cost):
        return {"stages": ["RELIABILITY_EVALUATED"], "commands": [{"status": "APPLIED", "converged": True, "soc_percent": 50}],
                "scenarios": {"derms_qsts": [{"converged": True, "min_voltage_pu": 0.99, "max_voltage_pu": 1.01,
                    "assets": [{"utilization": 0.8}]}], "derms": {"zone": {"saidi_hours_per_customer_year": saidi,
                    "saifi_interruptions_per_customer_year": 1}}}, "dispatch": {"metrics": {"energy": cost, "battery": 1}}}
    refs = dict(saidi=1, saifi=1, cost=1, throughput=1)
    reliability = dict(saidi=10, saifi=0, cost=1, throughput=0)
    energy = dict(saidi=0, saifi=0, cost=1, throughput=0)
    candidates = [{"candidate_id": "a", "report": report(1, 10)}, {"candidate_id": "b", "report": report(3, 1)}]
    for c in candidates:
        c["assessment"] = assess_candidate(c["report"], scenario, refs, reliability)
    assert select_candidate(candidates)["candidate_id"] == "a"
    for c in candidates:
        c["assessment"] = assess_candidate(c["report"], scenario, refs, energy)
    assert select_candidate(candidates)["candidate_id"] == "b"
    candidates[1]["report"]["scenarios"]["derms_qsts"][0]["assets"][0]["utilization"] = 1.2
    candidates[1]["assessment"] = assess_candidate(candidates[1]["report"], scenario, refs, energy)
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
    store = Store(tmp_path / "api.sqlite")
    payload = ReliabilitySearchRequest(session_id=str(uuid4()), profile={}, scenario={}, objective={},
        engine_load_multipliers=[1], reliability_inputs={}, stress_asset="Line.tail", lambda_unit="failures/mile/year",
        increment_per_overload_hour=0.1, calibration_source="ASSUMED", storage_element="Storage.bess", storage_bus="load",
        request_id=str(uuid4()), calibration_window_description="ASSUMED one hour", references={}, weights={},
        variants=[{"battery": 0.1}, {"battery": 0.2}])
    service = SimpleNamespace(store=store, remote=object())
    response = await reliability_search(payload, service)
    assert response["status"] == "INCOMPLETE"
    assert store.get_reliability_search(payload.request_id)["events"][0]["stage"] == "CANDIDATE_RUNNING"
    with pytest.raises(HTTPException) as error:
        await reliability_search(payload, service)
    assert error.value.status_code == 409
