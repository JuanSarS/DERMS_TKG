from uuid import uuid4

import pytest

from backend.app.integrations.reliability_motor import ReliabilityMotor, motor_kw
from backend.app.services.reliability_objective import reliability_objective
from backend.app.services.reliability_runner import run_reliability


def test_sign_conversion_and_remote_rejection():
    assert motor_kw(-12) == 12
    assert motor_kw(3) == -3
    with pytest.raises(ValueError):
        ReliabilityMotor(type("Remote", (), {"base_url": "https://example.com"})())


def test_normalized_score_requires_valid_reference():
    values = dict(overload=2, utilization=1, voltage=1, losses=1, cost=10, throughput=4)
    refs = values.copy()
    weights = dict.fromkeys(values, 1)
    assert reliability_objective(values, refs, weights) == 6
    with pytest.raises(ValueError):
        reliability_objective(values, {**refs, "overload": 0}, weights)


class FakeMotor:
    base_url = "http://127.0.0.1:8443"

    def __init__(self, missing=False):
        self.calls = []
        self.missing = missing

    async def checked(self, method, path, **kwargs):
        self.calls.append((method, path, kwargs))
        if path.endswith("/start") or path.endswith("/restart"):
            return {"run_id": str(uuid4())}
        if path.endswith("/step"):
            return {"result": {"converged": True, "assets": [{"asset_id": "Line.tail"}]}}
        if path.endswith("/thermal-history"):
            return {"status": "EVALUATED", "lambda_adjusted": 0.2}
        if path.endswith("/reliability/evaluate"):
            return {"status": "ZONE_ONLY", "zone": {"saidi_hours_per_customer_year": 0.8,
                    "saifi_interruptions_per_customer_year": 0.3}}
        if "/controls/storage/" in path:
            return {"status": "MISSING_DEVICE" if self.missing else "APPLIED", "converged": True,
                    "observed_kw": kwargs["json"]["kw"], "soc_kwh": 50, "capacity_kwh": 100}
        raise AssertionError(path)


def spec():
    return {"session_id": str(uuid4()), "profile": {"records": [{"timestamp": "2026-01-01T00:00:00Z"}]},
            "scenario": {"time_steps": 1, "step_minutes": 30}, "objective": {},
            "engine_load_multipliers": [1.0], "reliability_inputs": {"assets": [{"element": "Line.tail", "fault_rate": 0.2}]},
            "stress_asset": "Line.tail", "lambda_unit": "failures/mile/year", "increment_per_overload_hour": 0.1,
            "calibration_source": "ASSUMED", "storage_element": "Storage.bess", "storage_bus": "load"}


@pytest.mark.asyncio
async def test_pipeline_uses_contract_and_reports_unpersisted_partial(monkeypatch):
    monkeypatch.setattr("backend.app.services.reliability_runner.resolve_constraints", lambda *args: ([{"availability": "AVAILABLE"}], None))
    monkeypatch.setattr("backend.app.services.reliability_runner.optimize", lambda *args, **kwargs: {"rows": [{"battery_kw": -5}]})
    remote = FakeMotor()
    result = await run_reliability(remote, spec())
    assert result["status"] == "SIMULATED_PENDING_ASSESSMENT"
    assert "RELIABILITY_EVALUATED" in result["stages"]
    call = next(x for x in remote.calls if "/controls/storage/" in x[1] and x[2]["json"]["kw"] != 0)
    assert call[2]["json"]["kw"] == 5
    assert result["optimization_scope"] == "OPERATIONAL_FINITE_SEARCH"


@pytest.mark.asyncio
async def test_missing_storage_cannot_be_mislabeled_validated(monkeypatch):
    monkeypatch.setattr("backend.app.services.reliability_runner.resolve_constraints", lambda *args: ([{"availability": "AVAILABLE"}], None))
    monkeypatch.setattr("backend.app.services.reliability_runner.optimize", lambda *args, **kwargs: {"rows": [{"battery_kw": -5}]})
    result = await run_reliability(FakeMotor(missing=True), spec())
    assert result["status"] == "PARTIAL"
    assert "RELIABILITY_EVALUATED" not in result["stages"]
    assert "Storage" in result["reason"]


def test_reliability_store_does_not_replace_last_good(tmp_path):
    from rdflib import Dataset

    from backend.app.persistence.sqlite_store import Store

    store = Store(tmp_path / "runs.sqlite")
    result = {"status": "PARTIAL", "scenarios": {"baseline": {"zone": {
        "meter": "meter", "saidi_hours_per_customer_year": 0.8,
        "saifi_interruptions_per_customer_year": 0.3}}}}
    run_id = store.save_reliability_result({}, {}, result)
    assert store.get_meta("last_good_run") is None
    saved = store.get_run(run_id)["result"]
    dataset = Dataset()
    dataset.parse(data=saved["evidence_nquads"], format="nquads")
    assert len(dataset) >= 6


@pytest.mark.asyncio
async def test_uncertain_command_is_journaled_and_never_replayed():
    from backend.app.integrations.opendss_http import UpstreamError
    class Lost(FakeMotor):
        async def checked(self, method, path, **kwargs):
            if path.endswith("/step"):
                self.calls.append((method, path, kwargs))
                raise UpstreamError("HTTP_503", "Acknowledgement lost")
            return await super().checked(method, path, **kwargs)
    remote, journal = Lost(), []
    result = await run_reliability(remote, spec(), checkpoint=lambda stage, data: journal.append((stage, data)))
    assert result["status"] == "RECONCILIATION_REQUIRED"
    assert sum(path.endswith("/step") for _, path, _ in remote.calls) == 1
    assert journal[-1][0] == "COMMAND_PENDING"
    assert journal[-1][1]["body"]["command_id"]
