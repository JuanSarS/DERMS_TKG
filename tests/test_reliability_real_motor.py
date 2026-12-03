"""Optional cross-repository test; reads motor sources, writes only an isolated temp fixture."""
import json
import os
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

from backend.app.integrations.opendss_http import RemoteOpenDSS
from backend.app.services.reliability_runner import run_reliability


@pytest.mark.asyncio
async def test_real_motor_fixture_cycle(tmp_path, monkeypatch):
    motor_root = os.environ.get("MOTOR_REPO")
    if not motor_root:
        pytest.skip("MOTOR_REPO no configurado")
    root = Path(motor_root)
    monkeypatch.syspath_prepend(str(root))
    monkeypatch.setenv("AUTH_ENABLED", "false")
    from packages.contracts.models import CreateSimulationRequest
    from services.api_manager.api.routes import interactive, simulations
    from services.api_manager.main import app
    from services.api_manager.orchestration.simulation_service import SimulationService
    from services.api_manager.platform.settings import settings
    from services.simulation_worker import executor as worker_executor

    text = (root / "tests/fixtures/reliability/master.dss").read_text(encoding="utf-8")
    text = text.replace("normamps=100", "normamps=3")
    text += "\nNew Storage.bess bus1=load phases=3 kv=12.47 kwrated=2 kwhrated=8 %stored=50 %reserve=10 dispmode=external\n"
    master = tmp_path / "master.dss"
    master.write_text(text, encoding="utf-8")
    monkeypatch.setattr(settings, "auth_enabled", False)
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setattr(worker_executor, "resolve_worker_topology", lambda _: (master, None))
    executor = worker_executor.LocalSimulationExecutor()
    service = SimulationService(executor)
    monkeypatch.setattr(interactive, "simulation_service", service)
    monkeypatch.setattr(simulations, "simulation_service", service)
    created = await service.create(CreateSimulationRequest(topology="ieee13"), owner_id="dev-admin", is_admin=True)
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1")
    remote = RemoteOpenDSS(config={"base_url": "http://127.0.0.1"}, client=client)
    remote._get_token = AsyncMock(return_value="fixture")
    scenario = json.loads(Path("config/scenario_ieee13.json").read_text(encoding="utf-8"))
    scenario["time_steps"] = 2
    scenario["flexible_load"].update(slots_required=0, earliest_slot=0, latest_slot=1)
    profile = {"records": [
        {"timestamp": "2026-01-01T00:00:00+00:00", "load_kw": 2, "pv_kw": 0},
        {"timestamp": "2026-01-01T00:30:00+00:00", "load_kw": 2, "pv_kw": 0},
    ]}
    objective = json.loads(Path("config/objective.json").read_text(encoding="utf-8"))
    spec = {"session_id": created.session_id, "scenario": scenario, "profile": profile, "objective": objective,
            "engine_load_multipliers": [1, 1], "stress_asset": "Line.tail", "lambda_unit": "failures/mile/year",
            "increment_per_overload_hour": 0.1, "calibration_source": "ASSUMED synthetic fixture",
            "storage_element": "Storage.bess", "storage_bus": "load",
            "reliability_inputs": {"meter": "meter", "source": "ASSUMED synthetic fixture", "expected_customers": 10,
                "assets": [{"element": "Line.head", "fault_rate": 0.1, "repair_hours": 2, "permanent_percent": 100},
                           {"element": "Line.tail", "fault_rate": 0.2, "repair_hours": 3, "permanent_percent": 100}]}}
    try:
        result = await run_reliability(remote, spec)
        assert "RELIABILITY_EVALUATED" in result["stages"], result.get("reason")
        assert result["scenarios"]["baseline_stress"]["overload_hours"] > 0
        assert result["scenarios"]["baseline"]["status"] == "ZONE_ONLY"
        assert all(command["status"] == "APPLIED" for command in result["commands"])
        assert result["status"] == "SIMULATED_PENDING_ASSESSMENT"
        from backend.app.services.reliability_search import search_reliability
        spec["calibration_window_description"] = "ASSUMED one-hour synthetic exposure; no extrapolation"
        refs = dict.fromkeys(("overload", "utilization", "voltage", "throughput", "losses", "cost"), 1)
        weights = refs.copy()
        search = await search_reliability(remote, spec, refs, weights,
                                           [{"battery": 0.05}, {"battery": 0.2}])
        assert len(search["candidates"]) == 2
        assert all(c["assessment"]["status"] == "REJECTED" for c in search["candidates"])
        assert search["best_candidate_id"] is None  # Fixture has intentional overload.
    finally:
        await service.close(created.session_id)
        await client.aclose()
