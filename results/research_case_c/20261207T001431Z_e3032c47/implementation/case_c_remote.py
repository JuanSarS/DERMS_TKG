"""Reproducible remote OpenDSS Case C. Never logs credentials or deploys AWS."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import httpx
from rdflib import RDF, Literal, URIRef

from backend.app.services.research_case_c import (
    AVAILABILITY_QUERY,
    TKG,
    CaseGraph,
    complete_year,
    digest,
    score,
)
from backend.app.settings import ROOT

SENSITIVITY = {"LOW": "minimum", "NOMINAL_ASSUMED": "midpoint", "HIGH": "maximum"}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf8"
    )


def table(path, rows, columns=None):
    columns = columns or list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


class Remote:
    def __init__(self, config, base):
        self.client = httpx.Client(base_url=base, timeout=60, follow_redirects=False)
        if self.client.get("/health").json().get("status") != "ok":
            raise RuntimeError("Remote health failed")
        r = self.client.post("/auth/token", data={k: config[k] for k in ("username", "password")})
        if r.status_code != 200:
            raise RuntimeError(f"Authentication failed HTTP {r.status_code}")
        self.client.headers["Authorization"] = "Bearer " + r.json()["access_token"]

    def call(self, method, path, **kwargs):
        for attempt in range(4):
            try:
                r = self.client.request(method, path, **kwargs)
                if r.status_code in (429, 502, 503, 504) and method == "GET" and attempt < 3:
                    time.sleep(2 + attempt * 2)
                    continue
                if r.is_error:
                    raise RuntimeError(f"HTTP {r.status_code} {method} {path}")
                return r.json() if r.content else {}
            except httpx.TransportError:
                if method != "GET" or attempt == 3:
                    raise RuntimeError(f"Transport error {method} {path}") from None
                time.sleep(2)
        raise RuntimeError("Retry exhausted")


def execute(remote, base, folder, candidate, sensitivity, profile, preflight):
    """Persist request/job before polling; restart never submits a duplicate job."""
    target = folder / f"{candidate['candidate_id']}_{sensitivity}"
    target.mkdir(exist_ok=True)
    spec = {
        "command_id": str(uuid4()),
        "scenario": candidate["candidate_id"],
        "config": {
            "duration_hours": len(profile),
            "step_minutes": 60,
            "telemetry": True,
            "simulation_start": profile[0]["timestamp"],
            "profile_source": "values",
            "load_multipliers": [float(x["load_multiplier"]) for x in profile],
        },
        "plans": candidate["plans"],
        "stress_policy": {
            "selection": SENSITIVITY[sensitivity],
            "interpretation": "EQ4_ANNUAL_RATE_ASSUMPTION",
            "below_ten_percent": "slight_upper_bound",
            "source": "UNCALIBRATED_SENSITIVITY; docs/research_case_c/SOURCE_AUDIT.md",
        },
        "validity": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS",
    }
    handle = target / "job.json"
    if (target / "request.json").exists():
        saved = json.loads((target / "request.json").read_text(encoding="utf8"))
        expected = {k: v for k, v in spec.items() if k != "command_id"}
        actual = {k: v for k, v in saved.items() if k != "command_id"}
        if expected != actual:
            raise ValueError("Resume request differs; use a new evidence folder")
    if (target / "summary.json").exists():
        result = json.loads((target / "summary.json").read_text(encoding="utf8"))
        series = target / "series.jsonl"
        if hashlib.sha256(series.read_bytes()).hexdigest() != result["series_sha256"]:
            raise ValueError("Recorded series hash changed")
        return result
    if handle.exists():
        job = json.loads(handle.read_text(encoding="utf8"))
    else:
        write(target / "request.json", spec)
        job = remote.call("POST", base + "/research/v1/reliability/scenarios", json=spec)
        write(handle, job)
    jid = job["job_id"]
    started, last_progress = time.monotonic(), -1
    while job["status"] in ("RUNNING", "QUEUED"):
        done = job.get("completed_steps", 0)
        if done // 1000 != last_progress // 1000:
            print(candidate["candidate_id"], sensitivity, job["status"], done, flush=True)
            last_progress = done
        if time.monotonic() - started > 3600:
            raise RuntimeError("Job polling timeout; use --resume; native job was not resubmitted")
        time.sleep(2)
        job = remote.call("GET", base + "/research/v1/scenario-status/" + jid)
        write(target / "status.json", job)
    if job["status"] != "COMPLETED":
        write(target / "failed_job.json", job)
        raise RuntimeError("Native job did not complete: " + job["status"])
    result = job["result"]
    if result["model_fingerprint"] != preflight["model_fingerprint"]:
        raise ValueError("Model fingerprint changed")
    if result["initial_storage"] != preflight["storage"]:
        raise ValueError("Candidates did not start from identical native SOC")
    if result["converged_steps"] != len(profile):
        raise ValueError("Incomplete convergence")
    # Download every native timestep, including all asset currents and Storage readback.
    series = target / "series.jsonl"
    after = 0
    with series.open("w", encoding="utf8") as f:
        while after < len(profile):
            page = remote.call(
                "GET",
                base + "/research/v1/asset-series/" + jid,
                params={"after_step": after, "limit": 240},
            )
            if not page["rows"]:
                raise ValueError("Empty native series page")
            for row in page["rows"]:
                if row["step"] != after + 1:
                    raise ValueError("Native series gap")
                expected = datetime.fromisoformat(profile[after]["timestamp"])
                if datetime.fromisoformat(row["interval_start_local"]) != expected:
                    raise ValueError("Native timestamp mismatch")
                f.write(json.dumps(row, allow_nan=False) + "\n")
                after += 1
    result.update(
        job_id=jid,
        candidate_id=candidate["candidate_id"],
        sensitivity=sensitivity,
        session_id=base.split("/")[-1],
        series_sha256=hashlib.sha256(series.read_bytes()).hexdigest(),
    )
    write(target / "summary.json", result)
    print(candidate["candidate_id"], sensitivity, "COMPLETED", after, flush=True)
    return result


def analyse_series(path, candidate):
    assets, confirmed, max_error, soc_ok, converged, rows = {}, 0, 0.0, True, True, 0
    soc_min, soc_max = 100.0, 0.0
    charge_expected, charge_confirmed, charge_limited, charge_other_mismatch = 0, 0, 0, 0
    requested = {p["element"].casefold(): p["kw"] for p in candidate["plans"]}
    for line in path.open(encoding="utf8"):
        row = json.loads(line)
        rows += 1
        converged &= row["converged"]
        for s in row["storage"]:
            before, after = s["soc_before_kwh"], s["soc_after_kwh"]
            soc_ok &= min(before, after) >= s["reserve_kwh"] - 1e-5
            soc_ok &= max(before, after) <= s["capacity_kwh"] + 1e-5
            soc_min = min(soc_min, s["soc_after_percent"])
            soc_max = max(soc_max, s["soc_after_percent"])
            plan = requested.get(s["asset_id"].casefold())
            if plan and plan[rows - 1] > 0:
                error = abs(s["observed_kw"] - plan[rows - 1])
                max_error = max(error, max_error)
                if error <= max(0.1, 0.01 * abs(plan[rows - 1])):
                    confirmed += 1
            if plan and plan[rows - 1] < 0:
                charge_expected += 1
                error = abs(s["observed_kw"] - plan[rows - 1])
                if error <= max(0.1, 0.01 * abs(plan[rows - 1])):
                    charge_confirmed += 1
                elif max(before, after) >= s["capacity_kwh"] - 1e-5:
                    charge_limited += 1
                else:
                    charge_other_mismatch += 1
        for a in row["assets"]:
            item = assets.setdefault(
                a["asset_id"],
                {
                    "asset_id": a["asset_id"],
                    "asset_type": a["asset_type"],
                    "h_le1": 0.0,
                    "h_0_10": 0.0,
                    "h_10_30": 0.0,
                    "h_30_50": 0.0,
                    "h_gt50": 0.0,
                    "max_u": 0.0,
                    "source": "OBSERVED_FROM_OPENDSS",
                },
            )
            u = a["utilization"]
            if u is None:
                raise ValueError("Missing native asset rating")
            band = (
                "h_le1"
                if u <= 1
                else "h_0_10"
                if u <= 1.1
                else "h_10_30"
                if u <= 1.3
                else "h_30_50"
                if u <= 1.5
                else "h_gt50"
            )
            item[band] += row["duration_hours"]
            item["max_u"] = max(item["max_u"], u)
    expected = sum(sum(v > 0 for v in p["kw"]) for p in candidate["plans"])
    return {
        "steps": rows,
        "converged": converged,
        "soc_ok": soc_ok,
        "soc_min_percent": soc_min,
        "soc_max_percent": soc_max,
        "discharge_steps_expected": expected,
        "discharge_steps_confirmed": confirmed,
        "max_discharge_error_kw": max_error,
        "charge_steps_expected": charge_expected,
        "charge_steps_confirmed": charge_confirmed,
        "charge_steps_limited_at_capacity": charge_limited,
        "charge_steps_other_mismatch": charge_other_mismatch,
        "full_plan_tracking_exact": expected == confirmed and charge_expected == charge_confirmed,
        "setpoint_confirmed": expected > 0 and expected == confirmed,
        "assets": list(assets.values()),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--engine-repo", type=Path, required=True)
    p.add_argument("--base-url", default="")
    p.add_argument("--hours", type=int, default=8760)
    p.add_argument("--resume", type=Path)
    args = p.parse_args()
    if not 24 <= args.hours <= 8760:
        raise ValueError("Use 24..8760 hours; short runs cannot certify annual reliability")
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8]
    folder = args.resume or ROOT / "results/research_case_c" / run_id
    folder.mkdir(parents=True, exist_ok=bool(args.resume))
    print("EVIDENCE", folder, flush=True)
    # Resolve a missing URL before validation; credentials never leave this process.
    config = json.loads((ROOT / "secrets/opendss.local.json").read_text(encoding="utf-8-sig"))
    base_url = args.base_url or config.get("base_url")
    source_url = "--base-url" if args.base_url else "secrets/opendss.local.json"
    if not base_url:
        manifests = sorted(
            (args.engine_repo / "docs/evidence/deployments").glob("*/deploy_manifest.json")
        )
        if not manifests:
            raise ValueError("Empty base_url and no deployment manifest; specify --base-url")
        source_url = str(manifests[-1])
        base_url = json.loads(manifests[-1].read_text(encoding="utf-8-sig"))["base_url"]
    if not base_url.startswith("https://"):
        raise ValueError("HTTPS endpoint required")
    manifest_file = folder / "manifest.json"
    previous = (
        json.loads(manifest_file.read_text(encoding="utf8")) if manifest_file.exists() else None
    )
    if previous:
        run_id = previous["run_id"]
        if previous["base_url"] != base_url or previous["hours"] != args.hours:
            raise ValueError("Resume configuration differs")
    manifest = previous or {
        "run_id": run_id,
        "utc": datetime.now(UTC).isoformat(),
        "title": "Temporal Knowledge Graph-Assisted DERMS for Traceable Reliability-Aware Decision Support in Distribution Networks",
        "base_url": base_url,
        "url_source": source_url,
        "hours": args.hours,
        "derms_commit": git(ROOT, "rev-parse", "HEAD"),
        "engine_local_commit": git(args.engine_repo, "rev-parse", "HEAD"),
        "engine_commit_scope": "LOCAL_REFERENCE_ONLY; remote engine version/fingerprint recorded separately",
        "python_executable": sys.executable,
        "python_base": sys.base_prefix,
        "classification": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS; MODEL-CONDITIONAL SENSITIVITY",
        "status": "RUNNING",
        "command": subprocess.list2cmdline([sys.executable, "-X", "utf8", *sys.argv]),
    }
    write(manifest_file, manifest)
    certs = {}
    for n, name in enumerate(
        [
            "temporal_constraint",
            "invalid_candidate_filtered",
            "valid_candidate_opendss",
            "physical_feasibility",
            "provenance_trace",
            "baseline_reliability",
            "annual_stress_reliability",
        ],
        1,
    ):
        certs[n] = {
            "id": f"CERT{n:02}_{name}",
            "status": "NOT_RUN",
            "utc": manifest["utc"],
            "derms_commit": manifest["derms_commit"],
            "command": manifest["command"],
        }

    def cert(n, ok, criterion, evidence):
        certs[n].update(status="PASS" if ok else "FAIL", criterion=criterion, evidence=evidence)
        write(folder / (certs[n]["id"] + ".json"), certs[n])

    remote = None
    try:
        remote = Remote(config, base_url)
        if previous and previous.get("session_id"):
            sid = previous["session_id"]
        else:
            sid = remote.call("POST", "/simulations", json={"topology": "research_ieee13"})[
                "session_id"
            ]
            manifest["session_id"] = sid
            write(manifest_file, manifest)
        base = "/simulations/" + sid
        pf = remote.call("GET", base + "/research/v1/model/preflight")
        write(folder / "model_inputs.json", pf)
        if pf["status"] != "READY":
            raise ValueError("Native preflight is not READY")
        profile_path = args.engine_repo / "data/research/ieee13/annual_profile.csv"
        with profile_path.open(encoding="utf8") as f:
            full_profile = list(csv.DictReader(f))
        if not complete_year(full_profile):
            raise ValueError("Source calendar is not a complete non-leap year")
        profile = full_profile[: args.hours]
        manifest.update(
            profile_file_sha256=hashlib.sha256(profile_path.read_bytes()).hexdigest(),
            model_fingerprint=pf["model_fingerprint"],
            engine_version=pf["engine_version"],
            complete_calendar_year=complete_year(profile),
            timezone="America/Bogota",
        )
        table(folder / "profile.csv", profile)
        graph = CaseGraph(pf, run_id, profile[0]["timestamp"], args.hours)
        probes = {
            label: str(graph.asset("Storage.area_b")) in graph.available(at)
            for label, at in [
                ("before", graph.event_start - timedelta(microseconds=1)),
                ("during", graph.event_start),
                ("after", graph.event_end),
            ]
        }
        cert(
            1,
            list(probes.values()) == [True, False, True],
            "SPARQL availability true/false/true across exact half-open maintenance interval",
            {"probes": probes, "event_uri": str(graph.event), "query": "availability.sparql"},
        )
        (folder / "availability.sparql").write_text(AVAILABILITY_QUERY, encoding="utf8")
        candidates = graph.candidates(args.hours)
        write(folder / "candidates.json", candidates)
        filter_rows = [
            {
                k: c[k]
                for k in ("candidate_id", "uri", "admissible", "rejection_reason", "event_uri")
            }
            for c in candidates
        ]
        table(folder / "raw_candidates.csv", filter_rows)
        table(folder / "tkg_filter.csv", filter_rows)
        table(folder / "rejected_candidates.csv", [r for r in filter_rows if not r["admissible"]])
        cert(
            2,
            any(c["candidate_id"] == "blocked" and not c["admissible"] for c in candidates),
            "Unavailable candidate rejected before submitting ANY native job",
            {
                "filtered_before_jobs": True,
                "event_uri": str(graph.event),
                "rejected": "rejected_candidates.csv",
            },
        )
        graph.g.serialize(folder / "trace.ttl", format="turtle")
        admissible = [c for c in candidates if c["admissible"]]
        summaries, analysed = [], {}
        for c in admissible:
            r = execute(remote, base, folder, c, "NOMINAL_ASSUMED", profile, pf)
            summaries.append(r)
            analysed[c["candidate_id"]] = analyse_series(
                folder / f"{c['candidate_id']}_NOMINAL_ASSUMED/series.jsonl", c
            )
            if c["candidate_id"] == "idle" and not (folder / "causal_filter.json").exists():
                from scripts.case_c_report import seed_observation

                seed_observation(folder)
        write(folder / "physical_readback.json", analysed)
        baseline = next(r for r in summaries if r["candidate_id"] == "idle")
        ref = baseline["reliability"]["zone"]
        scores = []
        for r in summaries:
            a = analysed[r["candidate_id"]]
            z = r["reliability"]["zone"]
            feasible = (
                r["operational_status"] == "FULLY_FEASIBLE"
                and a["soc_ok"]
                and (r["candidate_id"] == "idle" or a["setpoint_confirmed"])
            )
            scores.append(
                {
                    "candidate_id": r["candidate_id"],
                    "feasible": feasible,
                    "status": r["operational_status"],
                    "SAIDI": z["saidi_hours_per_customer_year"],
                    "SAIFI": z["saifi_interruptions_per_customer_year"],
                    "J_reliability": score(
                        z["saidi_hours_per_customer_year"],
                        z["saifi_interruptions_per_customer_year"],
                        ref["saidi_hours_per_customer_year"],
                        ref["saifi_interruptions_per_customer_year"],
                    )
                    if feasible
                    else "REJECTED",
                    "operating_cost": "NOT_EVALUATED_NO_FEEDER_TARIFF",
                }
            )
        table(folder / "candidate_scores.csv", scores)
        eligible = [r for r in scores if r["feasible"]]
        best = min(eligible, key=lambda r: r["J_reliability"]) if eligible else None
        # Retain the strongest mitigation even when no admissible physical decision exists.
        diagnostic = min(scores, key=lambda r: r["SAIDI"])
        compare_id = best["candidate_id"] if best else diagnostic["candidate_id"]
        selected = {
            "status": "BEST_EVALUATED_NOT_GLOBAL" if best else "NO_FEASIBLE_CANDIDATE",
            "selected_candidate": best["candidate_id"] if best else None,
            "diagnostic_comparator": compare_id,
            "reason": "Strict voltage/current/SOC/readback limits; infeasible candidates excluded",
            "sensitivity": "NOMINAL_ASSUMED",
            "weights": [0.5, 0.5],
        }
        write(folder / "selected_action.json", selected)
        for sensitivity in ("LOW", "HIGH"):
            for cid in dict.fromkeys(["idle", compare_id]):
                c = next(c for c in admissible if c["candidate_id"] == cid)
                summaries.append(execute(remote, base, folder, c, sensitivity, profile, pf))
        export(folder, graph, pf, summaries, analysed, candidates, selected, manifest, cert)
        manifest["status"] = (
            "COMPLETED"
            if all(c["status"] == "PASS" for c in certs.values())
            else "COMPLETED_WITH_LIMITATIONS"
        )
    except Exception as exc:
        manifest.update(status="INCOMPLETE", error_type=type(exc).__name__, reason=str(exc))
        print("INCOMPLETE", type(exc).__name__, str(exc), flush=True)
    finally:
        for c in certs.values():
            write(folder / (c["id"] + ".json"), c)
        if remote:
            # Keep on failure so --resume can recover the SAME job without recomputation.
            if manifest["status"].startswith("COMPLETED"):
                try:
                    remote.call("DELETE", "/simulations/" + manifest["session_id"])
                    manifest["session_cleanup"] = "DELETED_OWN_SESSION_ONLY"
                except Exception:
                    manifest["session_cleanup"] = "FAILED_MANUAL_CLEANUP_REQUIRED"
            remote.client.close()
        manifest["finished_utc"] = datetime.now(UTC).isoformat()
        write(manifest_file, manifest)
        write(folder / "certificates.json", list(certs.values()))
    if manifest["status"].startswith("COMPLETED"):
        completed = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "scripts.case_c_report",
                str(folder),
                "--engine-repo",
                str(args.engine_repo),
            ],
            check=False,
        )
        if completed.returncode:
            print("REPORT_VALIDATION_FAILED", folder, flush=True)
            return 1
        manifest = json.loads(manifest_file.read_text(encoding="utf8"))
    print("RESULT", manifest["status"], folder, flush=True)
    return 0 if manifest["status"].startswith("COMPLETED") else 1


def export(folder, graph, pf, summaries, analysed, candidates, selected, manifest, cert):
    # Reporting never converts a partial window into annual stress-derived indices.
    annual = manifest["complete_calendar_year"]
    records, exposures, rates, digest_rows = [], [], [], []
    basezone = pf["zone_validation"]["zone"]
    records.append(
        {
            "Case": "C0_FIXED_RATE",
            "candidate_id": "fixed",
            "sensitivity": "BASE",
            "SAIDI": basezone["saidi_hours_per_customer_year"],
            "SAIFI": basezone["saifi_interruptions_per_customer_year"],
            "customers": basezone["customers"],
            "status": "NATIVE_EXPECTED_FIXED_RATE",
            "hours": "NOT_REQUIRED_STATIC_CALC",
            "SAIDI_unit": "h/customer/year",
            "SAIFI_unit": "interruptions/customer/year",
        }
    )
    decision = graph.ns["decision/" + manifest["run_id"]]
    graph.add(decision, RDF.type, TKG.Decision)
    graph.add(decision, TKG.status, Literal(selected["status"]))
    source = URIRef("https://doi.org/10.1109/PTC.2017.7980857")
    graph.add(source, RDF.type, TKG.EvidenceSource)
    graph.add(source, TKG.status, Literal("CONTEXT_ONLY_COEFFICIENTS_UNCALIBRATED"))
    trace_rows = []
    for r in summaries:
        cid, sensitivity = r["candidate_id"], r["sensitivity"]
        a = analysed[cid]
        name = "C1_STRESS_NO_DER" if cid == "idle" else "C2_STRESS_TKG_DER"
        z = r["reliability"]["zone"]
        records.append(
            {
                "Case": name,
                "candidate_id": cid,
                "sensitivity": sensitivity,
                "SAIDI": z["saidi_hours_per_customer_year"] if annual else "NOT_EVALUATED",
                "SAIFI": z["saifi_interruptions_per_customer_year"] if annual else "NOT_EVALUATED",
                "customers": z["customers"],
                "hours": r["total_steps"],
                "status": ("MODEL_CONDITIONAL_SENSITIVITY" if annual else "WINDOW_EXPOSURE_ONLY"),
                "operational_status": r["operational_status"],
                "comparison_role": "BASELINE"
                if cid == "idle"
                else "SELECTED"
                if cid == selected["selected_candidate"]
                else "EVALUATED_REJECTED_OR_NOT_SELECTED",
                "SAIDI_unit": "h/customer/year",
                "SAIFI_unit": "interruptions/customer/year",
            }
        )
        for asset in a["assets"]:
            exposures.append({"candidate_id": cid, "sensitivity": sensitivity, **asset})
        for asset in r["assets"]:
            rates.append(
                {
                    "candidate_id": cid,
                    "sensitivity": sensitivity,
                    "asset_id": asset["asset_id"],
                    "lambda0": asset["fault_rate_base"],
                    "lambda_new": asset["fault_rate_used"] if annual else "NOT_EVALUATED",
                    "unit": "failures/ft/year"
                    if asset["asset_type"] == "Line"
                    else "failures/equipment/year",
                    "model": "EQ4_ANNUAL_RATE_ASSUMPTION"
                    if asset["asset_type"] == "Line"
                    else "TRANSFORMER_AGING_NOT_EVALUATED",
                    "F_AA": "NOT_EVALUATED",
                    "F_EQ": "NOT_EVALUATED",
                    "source": "SOURCE_AUDIT.md; UNCALIBRATED_SENSITIVITY",
                }
            )
        cand = next(c for c in candidates if c["candidate_id"] == cid)
        cu = URIRef(cand["uri"])
        run = graph.ns["native-run/" + r["job_id"]]
        exposure = graph.ns["exposure/" + r["job_id"]]
        mapping = graph.ns["rate-mapping/" + r["job_id"]]
        result = graph.ns["reliability/" + r["job_id"]]
        observation = graph.ns["overload/" + r["job_id"]]
        graph.add(observation, RDF.type, TKG.OverloadInterval)
        graph.add(observation, TKG.affectedBranch, graph.asset("Line.650632"))
        graph.add(observation, TKG.guidesCandidate, cu)
        graph.interval(observation, graph.start, graph.end, "OBSERVED_FROM_OPENDSS")
        graph.add(cu, TKG.evaluatedBy, run)
        graph.add(run, RDF.type, TKG.SimulationRun)
        graph.add(run, TKG.producedExposure, exposure)
        graph.add(run, TKG.sessionId, Literal(r["session_id"]))
        graph.add(run, TKG.profileHash, Literal(r["profile_sha256"]))
        graph.add(run, TKG.parametersHash, Literal(digest(r["stress_policy"])))
        graph.add(run, TKG.seriesHash, Literal(r["series_sha256"]))
        graph.add(run, TKG.modelFingerprint, Literal(r["model_fingerprint"]))
        graph.add(run, TKG.engineVersion, Literal(r["engine_version"]))
        graph.add(exposure, RDF.type, TKG.StressEvent)
        graph.add(exposure, TKG.mappedBy, mapping)
        graph.add(mapping, RDF.type, TKG.FailureRateEstimate)
        graph.add(mapping, TKG.usedSource, source)
        graph.add(mapping, TKG.sensitivity, Literal(sensitivity))
        graph.add(mapping, TKG.evidenceKind, Literal("SENSITIVITY_ONLY"))
        graph.add(mapping, TKG.policyHash, Literal(digest(r["stress_policy"])))
        graph.add(mapping, TKG.producedReliability, result)
        for asset in r["assets"]:
            estimate = graph.ns["rate/" + r["job_id"] + "/" + asset["asset_id"].casefold()]
            graph.add(estimate, RDF.type, TKG.FailureRateEstimate)
            graph.add(estimate, TKG.forAsset, graph.asset(asset["asset_id"]))
            graph.add(estimate, TKG.generatedBy, mapping)
            graph.add(mapping, TKG.hasEstimate, estimate)
            graph.add(estimate, TKG.lambdaBase, Literal(asset["fault_rate_base"]))
            graph.add(
                estimate,
                TKG.unit,
                Literal(
                    "failures/ft/year"
                    if asset["asset_type"] == "Line"
                    else "failures/equipment/year"
                ),
            )
            if annual:
                graph.add(estimate, TKG.lambdaUsed, Literal(asset["fault_rate_used"]))
            graph.interval(estimate, graph.start, graph.end, "SENSITIVITY_ONLY")
            if asset["asset_type"] == "Transformer":
                aging = graph.ns["aging/" + r["job_id"] + "/" + asset["asset_id"].casefold()]
                graph.add(aging, RDF.type, TKG.AgingEstimate)
                graph.add(aging, TKG.forAsset, graph.asset(asset["asset_id"]))
                graph.add(aging, TKG.status, Literal("TRANSFORMER_AGING_NOT_EVALUATED"))
                graph.add(
                    aging, TKG.reason, Literal("Independent hotspot/thermal parameters unavailable")
                )
        graph.add(result, RDF.type, TKG.ReliabilityResult)
        graph.add(result, TKG.informsDecision, decision)
        graph.add(result, TKG.annualCoverage, Literal(annual))
        trace_rows.append(
            {
                "candidate_id": cid,
                "job_id": r["job_id"],
                "run_uri": str(run),
                "observation_uri": str(observation),
                "mapping_uri": str(mapping),
            }
        )
        digest_rows.append(
            {
                "Case": name,
                "Candidate": cid,
                "Sensitivity": sensitivity,
                "RawCandidates": len(candidates),
                "TKGAdmissible": sum(c["admissible"] for c in candidates),
                "OpenDSSRuns": 1,
                "VminPu": r["min_voltage_pu"],
                "MaxUtilization": max(x["max_u"] for x in a["assets"]),
                "OverloadHours": sum(rw["overload_hours"] for rw in r["assets"]),
                "DeltaLambda": sum(
                    (x["fault_rate_used"] - x["fault_rate_base"])
                    * next(
                        line["length"] for line in pf["lines"] if line["element"] == x["asset_id"]
                    )
                    for x in r["assets"]
                    if x["asset_type"] == "Line"
                )
                if annual
                else "NOT_EVALUATED",
                "SAIFI": z["saifi_interruptions_per_customer_year"] if annual else "NOT_EVALUATED",
                "SAIDI": z["saidi_hours_per_customer_year"] if annual else "NOT_EVALUATED",
                "Status": r["operational_status"],
                "TraceComplete": annual,
            }
        )
    table(folder / "reliability_results.csv", records)
    table(folder / "annual_asset_exposure.csv", exposures)
    table(folder / "aging_and_fault_rates.csv", rates)
    table(folder / "table_digest.csv", digest_rows)
    trace_query = """PREFIX t: <https://example.org/derms/tkg#>
