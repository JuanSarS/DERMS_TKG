import json
from pathlib import Path

import pytest

from backend.app.services.case_c_sensitivity import adjusted_line_rate_failures_per_ft_year
from scripts.case_c_native_replay import (
    C0_ABS_TOL,
    _load_inputs,
    adjusted_line_rate_map,
    build_reliability_inputs,
    calculate,
    check_c0,
)

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "results/research_case_c/20261207T001431Z_e3032c47"


def exposure(asset_id, **values):
    row = {"asset_id": asset_id, "h_le1": 8760, "h_0_10": 0, "h_10_30": 0, "h_30_50": 0, "h_gt50": 0}
    row.update(values)
    return row


def test_unit_conversion_mile_coefficient_to_per_foot_native_rate():
    value = adjusted_line_rate_failures_per_ft_year(
        2e-5, exposure("Line.x", h_le1=0, h_10_30=8760)
    )
    assert value == pytest.approx(2e-5 + 5e-6 / 5280)


def test_rate_is_calculated_for_each_line_from_its_own_exposure():
    rates = adjusted_line_rate_map(
        {"Line.a": 1e-5, "Line.b": 1e-5},
        [exposure("Line.a"), exposure("Line.b", h_le1=0, h_30_50=8760)],
    )
    assert rates["Line.a"] == pytest.approx(1e-5)
    assert rates["Line.b"] == pytest.approx(1e-5 + 3e-5 / 5280)
    assert rates["Line.a"] != rates["Line.b"]


@pytest.mark.parametrize("rows", [
    [exposure("Line.a")],
    [exposure("Line.a"), exposure("Line.a")],
    [exposure("Line.a"), exposure("Line.c")],
])
def test_asset_correspondence_rejects_missing_duplicate_or_extra_lines(rows):
    with pytest.raises(ValueError, match="one-to-one"):
        adjusted_line_rate_map({"Line.a": 1e-5, "Line.b": 1e-5}, rows)


def test_archived_exposure_asset_ids_match_ieee13_line_inventory():
    model, manifest, exposures, selection, certs = _load_inputs(RUN_DIR)
    expected = {line["element"] for line in model["lines"]}
    assert manifest["run_id"] == "20261207T001431Z_e3032c47"
    assert selection["status"] == "NO_FEASIBLE_CANDIDATE"
    assert {row["asset_id"] for row in exposures["combined"]} == expected
    assert certs["CERT04_physical_feasibility"] == certs["CERT07_annual_stress_reliability"] == "FAIL"


def test_reliability_contract_keeps_transformers_customers_and_repairs():
    model = json.loads((RUN_DIR / "model_inputs.json").read_text(encoding="utf8"))
    _m, _manifest, exposures, _selected, _certs = _load_inputs(RUN_DIR)
    inputs, rates = build_reliability_inputs(model, exposures["idle"], "idle")
    expected = model["zone_validation"]["parameters"]
    assert inputs["expected_customers"] == model["customers"] == 15
    assert {x["element"] for x in inputs["assets"]} == {x["element"] for x in expected}
    for actual, base in zip(inputs["assets"], expected, strict=True):
        assert actual["repair_hours"] == base["repair_hours"]
        assert actual["permanent_percent"] == base["permanent_percent"]
        if actual["element"].startswith("Transformer."):
            assert actual["fault_rate"] == base["fault_rate"]
    assert sum(x["asset_type"] == "Line" for x in rates) == len(model["lines"])
    assert all(x["unit"] == "failures/ft/year" for x in rates if x["asset_type"] == "Line")


def test_contract_refuses_wrong_native_fault_rate_unit():
    model = json.loads((RUN_DIR / "model_inputs.json").read_text(encoding="utf8"))
    _m, _manifest, exposures, _selected, _certs = _load_inputs(RUN_DIR)
    model["zone_validation"]["parameters"][0]["fault_rate_unit"] = "failures/mile/year"
    with pytest.raises(ValueError, match="native failures/ft/year"):
        build_reliability_inputs(model, exposures["idle"], "idle")


def test_c0_baseline_reproduction_tolerance():
    _model, _manifest, _exposures, _selection, certs = _load_inputs(RUN_DIR)
    c0 = certs["_c0"]
    check_c0({
        "saidi_hours_per_customer_year": float(c0["SAIDI"]),
        "saifi_interruptions_per_customer_year": float(c0["SAIFI"]),
    }, c0)
    with pytest.raises(ValueError, match="C0 baseline mismatch"):
        check_c0({"saidi_hours_per_customer_year": float(c0["SAIDI"]) + 1e-6,
                  "saifi_interruptions_per_customer_year": float(c0["SAIFI"])}, c0)
    assert C0_ABS_TOL == 1e-10


class FakeAPI:
    def __init__(self, model, baseline):
        self.model = model
        self.baseline = baseline
        self.created = 0
        self.deleted = 0
        self.reliability_bodies = []

    def call(self, method, path, *, body=None):
        if method == "POST" and path == "/simulations":
            self.created += 1
            return {"session_id": f"session-{self.created}"}
        if method == "GET" and path.endswith("/research/v1/model/preflight"):
            return self.model
        if method == "POST" and path.endswith("/qsts/interactive/start"):
            return {"run_id": f"run-{self.created}", "phase": "ready", "completed_steps": 0}
        if method == "POST" and path.endswith("/reliability/evaluate"):
            self.reliability_bodies.append(body)
            inputs = body.get("inputs")
            params = self.model["zone_validation"]["parameters"]
            if inputs is None:
                zone = self.baseline
                output_params = params
            else:
                zone = {**self.baseline,
                        "saidi_hours_per_customer_year": self.baseline["saidi_hours_per_customer_year"] + 1e-6,
                        "saifi_interruptions_per_customer_year": self.baseline["saifi_interruptions_per_customer_year"] + 1e-7}
                unit = {x["element"].casefold(): x["fault_rate_unit"] for x in params}
                output_params = [{**x, "fault_rate_unit": unit[x["element"].casefold()]} for x in inputs["assets"]]
            return {"status": "ZONE_ONLY", "zone": zone, "parameters": output_params,
                    "model_fingerprint": self.model["model_fingerprint"], "engine_version": "TEST_NATIVE"}
        if method == "DELETE" and path.startswith("/simulations/"):
            self.deleted += 1
            return {}
        raise AssertionError((method, path))

    def close(self):
        pass


def test_native_endpoint_dispatch_c0_and_all_diagnostic_scenarios(tmp_path):
    model = json.loads((RUN_DIR / "model_inputs.json").read_text(encoding="utf8"))
    baseline = {
        "meter": "research", "customers": 15,
        "saidi_hours_per_customer_year": 0.4809091477272729,
        "saifi_interruptions_per_customer_year": 0.15830304924242428,
    }
    model["zone_validation"]["zone"] = baseline
    fake = FakeAPI(model, baseline)

    def factory(_endpoint, _credentials):
        return fake

    credentials = tmp_path / "credentials.json"
    credentials.write_text('{"username":"fixture","password":"not-used","base_url":"https://fixture.invalid"}')
    result = calculate(RUN_DIR, credentials, api_factory=factory)
    assert result["c0_reproduced"] is True
    assert len(result["results"]) == 6
    assert fake.created == fake.deleted == 6
    assert all(row["manual_context_steps_advanced"] == 0 for row in result["results"])
    assert fake.reliability_bodies[0] == {"run_id": "run-1"}
    assert result["annual_qsts_jobs_launched"] == result["qsts_steps_advanced"] == 0
    assert all(row["native_reliability"]["status"] == "ZONE_ONLY" for row in result["results"])
