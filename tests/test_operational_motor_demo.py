"""Experimental local end-to-end test, never manuscript/IEEE13 evidence."""
import json
import os
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from backend.app.integrations.opendss_http import RemoteOpenDSS
from backend.app.services.reliability_objective import OPERATIONAL_UNITS
from backend.app.services.reliability_search import search_reliability


@pytest.mark.asyncio
async def test_two_feasible_candidates_one_rejected_and_tkg_feedback(tmp_path, monkeypatch):
    root = os.environ.get("MOTOR_REPO")
    if not root:
        pytest.skip("MOTOR_REPO no configurado")
    root = Path(root)
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.setenv("AUTH_ENABLED", "false")
    from packages.contracts.models import CreateSimulationRequest
    from services.api_manager.api.routes import interactive, simulations
    from services.api_manager.main import app
    from services.api_manager.orchestration.simulation_service import SimulationService
    from services.api_manager.platform.settings import settings
    from services.simulation_worker import executor as worker_executor

    master = root / "tests/fixtures/reliability/transformer_storage.dss"
    monkeypatch.setattr(settings, "auth_enabled", False)
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setattr(worker_executor, "resolve_worker_topology", lambda _: (master, None))
    local = worker_executor.LocalSimulationExecutor()
    service = SimulationService(local)
    monkeypatch.setattr(interactive, "simulation_service", service)
    monkeypatch.setattr(simulations, "simulation_service", service)
    created = await service.create(CreateSimulationRequest(topology="ieee13"), owner_id="dev-admin", is_admin=True)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")
    remote = RemoteOpenDSS(config={"base_url": "http://127.0.0.1"}, client=client)
    remote._get_token = AsyncMock(return_value="fixture")
    scenario = json.loads(Path("config/scenario_ieee13.json").read_text())
    scenario.update(time_steps=2)
    scenario["battery"].update(capacity_kwh=100, initial_soc_kwh=50, min_soc_kwh=10,
        max_soc_kwh=100, max_charge_kw=50, max_discharge_kw=50, terminal_min_kwh=10,
        eta_charge=.9, eta_discharge=.9)
    scenario["limits"].update(grid_import_kw=200, grid_export_kw=100)
    scenario["flexible_load"].update(slots_required=0, earliest_slot=0, latest_slot=1)
    scenario["tariff"].update(peak_start_slot=0, peak_end_slot=2)
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    profile = {"records": [{"timestamp": (now + timedelta(minutes=i*30)).isoformat(), "load_kw": 100, "pv_kw": 0} for i in range(2)]}
    objective = json.loads(Path("config/objective.json").read_text())
    objective["terms"]["battery"]["weight"] = 0
    objective["terms"]["energy"]["weight"] = 1
    spec = {"session_id": created.session_id, "scenario": scenario, "profile": profile, "objective": objective,
        "engine_load_multipliers": [1, 1], "storage_element": "Storage.bess", "storage_bus": "load"}
    refs = dict.fromkeys(OPERATIONAL_UNITS, 1)
    weights = {**dict.fromkeys(OPERATIONAL_UNITS, 0), "utilization": 1}
    try:
        from backend.app.api.reliability import ReliabilitySearchRequest, reliability_search
        from backend.app.persistence.sqlite_store import Store
        store = Store(tmp_path / "evidence.sqlite")
        service_api = SimpleNamespace(store=store, remote=remote)
        result = await reliability_search(ReliabilitySearchRequest(**spec, references=refs, weights=weights,
            request_id=str(uuid4()), variants=[{"dispatch_scale": 0}, {"dispatch_scale": .5}, {"dispatch_scale": 5}]), service_api)
        assert [c["assessment"]["status"] for c in result["candidates"]] == ["FEASIBLE_OBSERVED", "FEASIBLE_OBSERVED", "REJECTED"], result
        assert result["best_candidate_id"] == "candidate-02"
        for c in result["candidates"]:
            r = c["report"]
            assert r["initial_storage"]["soc_kwh"] == r["candidate_initial_storage"]["soc_kwh"] == 50
            assert r["scenarios"]["baseline"]["status"] == "ZONE_ONLY"
        first, second = (c["report"] for c in result["candidates"][:2])
        assert first["scenarios"]["derms_qsts"][0]["assets"] != second["scenarios"]["derms_qsts"][0]["assets"]
        blocked = deepcopy(spec)
        blocked["operational_events"] = [{"start_step": 1, "end_step": 2, "state": "UNAVAILABLE"}]
        restricted = await reliability_search(ReliabilitySearchRequest(**blocked, references=refs, weights=weights,
            request_id=str(uuid4()), variants=[{"dispatch_scale": 1}, {"dispatch_scale": .5}]), service_api)
        assert all(abs(row["battery_kw"]) < 1e-8 for c in restricted["candidates"] for row in c["report"]["dispatch"]["rows"])
        assert any(abs(row["battery_kw"]) > 1 for row in second["dispatch"]["rows"])
        from backend.app.services.reliability_dataset import build_dataset, query_asset_interval
        isolated = Store(tmp_path / "isolated.sqlite")
        dataset = build_dataset("experimental-demo", result)
        isolated.merge_dataset(dataset)
        isolated.merge_dataset(dataset)
        restored = Store(isolated.path).dataset()
        assert len(restored) == len(dataset)
        assert len(query_asset_interval(restored, "Transformer.service", profile["records"][0]["timestamp"], "2026-01-02T00:00:00Z")) == 4
        unavailable = deepcopy(spec)
        unavailable["scenario"]["limits"]["voltage_max_pu"] = .5
        rejected = await search_reliability(remote, unavailable, refs, weights, [{"dispatch_scale": 0}, {"dispatch_scale": .5}])
        assert rejected["status"] == "NO_FEASIBLE_CANDIDATE"
        result["fixture"] = "EXPERIMENTAL_SYNTHETIC_NOT_MANUSCRIPT"
        spec_output = os.environ.get("DERMS_DEMO_SPEC_OUTPUT")
        if spec_output:
            template = {**spec, "session_id": "REPLACE_WITH_LOCAL_SESSION_UUID", "references": refs, "weights": weights}
            Path(spec_output).write_text(json.dumps(template, indent=2), encoding="utf-8")
        output = os.environ.get("DERMS_DEMO_OUTPUT")
        if output:
            Path(output).write_text(json.dumps(result, indent=2), encoding="utf-8")
    finally:
        await service.close(created.session_id)
        await client.aclose()
