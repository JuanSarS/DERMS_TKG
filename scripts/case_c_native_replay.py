"""Run native reliability-only Case C replay against the existing OpenDSS API."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from backend.app.services.case_c_sensitivity import (
    CALIBRATION_STATUS,
    POLICY_ID,
    adjusted_line_rate_failures_per_ft_year,
)

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = ("idle", "area_a", "area_b", "central", "combined")
C0_ABS_TOL = 1e-10


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _load_inputs(run_dir: Path) -> tuple[dict, dict, dict[str, list[dict]], dict, dict]:
    model = json.loads((run_dir / "model_inputs.json").read_text(encoding="utf8"))
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf8"))
    selected = json.loads((run_dir / "selected_action.json").read_text(encoding="utf8"))
    certs = {item["id"]: item["status"] for item in json.loads((run_dir / "certificates.json").read_text(encoding="utf8"))}
    if manifest.get("run_id") != "20261207T001431Z_e3032c47" or manifest.get("hours") != 8760:
        raise ValueError("Expected the requested complete-year Case C archive")
    if selected.get("status") != "NO_FEASIBLE_CANDIDATE":
        raise ValueError("The archived selection status must remain NO_FEASIBLE_CANDIDATE")
    if certs.get("CERT04_physical_feasibility") != "FAIL" or certs.get("CERT07_annual_stress_reliability") != "FAIL":
        raise ValueError("Archived CERT04 and CERT07 must remain FAIL")
    line_defs = {line["element"] for line in model["lines"]}
    if len(line_defs) != len(model["lines"]) or any(line.get("length_unit") != "ft" for line in model["lines"]):
        raise ValueError("Expected unique archived line IDs and lengths in ft")
    exposures: dict[str, list[dict]] = {}
    for row in _read_csv(run_dir / "annual_asset_exposure.csv"):
        if row["asset_type"] == "Line" and row["sensitivity"] == "NOMINAL_ASSUMED":
            exposures.setdefault(row["candidate_id"], []).append(row)
    for candidate in CANDIDATES:
        rows = exposures.get(candidate, [])
        ids = [row["asset_id"] for row in rows]
        if len(ids) != len(set(ids)) or set(ids) != line_defs:
            raise ValueError(f"Archived line exposures do not match model lines for {candidate}")
        for row in rows:
            annual_hours = sum(float(row[key]) for key in ("h_le1", "h_0_10", "h_10_30", "h_30_50", "h_gt50"))
            if not math.isclose(annual_hours, 8760.0, rel_tol=0, abs_tol=1e-7):
                raise ValueError(f"Incomplete annual exposure for {candidate}/{row['asset_id']}")
    native_rows = {
        row["candidate_id"]: row for row in _read_csv(run_dir / "reliability_results.csv")
        if row["sensitivity"] == "BASE" and row["candidate_id"] == "fixed"
    }
    if "fixed" not in native_rows:
        raise ValueError("Archived native fixed-rate C0 row is missing")
    return model, manifest, exposures, selected, {**certs, "_c0": native_rows["fixed"]}


def adjusted_line_rate_map(base_rates: dict[str, float], line_exposures: list[dict]) -> dict[str, float]:
    """Calculate each line rate independently, returned in failures/ft/year."""
    base_by_id = {key.casefold(): (key, float(rate)) for key, rate in base_rates.items()}
    exposure_by_id = {str(row["asset_id"]).casefold(): row for row in line_exposures}
    if len(exposure_by_id) != len(line_exposures) or set(base_by_id) != set(exposure_by_id):
        raise ValueError("Line exposure assets must match native line assets one-to-one")
    return {
        original: adjusted_line_rate_failures_per_ft_year(base_rate, exposure_by_id[key])
        for key, (original, base_rate) in base_by_id.items()
    }


def build_reliability_inputs(preflight: dict, line_exposures: list[dict], candidate: str) -> tuple[dict, list[dict]]:
    """Build the API ReliabilityInputs contract without changing non-line data."""
    zone_data = preflight["zone_validation"]
    parameters = zone_data["parameters"]
    line_parameters = [item for item in parameters if item["element"].casefold().startswith("line.")]
    if any(item["fault_rate_unit"].casefold() != "failures/ft/year" for item in line_parameters):
        raise ValueError("The policy coefficients must be converted to the native failures/ft/year unit")
    base_rates = {item["element"]: float(item["fault_rate"]) for item in line_parameters}
    adjusted = adjusted_line_rate_map(base_rates, line_exposures)
    assets = []
    audit_rates = []
    for item in parameters:
        element = item["element"]
        is_line = element.casefold().startswith("line.")
        rate = adjusted[element] if is_line else float(item["fault_rate"])
        assets.append({
            "element": element,
            "fault_rate": rate,
            "repair_hours": float(item["repair_hours"]),
            "permanent_percent": float(item["permanent_percent"]),
        })
        audit_rates.append({
            "element": element,
            "asset_type": "Line" if is_line else "Transformer",
            "base_fault_rate": float(item["fault_rate"]),
            "adjusted_fault_rate": rate,
            "increment_failures_per_mile_year": (rate - float(item["fault_rate"])) * 5280.0 if is_line else 0.0,
            "unit": item["fault_rate_unit"],
            "thermal_ageing": "NOT_EVALUATED" if not is_line else None,
        })
    inputs = {
        "meter": zone_data["zone"]["meter"],
        "assets": assets,
        "assume_restoration": bool(zone_data["assume_restoration"]),
        "source": f"UNCALIBRATED_SENSITIVITY:{POLICY_ID}; candidate={candidate}; archived annual exposures",
        "expected_customers": int(zone_data["zone"]["customers"]),
    }
    return inputs, audit_rates


def check_c0(zone: dict, archived: dict, tolerance: float = C0_ABS_TOL) -> None:
    expected = {
        "saidi_hours_per_customer_year": float(archived["SAIDI"]),
        "saifi_interruptions_per_customer_year": float(archived["SAIFI"]),
    }
    for key, target in expected.items():
        observed = float(zone[key])
        if not math.isclose(observed, target, rel_tol=0, abs_tol=tolerance):
            raise ValueError(f"C0 baseline mismatch for {key}: {observed} vs {target}")


class CaseCAPI:
    """Authenticated client for the already deployed HTTPS API; no secret logging."""

    def __init__(self, base_url: str, credentials: dict):
        if not base_url.startswith("https://"):
            raise ValueError("HTTPS endpoint required")
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(base_url=self.base_url, timeout=90, follow_redirects=False)
        health = self.client.get("/health")
        if health.status_code != 200 or health.json().get("status") != "ok":
            raise RuntimeError(f"OpenDSS API health failed (HTTP {health.status_code})")
        auth = self.client.post("/auth/token", data={"username": credentials["username"], "password": credentials["password"]})
        if auth.status_code != 200:
            raise RuntimeError(f"OpenDSS API authentication failed (HTTP {auth.status_code})")
        self.client.headers["Authorization"] = "Bearer " + auth.json()["access_token"]

    def call(self, method: str, path: str, *, body: dict | None = None) -> dict:
        response = self.client.request(method, path, json=body)
        if response.is_error:
            raise RuntimeError(f"OpenDSS API {method} {path} failed (HTTP {response.status_code})")
        return response.json() if response.content else {}

    def close(self) -> None:
        self.client.close()


def _check_live_preflight(live: dict, archived: dict) -> None:
    if live.get("status") != "READY" or live.get("model_fingerprint") != archived["model_fingerprint"]:
        raise ValueError("Live AWS preflight model differs from the archived Case C model")
    expected = {item["element"].casefold(): item for item in archived["zone_validation"]["parameters"]}
    actual = {item["element"].casefold(): item for item in live["zone_validation"]["parameters"]}
    if set(expected) != set(actual):
        raise ValueError("Live reliability assets differ from archived model inputs")
    for key, old in expected.items():
        new = actual[key]
        for field in ("fault_rate", "repair_hours", "permanent_percent"):
            if not math.isclose(float(old[field]), float(new[field]), rel_tol=1e-12, abs_tol=1e-14):
                raise ValueError(f"Live {field} differs for {old['element']}")
        if old["fault_rate_unit"] != new["fault_rate_unit"]:
            raise ValueError(f"Live rate unit differs for {old['element']}")
    if int(live["zone_validation"]["zone"]["customers"]) != int(archived["customers"]):
        raise ValueError("Live customer total differs from archived Case C")


def _run_scenario(api, model: dict, run_dir: Path, candidate: str | None, exposures: list[dict]) -> dict:
    scenario = "C0_FIXED_RATE" if candidate is None else "C1_STRESS_NO_DER" if candidate == "idle" else "C2_STRESS_TKG_DER"
    created = api.call("POST", "/simulations", body={"topology": "research_ieee13"})
    session_id = created["session_id"]
    try:
        prefix = f"/simulations/{session_id}"
        preflight = api.call("GET", prefix + "/research/v1/model/preflight")
        _check_live_preflight(preflight, model)
        state = api.call("POST", prefix + "/qsts/interactive/start", body={
            "duration_hours": 1,
            "step_minutes": 60,
            "profile_source": "constant",
            "load_multiplier": 1,
            "execution_mode": "manual",
            "interval_seconds": 30,
            "telemetry": False,
        })
        if state.get("phase") != "ready" or state.get("completed_steps") != 0:
            raise RuntimeError("Manual context did not initialize at step zero")
        body = {"run_id": state["run_id"]}
        rate_audit = []
        if candidate is not None:
            body["inputs"], rate_audit = build_reliability_inputs(preflight, exposures, candidate)
        native = api.call("POST", prefix + "/reliability/evaluate", body=body)
        if native.get("status") != "ZONE_ONLY" or native.get("zone") is None:
            raise RuntimeError(f"Native reliability did not return a valid zone for {scenario}")
        if native.get("model_fingerprint") != model["model_fingerprint"]:
            raise ValueError("Native reliability response fingerprint differs from archive")
        if not native.get("engine_version"):
            raise ValueError("Native reliability response omitted engine version")
        returned_rates = {item["element"].casefold(): item for item in native["parameters"]}
        for item in rate_audit:
            returned = returned_rates[item["element"].casefold()]
            if not math.isclose(float(returned["fault_rate"]), item["adjusted_fault_rate"], rel_tol=1e-12, abs_tol=1e-14):
                raise ValueError(f"Native response rate does not match requested rate for {item['element']}")
        physical = "REFERENCE_BASELINE"
        if candidate is not None:
            summary_path = run_dir / f"{candidate}_NOMINAL_ASSUMED" / "summary.json"
            previous = json.loads(summary_path.read_text(encoding="utf8"))
            if previous["operational_status"] != "VIOLATION_REMAINS":
                raise ValueError(f"Expected infeasible diagnostic candidate: {candidate}")
            physical = "INFEASIBLE_DIAGNOSTIC_COMPARATOR"
        return {
            "scenario": scenario,
            "candidate": candidate or "fixed",
            "session_id": session_id,
            "run_id": state["run_id"],
            "manual_context_steps_advanced": int(state["completed_steps"]),
            "native_reliability": native,
            "rates_by_asset": rate_audit if candidate is not None else [
                {
                    **item,
                    "asset_type": "Line" if item["element"].casefold().startswith("line.") else "Transformer",
                    "base_fault_rate": item["fault_rate"],
                    "adjusted_fault_rate": item["fault_rate"],
                    "increment_failures_per_mile_year": 0.0,
                    "thermal_ageing": "NOT_EVALUATED" if item["element"].casefold().startswith("transformer.") else None,
                }
                for item in native["parameters"]
            ],
            "physical_status": physical,
            "session_cleanup": "PENDING",
        }
    finally:
        api.call("DELETE", f"/simulations/{session_id}")


def calculate(run_dir: Path, credentials_path: Path, base_url: str | None = None, api_factory=CaseCAPI) -> dict:
    run_dir = run_dir.resolve()
    model, manifest, exposures, _selected, certs = _load_inputs(run_dir)
    credentials_path = credentials_path.resolve()
    credentials = json.loads(credentials_path.read_text(encoding="utf-8-sig"))
    endpoint = base_url or manifest["base_url"]
    api = api_factory(endpoint, credentials)
    results = []
    try:
        results.append(_run_scenario(api, model, run_dir, None, []))
        c0_zone = results[0]["native_reliability"]["zone"]
        check_c0(c0_zone, certs["_c0"])
        for candidate in CANDIDATES:
            results.append(_run_scenario(api, model, run_dir, candidate, exposures[candidate]))
    finally:
        api.close()
    idle = next(row["native_reliability"]["zone"] for row in results if row["candidate"] == "idle")
    for row in results:
        zone = row["native_reliability"]["zone"]
        row["relative_vs_idle"] = {
            "saidi": (zone["saidi_hours_per_customer_year"] - idle["saidi_hours_per_customer_year"]) / idle["saidi_hours_per_customer_year"],
            "saifi": (zone["saifi_interruptions_per_customer_year"] - idle["saifi_interruptions_per_customer_year"]) / idle["saifi_interruptions_per_customer_year"],
        }
        row["session_cleanup"] = "DELETED"
    hashes = {
        name: hashlib.sha256((run_dir / name).read_bytes()).hexdigest()
        for name in (
            "annual_asset_exposure.csv", "model_inputs.json", "manifest.json",
            "reliability_results.csv", "selected_action.json", "certificates.json",
        )
    }
    for candidate in CANDIDATES:
        relative = f"{candidate}_NOMINAL_ASSUMED/summary.json"
        hashes[relative] = hashlib.sha256((run_dir / relative).read_bytes()).hexdigest()
    for name, path in (
        ("case_c_sensitivity.py", ROOT / "backend/app/services/case_c_sensitivity.py"),
        ("case_c_native_replay.py", Path(__file__).resolve()),
    ):
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    endpoint_origin = urlsplit(endpoint).scheme + "://" + urlsplit(endpoint).netloc
    engine_versions = sorted({row["native_reliability"]["engine_version"] for row in results})
    if len(engine_versions) != 1:
        raise ValueError("Engine version changed across clean candidate contexts")
    return {
        "policy": POLICY_ID,
        "policy_status": "UNCALIBRATED_SENSITIVITY",
        "source_run": manifest["run_id"],
        "model_fingerprint": model["model_fingerprint"],
        "endpoint_origin": endpoint_origin,
        "engine_version": engine_versions[0],
        "c0_absolute_tolerance": C0_ABS_TOL,
        "c0_reproduced": True,
        "results": results,
        "transformer_thermal_ageing": "NOT_EVALUATED",
        "selection_status": "NO_FEASIBLE_CANDIDATE",
        "CERT04": certs["CERT04_physical_feasibility"],
        "CERT07": certs["CERT07_annual_stress_reliability"],
        "interpretation": "C2 candidates are physically infeasible diagnostic comparators; reliability differences do not establish feasible operational benefit.",
        "annual_qsts_jobs_launched": 0,
        "qsts_steps_advanced": 0,
        "reliability_endpoint": "/simulations/{session_id}/reliability/evaluate -> WorkerReliability -> evaluate_reliability -> DoReliabilityCalc",
        "source_paths": {
            "annual_asset_exposure.csv": str(run_dir / "annual_asset_exposure.csv"),
            "model_inputs.json": str(run_dir / "model_inputs.json"),
            "manifest.json": str(run_dir / "manifest.json"),
            "credentials_file": str(credentials_path),
            "policy_module": str(ROOT / "backend/app/services/case_c_sensitivity.py"),
            "replay_script": str(Path(__file__).resolve()),
            "reliability_results.csv": str(run_dir / "reliability_results.csv"),
            "certificates.json": str(run_dir / "certificates.json"),
            "selected_action.json": str(run_dir / "selected_action.json"),
            "candidate_summaries": {
                candidate: str(run_dir / f"{candidate}_NOMINAL_ASSUMED/summary.json")
                for candidate in CANDIDATES
            },
        },
        "source_sha256": hashes,
    }


def write_results(data: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "case_c_native_replay.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    columns = ["scenario", "candidate", "SAIDI", "SAIFI", "relative_SAIDI_vs_idle", "relative_SAIFI_vs_idle", "policy", "physical_status", "line_rates_json"]
    with (output_dir / "case_c_native_replay.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in data["results"]:
            native, relative = row["native_reliability"], row["relative_vs_idle"]
            line_rates = [rate for rate in row["rates_by_asset"] if rate.get("asset_type") == "Line"]
            writer.writerow({
                "scenario": row["scenario"],
                "candidate": row["candidate"],
                "SAIDI": native["zone"]["saidi_hours_per_customer_year"],
                "SAIFI": native["zone"]["saifi_interruptions_per_customer_year"],
                "relative_SAIDI_vs_idle": relative["saidi"],
                "relative_SAIFI_vs_idle": relative["saifi"],
                "policy": data["policy"],
                "physical_status": row["physical_status"],
                "line_rates_json": json.dumps(line_rates, separators=(",", ":")),
            })
    lines = [
        "# Case C native reliability replay", "",
        f'Policy: {data["policy"]} ({data["policy_status"]}). Model fingerprint: {data["model_fingerprint"]}.',
        f'C0 reproduces archived native baseline within absolute tolerance {data["c0_absolute_tolerance"]}: {data["c0_reproduced"]}.',
        "The deployed reliability endpoint executed on the existing OpenDSS engine. Six clean sessions were created and deleted. Each manual context remained at step zero; no annual QSTS job or step was run.", "",
        "| Scenario | Candidate | SAIDI (h/customer/year) | SAIFI (interruptions/customer/year) | Relative SAIDI vs idle | Relative SAIFI vs idle | Physical status |", "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in data["results"]:
        zone, rel = row["native_reliability"]["zone"], row["relative_vs_idle"]
        lines.append(f'| {row["scenario"]} | {row["candidate"]} | {zone["saidi_hours_per_customer_year"]:.12g} | {zone["saifi_interruptions_per_customer_year"]:.12g} | {rel["saidi"]:.9g} | {rel["saifi"]:.9g} | {row["physical_status"]} |')
    lines += [
        "", "Per-line adjusted rates (failures/ft/year), repairs, permanent fractions, transformers, protection devices, customers and topology are preserved in the native response and JSON. Transformer thermal ageing is NOT_EVALUATED.",
        "The policy remains UNCALIBRATED_SENSITIVITY. C2 results are diagnostic comparators only; all evaluated actions remain physically infeasible and do not demonstrate an operational benefit.",
        "", "Input file paths and SHA-256 digests are recorded in the JSON. The prior evidence folder and its artifact hashes were not modified.", "",
    ]
    (output_dir / "case_c_native_replay_audit.md").write_text("\n".join(lines), encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--credentials", type=Path, default=ROOT.parent / "DERMS_TKG/secrets/opendss.local.json")
    parser.add_argument("--base-url")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = calculate(args.run_dir, args.credentials, args.base_url)
    write_results(result, args.output_dir)
    print(f"NATIVE_REPLAY PASS C0=verified scenarios={len(result['results'])} policy={POLICY_ID} annual_qsts=0 steps=0")


if __name__ == "__main__":
    main()
