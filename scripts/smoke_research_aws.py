"""Bounded native research smoke against the configured, authorized HTTPS motor."""

import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx

from backend.app.integrations.opendss_http import RemoteOpenDSS
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.integrations.research_cloud import cloud_contract


def save(folder, name, value):
    (folder / (name + ".json")).write_text(json.dumps(value, indent=2), encoding="utf8")


async def run(args):
    if args.output.exists():
        raise ValueError("Output already exists: inspect journal; no implicit replay")
    args.output.mkdir(parents=True)
    remote = RemoteOpenDSS()
    session = None
    uncertain = False
    completed = False
    begin = time.monotonic()
    state = {
        "status": "STARTING",
        "command_id": str(uuid4()),
        "session_id": None,
        "job_id": None,
        "execution": "EJECUTADO_AWS",
    }
    try:
        motor = ReliabilityMotor(remote)
        if motor.source["mode"] != "AWS_CLOUDFRONT":
            raise ValueError("This smoke requires an authorized HTTPS cloud origin")
        state["source"] = await cloud_contract(remote, "research_ieee13")
        save(args.output, "models", await remote.models())
        save(args.output, "health", await remote.health())
        if args.read_only:
            state["status"] = "READ_ONLY_PASS"
            return
        save(args.output, "journal", state)
        uncertain = True
        created = await remote.create("research_ieee13")
        session = state["session_id"] = created["session_id"]
        uncertain = False
        save(args.output, "session", created)
        save(args.output, "journal", state)
        base = f"/simulations/{session}/research/v1"
        save(args.output, "capabilities", await motor.call("GET", base + "/capabilities"))
        inventory = await motor.call("GET", base + "/model/preflight")
        save(args.output, "preflight", inventory)
        if inventory["status"] != "READY":
            raise ValueError("MISSING_MODEL_DATA")
        before = await motor.call("GET", base + "/storage/state")
        save(args.output, "storage_before", before)
        resource = next(
            r for r in inventory["storage"] if r["element"].casefold() == "storage.area_b"
        )
        sys.path.insert(0, os.environ.get("MOTOR_REPO", str(args.motor)))
        from packages.contracts.research import StudySpec

        spec = StudySpec.model_validate(
            {
                "command_id": state["command_id"],
                "scenario": "aws_native_soc_1h",
                "config": {
                    "simulation_start": "2025-01-01T00:00:00-05:00",
                    "duration_hours": 1,
                    "step_minutes": 30,
                    "telemetry": True,
                    "profile_source": "values",
                    "load_multipliers": [0.6, 0.6],
                },
                "plans": [
                    {
                        "element": resource["element"],
                        "bus": resource["bus"].split(".")[0],
                        "kw": [10, -10],
                    }
                ],
                "stress_policy": {"interpretation": "NOT_CALIBRATED"},
                "voltage_min_pu": 0.95,
                "voltage_max_pu": 1.06,
                "validity": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS",
            }
        ).model_dump(mode="json")
        save(args.output, "study_request", spec)
        state["spec_sha256"] = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()
        save(args.output, "journal", state)
        uncertain = True
        job = await motor.call("POST", base + "/reliability/scenarios", json=spec)
        state["job_id"] = job["job_id"]
        save(args.output, "job_start", job)
        save(args.output, "journal", state)
        deadline = time.monotonic() + args.job_timeout
        while job["status"] in {"QUEUED", "RUNNING"}:
            if time.monotonic() > deadline:
                raise TimeoutError("Reconcile existing job before retry")
            await asyncio.sleep(args.poll_seconds)
            job = await motor.call("GET", base + "/scenario-status/" + state["job_id"])
        uncertain = False
        completed = True
        save(args.output, "job_final", job)
        if job["status"] != "COMPLETED":
            raise ValueError("Native job did not complete")
        rows = []
        after = 0
        while after < 2:
            page = await motor.call(
                "GET", base + f"/asset-series/{state['job_id']}?after_step={after}&limit=1"
            )
            save(args.output, f"page_{after}", page)
            if not page["rows"] or page["next_after_step"] <= after:
                raise ValueError("Incomplete native pagination")
            rows += page["rows"]
            after = page["next_after_step"]
        save(args.output, "series", rows)
        after_reads = await motor.call("GET", base + "/storage/state")
        save(args.output, "storage_after_reads", after_reads)
        assert before == after_reads, "GET/job scenario mutated base session"
        assert len(rows) == 2 and all(r["converged"] for r in rows)
        selected = [
            next(s for s in r["storage"] if s["asset_id"].casefold() == "storage.area_b")
            for r in rows
        ]
        assert selected[1]["soc_before_kwh"] == selected[0]["soc_after_kwh"]
        assert selected[0]["soc_after_kwh"] < selected[0]["soc_before_kwh"]
        assert selected[1]["soc_after_kwh"] > selected[1]["soc_before_kwh"]
        assert all(
            any(a["asset_id"].casefold().startswith("transformer.") for a in r["assets"])
            for r in rows
        )
        duplicate = await motor.call("POST", base + "/reliability/scenarios", json=spec)
        assert duplicate["job_id"] == state["job_id"]
        altered = {**spec, "scenario": "different_body_same_command"}
        from backend.app.integrations.opendss_http import UpstreamError

        try:
            await motor.call("POST", base + "/reliability/scenarios", json=altered)
        except UpstreamError as exc:
            assert exc.code == "HTTP_409"
        else:
            raise AssertionError("Expected 409 conflict")
        async with httpx.AsyncClient(base_url=remote.base_url, follow_redirects=False) as anonymous:
            unauth = await anonymous.get("/auth/me")
        save(args.output, "auth_negative", {"unauthenticated_me_http": unauth.status_code})
        assert unauth.status_code == 401
        save(
            args.output,
            "physical_summary",
            {
                "storage": selected,
                "losses_kw": [r["loss_kw"] for r in rows],
                "voltage_min_pu": [r["min_voltage_pu"] for r in rows],
                "voltage_max_pu": [r["max_voltage_pu"] for r in rows],
                "reliability": job.get("result", {}).get("reliability"),
                "initial_storage": job.get("result", {}).get("initial_storage"),
                "get_reads_preserve_base_soc": True,
                "native_outcome": job.get("result", {}).get("outcome"),
            },
        )
        state["status"] = "AWS_NATIVE_SMOKE_PASS"
    except Exception as exc:
        state.update(
            status="RECONCILIATION_REQUIRED" if uncertain else "FAIL",
            reason=getattr(exc, "code", type(exc).__name__),
        )
    finally:
        if session and not uncertain:
            try:
                await motor.call("DELETE", f"/simulations/{session}")
                state["own_session_closed"] = True
            except Exception:
                state["own_session_closed"] = False
        state["completed_job"] = completed
        state["wall_seconds"] = time.monotonic() - begin
        save(args.output, "journal", state)
        save(
            args.output,
            "hashes",
            {
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in args.output.glob("*.json")
                if p.name != "hashes.json"
            },
        )
        print(json.dumps(state, indent=2))
        await remote.aclose()
        if state["status"] not in {"AWS_NATIVE_SMOKE_PASS", "READ_ONLY_PASS"}:
            raise SystemExit(2)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--motor", type=Path, default=Path("C:/Universidad/Monitoria/DT_OpenDSS_cloud"))
    p.add_argument("--read-only", action="store_true")
    p.add_argument("--poll-seconds", type=float, default=3)
    p.add_argument("--job-timeout", type=float, default=180)
    asyncio.run(run(p.parse_args()))