ASK { ?obs a t:OverloadInterval; t:affectedBranch ?branch; t:guidesCandidate ?c .
?branch t:busTo/t:feeds* ?bus . ?storage t:connectedTo ?bus; t:hasState ?state .
?c t:usesStorage ?storage; t:justifiedBy ?state; t:evaluatedBy ?run .
?run t:producedExposure ?exposure; t:profileHash ?profile; t:modelFingerprint ?model;
     t:engineVersion ?version; t:parametersHash ?params; t:seriesHash ?series .
?exposure t:mappedBy ?mapping . ?mapping t:usedSource ?source; t:producedReliability ?r .
?r t:annualCoverage true; t:informsDecision ?decision . ?decision a t:Decision .
?rejected t:rejectedBy ?constraint . ?constraint a t:Constraint . }"""
    (folder / "provenance.sparql").write_text(trace_query, encoding="utf8")
    trace_complete = bool(graph.g.query(trace_query).askAnswer)
    graph.g.serialize(folder / "trace.ttl", format="turtle")
    write(folder / "provenance_trace.json", {"trace_complete": trace_complete, "paths": trace_rows})
    nonidle = [
        r
        for r in summaries
        if r["candidate_id"] != "idle" and r["sensitivity"] == "NOMINAL_ASSUMED"
    ]
    valid = [r for r in nonidle if analysed[r["candidate_id"]]["setpoint_confirmed"]]
    cert(
        3,
        bool(valid),
        "Admissible candidate actually simulated; all discharge setpoints read back within 1%/0.1kW",
        {
            "runs": [
                {"job_id": r["job_id"], "session_id": r["session_id"], "steps": r["total_steps"]}
                for r in valid
            ],
            "readback": "physical_readback.json",
        },
    )
    cert(
        4,
        selected["selected_candidate"] is not None,
        "At least one selected candidate satisfies 0.95..1.05pu, utilization<=1, SOC reserve/capacity, convergence and measured dispatch",
        {
            "selection": selected,
            "readback": "physical_readback.json",
            "scores": "candidate_scores.csv",
        },
    )
    cert(
        5,
        trace_complete,
        "SPARQL complete event/topology/storage/state/candidate/run/exposure/rate/source/reliability/decision path including rejected candidate",
        {"query": "provenance.sparql", "graph": "trace.ttl", "trace_complete": trace_complete},
    )
    analytical_path = folder / "analytical_native_validation.json"
    analytical = (
        json.loads(analytical_path.read_text(encoding="utf8")) if analytical_path.exists() else {}
    )
    cert(
        6,
        analytical.get("status") == "PASS" and pf["zone_validation"]["status"] == "ZONE_ONLY",
        "Native fixed baseline AND independent analytical real-engine test required",
        {
            "native_baseline": records[0],
            "preflight": "model_inputs.json",
            "analytical_test": "analytical_native_validation.json" if analytical else "NOT_RUN",
        },
    )
    ok = annual and all(
        r["full_calendar_year"]
        and r["total_steps"] == 8760
        and r["converged_steps"] == 8760
        and r["reliability"]["zone"]["customers"] == pf["customers"]
        for r in summaries
    )
    cert(
        7,
        ok and selected["selected_candidate"] is not None,
        "Complete 8760 native steps, same model/customers/profile/initial energy, LOW/NOMINAL/HIGH, physically feasible C2",
        {"coverage_complete": ok, "comparison": "reliability_results.csv", "selection": selected},
    )
    weights = []
    ref = next(
        r for r in records if r["candidate_id"] == "idle" and r["sensitivity"] == "NOMINAL_ASSUMED"
    )
    if annual:
        with (folder / "candidate_scores.csv").open(encoding="utf-8-sig") as f:
            scoring = list(csv.DictReader(f))
        for w in (0, 0.25, 0.5, 0.75, 1):
            for r in scoring:
                weights.append(
                    {
                        "candidate_id": r["candidate_id"],
                        "weight_SAIDI": w,
                        "feasible": r["feasible"],
                        "J": score(
                            float(r["SAIDI"]), float(r["SAIFI"]), ref["SAIDI"], ref["SAIFI"], w
                        )
                        if r["feasible"] == "True"
                        else "REJECTED",
                    }
                )
    table(
        folder / "weight_sensitivity.csv",
        weights,
        ["candidate_id", "weight_SAIDI", "feasible", "J"],
    )
    figures(folder, records, analysed, selected)
    write(
        folder / "audit.json",
        {
            "annual": annual,
            "customers": pf["customers"],
            "source_class": "ASSUMED_ANALYTIC_FULL_YEAR",
            "rate_mapping": "UNCALIBRATED_SENSITIVITY",
            "transformers": "TRANSFORMER_AGING_NOT_EVALUATED",
            "trace_complete": trace_complete,
            "raw_candidates": len(candidates),
            "native_runs": len(summaries),
            "engine_reference": manifest["engine_local_commit"],
            "remote_engine": pf["engine_version"],
        },
    )


def figures(folder, records, analysed, selected):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(12, 3))
    labels = [
        "TKG / SPARQL\nconstraints",
        "Native QSTS\nchronological",
        "Exposure\nI / rating",
        "Assumed rate\nsensitivity",
        "Native reliability\nSAIDI / SAIFI",
        "RDF provenance\ndecision",
    ]
    for i, label in enumerate(labels):
        ax.text(
            i,
            0,
            label,
            ha="center",
            va="center",
            bbox={"boxstyle": "round", "facecolor": "#dfeef7"},
        )
        if i < len(labels) - 1:
            ax.annotate("", (i + 0.55, 0), (i + 0.35, 0), arrowprops={"arrowstyle": "->"})
    ax.set(xlim=(-0.6, 5.6), ylim=(-1, 1))
    ax.axis("off")
    fig.savefig(folder / "method.png", dpi=300, bbox_inches="tight")
    plt.close(fig)
    if not all(isinstance(r["SAIDI"], (int, float)) for r in records):
        return
    cid = selected["diagnostic_comparator"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, key in zip(axes, ["SAIFI", "SAIDI"]):
        groups = [
            [r for r in records if r["Case"] == "C0_FIXED_RATE"],
            [r for r in records if r["candidate_id"] == "idle"],
            [r for r in records if r["candidate_id"] == cid],
        ]
        vals, low, high = [], [], []
        for group in groups:
            mid = next(
                (r[key] for r in group if r["sensitivity"] == "NOMINAL_ASSUMED"), group[0][key]
            )
            vals.append(mid)
            low.append(mid - min(r[key] for r in group))
            high.append(max(r[key] for r in group) - mid)
        ax.bar(["C0", "C1", "C2"], vals, yerr=[low, high], capsize=4)
        ax.set_ylabel(
            key + (" [h/customer/year]" if key == "SAIDI" else " [interruptions/customer/year]")
        )
    fig.suptitle("MODEL-CONDITIONAL SENSITIVITY — " + selected["status"])
    fig.tight_layout()
    fig.savefig(folder / "reliability.png", dpi=300)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 4))
    for offset, name in [(-0.18, "idle"), (0.18, cid)]:
        rows = [x for x in analysed[name]["assets"] if x["asset_type"] == "Line"]
        ax.bar(
            [i + offset for i in range(len(rows))],
            [sum(x[k] for k in ("h_0_10", "h_10_30", "h_30_50", "h_gt50")) for x in rows],
            width=0.36,
            label=name,
        )
    ax.set_xticks(range(len(rows)), [x["asset_id"] for x in rows], rotation=90)
    ax.set_ylabel("Overload asset-hours [h]")
    ax.legend()
    fig.tight_layout()
    fig.savefig(folder / "overload_hours.png", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
