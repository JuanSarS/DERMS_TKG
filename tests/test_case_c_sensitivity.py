import pytest

from backend.app.services.case_c_sensitivity import (
    CALIBRATION_STATUS, HOURS_PER_YEAR, OVERLOAD_BANDS, POLICY_ID, audit,
    band_for_utilization, delta_failures_per_mile_year,
    delta_fault_rate_failures_per_year,
)


def annual(**changes):
    result = {"h_le1": HOURS_PER_YEAR, "h_0_10": 0, "h_10_30": 0, "h_30_50": 0, "h_gt50": 0}
    result.update(changes)
    return result


def test_policy_version_calibration_and_monotonicity():
    coefficients = [item[2] for item in OVERLOAD_BANDS]
    result = audit()
    assert POLICY_ID.endswith("_v1")
    assert CALIBRATION_STATUS == "UNCALIBRATED"
    assert result["coefficients_nonnegative"] and result["coefficients_non_decreasing"]
    assert all(a <= b for a, b in zip(coefficients, coefficients[1:]))


def test_no_overload_has_zero_increment():
    assert delta_failures_per_mile_year(annual()) == 0


@pytest.mark.parametrize(("u", "expected"), [
    (1.0, None), (1.000001, "h_0_10"), (1.1, "h_0_10"),
    (1.100001, "h_10_30"), (1.3, "h_10_30"), (1.300001, "h_30_50"),
    (1.5, "h_30_50"), (1.500001, "h_gt50"),
])
def test_archive_band_boundaries(u, expected):
    assert band_for_utilization(u) == expected


def test_hour_normalization_and_units():
    assert delta_failures_per_mile_year(annual(h_le1=8759, h_0_10=1)) == pytest.approx(5e-6 / 8760)


def test_aggregate_converts_line_feet_to_miles_and_skips_transformers():
    line = {"asset_id": "Line.test", "asset_type": "Line", **annual(h_le1=0, h_0_10=8760)}
    transformer = {"asset_id": "Transformer.test", "asset_type": "Transformer", **annual()}
    assert delta_fault_rate_failures_per_year([line, transformer], {"Line.test": 5280}) == pytest.approx(5e-6)


@pytest.mark.parametrize("exposure", [
    {"h_le1": -1, "h_0_10": 8761, "h_10_30": 0, "h_30_50": 0, "h_gt50": 0},
    {"h_le1": 8000, "h_0_10": 0, "h_10_30": 0, "h_30_50": 0, "h_gt50": 0},
    {"h_le1": float("nan"), "h_0_10": 760, "h_10_30": 0, "h_30_50": 0, "h_gt50": 0},
])
def test_invalid_exposures_fail_closed(exposure):
    with pytest.raises(ValueError):
        delta_failures_per_mile_year(exposure)
