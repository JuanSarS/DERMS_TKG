"""Executable manual review checks against existing authenticated HTTP laboratory."""

import argparse
import asyncio
import json
from datetime import datetime
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx
from rdflib import URIRef

from backend.app.integrations.opendss_http import RemoteOpenDSS, UpstreamError
from backend.app.persistence.sqlite_store import Store
from backend.app.services.research_portfolio import constraints_asof


async def run(a):
    config = json.loads((a.lab / "review_access.local.json").read_text(encoding="utf8"))
    remote = RemoteOpenDSS(config=config)
    out = a.lab / "manual_checks"
    out.mkdir(exist_ok=True)
    log = []

    def save(name, value):
        (out / (name + ".json")).write_text(json.dumps(value, indent=2), encoding="utf8")

    async def native(method, path, **kwargs):
        began = perf_counter()
        r = await remote.checked(method, path, **kwargs)
        log.append(
            {"method": method, "path": path, "status": "PASS", "seconds": perf_counter() - began}
        )
        return r

    session = None
    try:
        models = await native("GET", "/models")
        save("models", models)
        created = await native("POST", "/simulations", json={"topology": "research_ieee13"})
        session = created["session_id"]
        save("native_session", created)
        base = f"/simulations/{session}/research/v1"
        preflight = await native("GET", base + "/model/preflight")
        save("preflight", preflight)
        assert preflight["status"] == "READY"
        save("capabilities", await native("GET", base + "/capabilities"))
        initial = await native("GET", base + "/storage/state")
        save("initial_storage", initial)
        payload = {
            "command_id": str(uuid4()),
            "scenario": "manual_review",
            "config": {
                "duration_hours": 1,
                "step_minutes": 30,
                "telemetry": True,
                "simulation_start": "2025-01-01T00:00:00-05:00",
                "profile_source": "constant",
                "load_multiplier": 0.6,
            },
            "plans": [{"element": "Storage.area_b", "bus": "634", "kw": [10, -10]}],
            "voltage_max_pu": 1.06,
        }
        save("native_study_request", payload)
        job = await native("POST", base + "/reliability/scenarios", json=payload)
        save("job_start", job)
        same = await native("POST", base + "/reliability/scenarios", json=payload)
        assert same["job_id"] == job["job_id"]
        try:
            await native(
                "POST",
                base + "/reliability/scenarios",
                json={**payload, "scenario": "changed_payload"},
            )
            raise AssertionError("Mutated idempotency key accepted")
        except UpstreamError as e:
            assert e.code == "HTTP_409"
            log.append(
                {"check": "same command_id with different payload", "status": "PASS", "http": 409}
            )
        for _ in range(100):
            state = await native("GET", base + "/scenario-status/" + job["job_id"])
            if state["status"] not in ("QUEUED", "RUNNING"):
                break
            await asyncio.sleep(0.3)
        assert state["status"] == "COMPLETED"
        save("native_job", state)
        page = await native(
            "GET", base + "/asset-series/" + job["job_id"] + "?after_step=0&limit=96"
        )
        save("native_series", page)
        assert len(page["rows"]) == 2
        final = await native("GET", base + "/storage/state")
        assert final == initial
        save("session_storage_unchanged", final)
        missing = await native("POST", "/simulations", json={"topology": "ieee13"})
        absent = await native(
            "GET", f"/simulations/{missing['session_id']}/research/v1/model/preflight"
        )
        assert absent["status"] == "MISSING_MODEL_DATA"
        save("missing_model_data", absent)
        await native("DELETE", "/simulations/" + missing["session_id"])
        async with httpx.AsyncClient(base_url=a.url, timeout=240, trust_env=False) as http:
            canonical = json.loads((a.lab / "controlled_results.json").read_text())
            rid = canonical["request_id"]
            save("baseline_request", canonical["request"])
            for name, patch in [
                ("no_feasible", {"load_multiplier": 1.2}),
                ("window_changed", {"events": []}),
            ]:
                request = {
                    **canonical["request"],
                    **patch,
                    "request_id": str(uuid4()),
                    "controls": ["B2"],
                }
                response = await http.post("/api/research/v1/portfolios", json=request)
                response.raise_for_status()
                r = response.json()
                save(name, r)
                if name == "no_feasible":
                    assert r["controls"]["B2"]["status"] == "NO_FEASIBLE_CANDIDATE"
                else:
                    old = next(c for c in canonical["candidates"] if c["candidate_id"] == "B2-all")
                    new = next(c for c in r["candidates"] if c["candidate_id"] == "B2-all")
                    assert old["plans"] != new["plans"]
                log.append({"check": name, "status": "PASS", "request_id": r["request_id"]})
            response = await http.get(
                "/api/research/v1/portfolios/" + rid + "/evidence",
                params={
                    "candidate_id": "B2-all",
                    "asset_id": "Storage.NONEXISTENT",
                    "start": "2025-01-01T17:30:00-05:00",
                    "end": "2025-01-01T18:00:00-05:00",
                },
            )
            assert response.json()["missing"] == "NO_DATA"
            save("no_data", response.json())
            response = await http.post(
                "/api/research/v1/portfolios/" + rid + "/explain",
                params={
                    "candidate_id": "B2-all",
                    "question": "Cita SAIDI y SAIFI con su horizonte anual.",
                },
            )
            response.raise_for_status()
            save("explanation", response.json())
            assert response.json()["explanation"]["status"] == "CITED_CLAIMS_ONLY"
        store = Store((a.lab / "store.sqlite").resolve())
        ds = store.dataset()
        graph = ds.graph(URIRef(f"urn:derms:research:{rid}:knowledge"))
        context = constraints_asof(
            graph,
            canonical["model_fingerprint"],
            "Storage.area_b",
            datetime.fromisoformat("2025-01-01T17:30:00-05:00"),
        )
        assert context["availability"] == "UNAVAILABLE"
        save(
            "rdf_asof",
            {
                "availability": context["availability"],
                "evidence_uris": context["evidence_uris"],
                "time": "2025-01-01T17:30:00-05:00",
            },
        )
        assert store.get_meta("last_good_run") is None
        ds.serialize(destination=str(out / "review_dataset.nq"), format="nquads")
        c = next(c for c in canonical["candidates"] if c["candidate_id"] == "B0-all")
        step = c["steps"][35]
        line = next(x for x in step["assets"] if x["asset_id"] == "Line.650632")
        transformer = next(x for x in step["assets"] if x["asset_id"] == "Transformer.xfm1")
        battery = next(x for x in step["storage"] if x["asset_id"] == "Storage.area_b")
        manual_line = max(line["currents_a"]) / line["rating_a"]
        manual_transformer = max(
            w["observed_kva"] / w["rating_kva"] for w in transformer["windings"]
        )
        manual_soc = (
            battery["soc_before_kwh"]
            - 0.5
            * (battery["observed_kw"] + battery["rated_kw"] * battery["idle_losses_percent"] / 100)
            / 0.95
        )
        assert abs(manual_line - line["utilization"]) < 1e-10
        assert abs(manual_transformer - transformer["utilization"]) < 1e-10
        assert abs(manual_soc - battery["soc_after_kwh"]) < 1e-5
        score = sum(
            c["assessment"]["weights"][k] * v / c["assessment"]["references"][k]
            for k, v in c["assessment"]["values"].items()
        )
        assert abs(score - c["assessment"]["objective"]) < 1e-10
        save(
            "manual_electrical",
            {
                "candidate_id": "B0-all",
                "step": 36,
                "source": str(a.lab / "controlled_results.json"),
                "line": line,
                "transformer": transformer,
                "storage": battery,
                "line_utilization_manual": manual_line,
                "transformer_utilization_manual": manual_transformer,
                "soc_manual_kwh": manual_soc,
                "objective_manual": score,
            },
        )
        log.append(
            {
                "check": "manual line/transformer/SOC/J and RDF as-of",
                "status": "PASS",
                "graphs": len(list(ds.graphs())),
                "quads": len(ds),
            }
        )
        save(
            "commands_log",
            {
                "status": "PASS",
                "lab": str(a.lab.resolve()),
                "run_id": rid,
                "commands": log,
                "secrets": "OMITTED",
                "annual_reexecution": "NOT_RUN; existing canonical full-year evidence verified instead",
            },
        )
        print("PASS", len(log), "native/manual checks; run", rid, flush=True)
    finally:
        if session:
            await remote.checked("DELETE", "/simulations/" + session)
        await remote.aclose()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lab", type=Path, default=Path("data/runtime/review_manual"))
    p.add_argument("--url", default="http://127.0.0.1:19102")
    asyncio.run(run(p.parse_args()))
