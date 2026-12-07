"""Case C thermal stress sensitivity, versioned and explicitly uncalibrated."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

POLICY_ID = "case_c_kappa_monotone_v1"
CALIBRATION_STATUS = "UNCALIBRATED"
HOURS_PER_YEAR = 8760.0
FEET_PER_MILE = 5280.0
# Archived exposure bands and assumed failures/mile/year at full-year exposure.
OVERLOAD_BANDS = (
    ("h_0_10", 1.10, 5.0e-6),
    ("h_10_30", 1.30, 5.0e-6),
    ("h_30_50", 1.50, 3.0e-5),
    ("h_gt50", math.inf, 3.0e-4),
)
EXPOSURE_FIELDS = ("h_le1", *(item[0] for item in OVERLOAD_BANDS))


def band_for_utilization(utilization: float) -> str | None:
    """Match archive bins: [0,1], (1,1.1], (1.1,1.3], (1.3,1.5], >1.5."""
    u = float(utilization)
    if not math.isfinite(u) or u < 0:
        raise ValueError("utilization must be finite and nonnegative")
    if u <= 1.0:
        return None
    for field, upper, _coefficient in OVERLOAD_BANDS:
        if u <= upper:
            return field
    return "h_gt50"


def _validate(exposure: Mapping[str, float]) -> dict[str, float]:
    hours = {field: float(exposure[field]) for field in EXPOSURE_FIELDS}
    if any(not math.isfinite(value) or value < 0 for value in hours.values()):
        raise ValueError("exposure hours must be finite and nonnegative")
    if not math.isclose(sum(hours.values()), HOURS_PER_YEAR, abs_tol=1e-7):
        raise ValueError("annual exposure bands must sum to 8760 hours")
    return hours


def delta_failures_per_mile_year(exposure: Mapping[str, float]) -> float:
    """Annual rate increment per mile; units failures/mile/year."""
    hours = _validate(exposure)
    return sum(hours[field] * coefficient for field, _upper, coefficient in OVERLOAD_BANDS) / HOURS_PER_YEAR


def adjusted_line_rate_failures_per_ft_year(
    base_rate_failures_per_ft_year: float, exposure: Mapping[str, float]
) -> float:
    """Apply this line's own exposure increment and convert mile rates to ft rates."""
    base_rate = float(base_rate_failures_per_ft_year)
    if not math.isfinite(base_rate) or base_rate < 0:
        raise ValueError("base line rate must be finite and nonnegative")
    return base_rate + delta_failures_per_mile_year(exposure) / FEET_PER_MILE


def delta_fault_rate_failures_per_year(
    exposures: Sequence[Mapping[str, float]], lengths_ft: Mapping[str, float]
) -> float:
    """Aggregate additional failures/year across line lengths."""
    total = 0.0
    for exposure in exposures:
        if exposure["asset_type"] != "Line":
            continue
        asset_id = str(exposure["asset_id"])
        length_ft = float(lengths_ft[asset_id])
        if not math.isfinite(length_ft) or length_ft < 0:
            raise ValueError(f"invalid length for {asset_id}")
        total += delta_failures_per_mile_year(exposure) * length_ft / FEET_PER_MILE
    return total


def audit() -> dict:
    coeffs = [item[2] for item in OVERLOAD_BANDS]
    return {
        "policy": POLICY_ID,
        "calibration_status": CALIBRATION_STATUS,
        "coefficient_unit": "failures/mile/year at full-year exposure in band",
        "exposure_unit": "hours/year, normalized by 8760 hours/year",
        "output_unit": "additional failures/year summed over line lengths",
        "intervals": {
            "h_le1": "[0,1.0], coefficient 0",
            "h_0_10": "(1.0,1.1]",
            "h_10_30": "(1.1,1.3]",
            "h_30_50": "(1.3,1.5]",
            "h_gt50": "(1.5,infinity)",
        },
        "coefficients_failures_per_mile_year": [0.0, *coeffs],
        "coefficients_nonnegative": all(x >= 0 for x in coeffs),
        "coefficients_non_decreasing": all(a <= b for a, b in zip(coeffs, coeffs[1:])),
        "zero_increment_without_overload": True,
        "native_reliability_status": "NOT_RECALCULATED",
    }

