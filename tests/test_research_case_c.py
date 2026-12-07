"""RDF boundary, topology, energy and calendar gates (no fabricated engine results)."""

from datetime import datetime, timedelta

import pytest
from rdflib import Literal

from backend.app.services.research_case_c import TKG, CaseGraph, complete_year, score


def model():
    return {
        "model_fingerprint": "test",
        "engine_version": "RDF_ONLY_FIXTURE",
        "branches": [
            {"element": "Line.650632", "bus_from": "source", "bus_to": "a"},
            {"element": "Line.tail", "bus_from": "a", "bus_to": "b"},
        ],
        "storage": [
            {
                "element": "Storage.area_b",
                "bus": "b",
                "rated_kw": 10.0,
                "capacity_kwh": 100.0,
                "soc_kwh": 60.0,
                "reserve_kwh": 20.0,
                "charge_efficiency_percent": 95.0,
                "discharge_efficiency_percent": 95.0,
            }
        ],
    }


def test_exact_half_open_interval_and_topological_connection():
    g = CaseGraph(model(), "test", "2025-01-01T00:00:00-05:00", 24)
    asset = str(g.asset("Storage.area_b"))
    assert asset in g.available(g.event_start - timedelta(microseconds=1))
    assert asset not in g.available(g.event_start)
    assert asset not in g.available(g.event_end - timedelta(microseconds=1))
    assert asset in g.available(g.event_end)
    assert not g.available(g.start, branch="Line.missing")
    assert not g.available(g.start, power=11)
    assert not g.available(g.start, required=41)
    assert not g.available(g.end)


def test_missing_energy_and_invalid_initial_soc_fail_closed():
    pf = model()
    pf["storage"][0]["soc_kwh"] = 10
    with pytest.raises(ValueError):
        CaseGraph(pf, "bad", "2025-01-01T00:00:00-05:00", 24)


def test_contradictory_rdf_and_wrong_units_fail_closed():
    g = CaseGraph(model(), "test", "2025-01-01T00:00:00-05:00", 24)
    state = g.g.value(g.asset("Storage.area_b"), TKG.hasState)
    g.add(state, TKG.available, Literal(False))
    with pytest.raises(ValueError, match="contradictory"):
        g.available(g.start)
    g.g.remove((state, TKG.available, Literal(False)))
    g.g.set((state, TKG.powerUnit, Literal("MW")))
    with pytest.raises(ValueError, match="units"):
        g.available(g.start)
    pf = model()
    del pf["storage"][0]["reserve_kwh"]
    with pytest.raises(KeyError):
        CaseGraph(pf, "bad", "2025-01-01T00:00:00-05:00", 24)


def test_calendar_rejects_gaps_duplicates_naive_leap_and_partial():
    start = datetime.fromisoformat("2025-01-01T00:00:00-05:00")
    rows = [
        {"timestamp": (start + timedelta(hours=i)).isoformat(), "load_multiplier": 1}
        for i in range(8760)
    ]
    assert complete_year(rows)
    assert not complete_year(rows[:-1])
    rows[5] = rows[4]
    assert not complete_year(rows)
    assert not complete_year([{"timestamp": "2024-01-01T00:00:00Z", "load_multiplier": 1}] * 8760)


def test_reliability_objective_requires_valid_normalization():
    assert score(2, 1, 2, 1) == 1
    assert score(1, 0.5, 2, 1) == 0.5
    for args in [(1, 1, 0, 1), (1, float("nan"), 1, 1), (-1, 1, 1, 1)]:
        with pytest.raises(ValueError):
            score(*args)


def test_window_report_cannot_publish_annual_stress_indices(tmp_path):
    from scripts.case_c_report import report_text

    report_text(tmp_path, {"complete_calendar_year": False, "hours": 24}, {}, [], {}, {})
    text = (tmp_path / "RESULTS.md").read_text(encoding="utf8")
    assert "WINDOW_EXPOSURE_ONLY" in text
    assert "sin extrapolar" in text
    assert "C1_STRESS_NO_DER" not in text
