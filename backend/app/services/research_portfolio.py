"""Topology-informed multi-resource plans; only motor observations establish feasibility."""

import asyncio
import hashlib
import json
import random
from datetime import UTC, datetime, timedelta
from time import perf_counter
from urllib.parse import quote
from uuid import uuid4

from rdflib import RDF, XSD, Dataset, Literal, Namespace, URIRef

from backend.app.integrations.opendss_http import UpstreamError
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.integrations.research_cloud import cloud_contract
from backend.app.services.dispatcher import optimize
from backend.app.services.reliability_objective import OPERATIONAL_UNITS, reliability_objective

K = Namespace("https://example.org/derms/research#")


def asset_uri(fingerprint, name):
    return URIRef("urn:derms:model:" + fingerprint + ":asset:" + quote(name.casefold(), safe=""))


def knowledge_graph(inventory, request, run_id):
    ds = Dataset()
    graph_id = URIRef("urn:derms:research:" + run_id + ":knowledge")
    graph = ds.graph(graph_id)
    fingerprint = inventory["model_fingerprint"]
    for resource in inventory["storage"]:
        asset = asset_uri(fingerprint, resource["element"])
        graph.add((asset, RDF.type, K.Storage))
        graph.add((asset, K.dssIdentifier, Literal(resource["element"])))
        graph.add((asset, K.bus, Literal(resource["bus"].split(".")[0].casefold())))
        graph.add((asset, K.ratedKW, Literal(resource["rated_kw"])))
    known = {r["element"].casefold() for r in inventory["storage"]}
    for i, event in enumerate(request.events):
        if event.element.casefold() not in known:
            raise ValueError("TKG event references a resource absent from native inventory")
        node = URIRef(str(graph_id) + f":event:{i}")
        graph.add(
            (node, K.recordedAt, Literal(datetime.now(UTC).isoformat(), datatype=XSD.dateTime))
        )
        graph.add((node, K.resource, asset_uri(fingerprint, event.element)))
        graph.add((node, K.validFrom, Literal(event.start.isoformat(), datatype=XSD.dateTime)))
        graph.add((node, K.validTo, Literal(event.end.isoformat(), datatype=XSD.dateTime)))
        graph.add((node, K.available, Literal(event.available)))
        if event.max_kw is not None:
            graph.add((node, K.maxKW, Literal(event.max_kw)))
        if event.min_soc_kwh is not None:
            graph.add((node, K.minSOC, Literal(event.min_soc_kwh)))
    for branch in inventory["branches"]:
        asset = asset_uri(fingerprint, branch["element"])
        graph.add((asset, K.busFrom, Literal(branch["bus_from"].casefold())))
        graph.add((asset, K.busTo, Literal(branch["bus_to"].casefold())))
    return ds, graph_id


def constraints_asof(graph, fingerprint, resource, instant):
    rows = list(
        graph.query(
            """PREFIX k:<https://example.org/derms/research#>
      SELECT ?e ?available ?power ?reserve WHERE {
        ?e k:resource ?asset; k:validFrom ?start; k:validTo ?end; k:available ?available .
        OPTIONAL { ?e k:maxKW ?power } OPTIONAL { ?e k:minSOC ?reserve }
        FILTER(?start <= ?at && ?end > ?at)
      }""",
            initBindings={
                "asset": asset_uri(fingerprint, resource),
                "at": Literal(instant.isoformat(), datatype=XSD.dateTime),
            },
        )
    )
    return {
        "availability": "UNAVAILABLE"
        if any(not bool(r.available.toPython()) for r in rows)
        else "AVAILABLE",
        "max_charge_kw": min(
            (float(r.power) for r in rows if r.power is not None), default=float("inf")
        ),
        "max_discharge_kw": min(
            (float(r.power) for r in rows if r.power is not None), default=float("inf")
        ),
        "min_soc_kwh": max((float(r.reserve) for r in rows if r.reserve is not None), default=0),
        "evidence_uris": [str(r.e) for r in rows],
    }


def downstream_resources(inventory, target):
    """Connectivity supplied by the motor; no CIM mapping is inferred."""
    starts = {
        b["bus_to"].casefold()
        for b in inventory["branches"]
        if b["element"].casefold() == target.casefold()
    }
    reachable = set(starts)
    while True:
        extra = {
            b["bus_to"].casefold()
            for b in inventory["branches"]
            if b["bus_from"].casefold() in reachable
        }
        if extra <= reachable:
            break
        reachable.update(extra)
    return {
        s["element"].casefold()
        for s in inventory["storage"]
        if s["bus"].split(".")[0].casefold() in reachable
    }


def resource_plan(resource, request, contexts):
    count = request.hours * 60 // request.step_minutes
    rows = [
        {
            "timestamp": (request.start + timedelta(minutes=i * request.step_minutes)).isoformat(),
            "load_kw": resource["rated_kw"],
            "pv_kw": 0,
        }
        for i in range(count)
    ]
    battery = {
        "capacity_kwh": resource["capacity_kwh"],
        "initial_soc_kwh": resource["soc_kwh"],
        "min_soc_kwh": resource["reserve_kwh"],
        "max_soc_kwh": resource["capacity_kwh"],
        "max_charge_kw": resource["rated_kw"] * 0.3,
        "max_discharge_kw": resource["rated_kw"] * 0.4,
        "eta_charge": resource["charge_efficiency_percent"] / 100,
        "eta_discharge": resource["discharge_efficiency_percent"] / 100,
        "terminal_min_kwh": resource["soc_kwh"] * 0.7,
    }
    scenario = {
        "time_steps": count,
        "step_minutes": request.step_minutes,
        "battery": battery,
        "flexible_load": {
            "slots_required": 0,
            "power_kw": 0,
            "earliest_slot": 0,
            "latest_slot": count - 1,
        },
        "limits": {
            "grid_import_kw": resource["rated_kw"] * 2,
            "grid_export_kw": resource["rated_kw"],
        },
        "tariff": {
            "buy_prices_aud_per_kwh": [
                0.5 if 17 <= datetime.fromisoformat(row["timestamp"]).hour < 20 else 0.1
                for row in rows
            ],
            "buy_peak_aud_per_kwh": 0.5,
            "buy_offpeak_aud_per_kwh": 0.1,
            "sell_aud_per_kwh": 0,
            "peak_start_slot": 17 * 60 // request.step_minutes,
            "peak_end_slot": 20 * 60 // request.step_minutes,
        },
    }
    objective = {
        "version": "1.0",
        "terms": {
            name: {
                "enabled": True,
                "weight": 1 if name == "energy" else 0.01 if name == "battery" else 0,
                "scale": 1,
                "unit": "AUD"
                if name == "energy"
                else "kWh throughput"
                if name == "battery"
                else "kW"
                if name == "peak"
                else "kWh",
            }
            for name in ("energy", "peak", "battery", "curtail")
        },
    }
    planned = optimize({"records": rows}, scenario, objective, operational_context=contexts)
    return {
        "element": resource["element"],
        "bus": resource["bus"].split(".")[0],
        "kw": [-r["battery_kw"] for r in planned["rows"]],
        "planned_soc_kwh": [r["soc_kwh"] for r in planned["rows"]],
    }


async def run_portfolio(remote, store, request, *, registered=False):
    async with asyncio.timeout(request.timeout_seconds):
        return await _run_portfolio(remote, store, request, registered=registered)


async def _run_portfolio(remote, store, request, *, registered=False):
    started = perf_counter()
    motor = ReliabilityMotor(remote)
    rid = str(request.request_id)
    if registered and store.get_reliability_search(rid) is None:
        raise ValueError("Queued request missing from persistent store")
    if not registered and not store.begin_reliability_search(rid, request.model_dump(mode="json")):
        raise ValueError("Request already exists: inspect journal before retrying")
    session = str(request.session_id) if request.session_id else None
    own_session = request.session_id is None
    uncertain = False
    candidates = []
    try:
        motor.source = await cloud_contract(remote, request.case)
        store.checkpoint_reliability_search(
            rid,
            "SESSION_CREATE_PENDING",
            {"request_id": rid, "case": request.case, "source": motor.source},
        )
        if own_session:
            # Creation can succeed remotely before its response is lost. Never auto-retry.
            uncertain = True
            try:
                session = (await remote.create(request.case))["session_id"]
            except UpstreamError as exc:
                if exc.code in {
                    "AUTH_ERROR",
                    "HTTP_400",
                    "HTTP_403",
                    "HTTP_404",
                    "HTTP_409",
                    "HTTP_422",
                    "HTTP_429",
                }:
                    uncertain = False
                raise
            uncertain = False
        store.checkpoint_reliability_search(
            rid, "SESSION_CONFIRMED", {"session_id": session, "source": motor.source}
        )
        base = f"/simulations/{session}/research/v1"
        inventory = await motor.call("GET", base + "/model/preflight")
        if inventory["status"] != "READY":
            result = {"status": "MISSING_MODEL_DATA", "preflight": inventory, "candidates": []}
            store.finish_reliability_search(rid, result)
            return result
        dataset, graph_id = knowledge_graph(inventory, request, rid)
        store.merge_dataset(dataset)
        graph = store.dataset().graph(graph_id)
        fingerprint = inventory["model_fingerprint"]
        resources = inventory["storage"]
        if not {x.casefold() for x in request.static_unavailable} <= {
            r["element"].casefold() for r in resources
        }:
            raise ValueError("Static constraint references an unknown native resource")
        selected = downstream_resources(inventory, request.critical_asset)
        if not selected:
            raise ValueError("Critical asset has no verified downstream Storage")
        count = request.hours * 60 // request.step_minutes
        instants = [
            request.start + timedelta(minutes=i * request.step_minutes) for i in range(count)
        ]
        controls = {}
        for control in request.controls:
            per_resource = {}
            for resource in resources:
                contexts = []
                for instant in instants:
                    context = (
                        constraints_asof(graph, fingerprint, resource["element"], instant)
                        if control == "B2"
                        else {"availability": "AVAILABLE"}
                    )
                    if control in {"B1", "B2"} and resource["element"].casefold() in {
                        x.casefold() for x in request.static_unavailable
                    }:
                        context = {**context, "availability": "UNAVAILABLE"}
                    contexts.append(context)
                per_resource[resource["element"].casefold()] = (
                    resource_plan(resource, request, contexts),
                    contexts,
                )
            groups = [("idle", set()), ("all", set(per_resource)), ("downstream", selected)]
            groups.extend(
                ("resource-" + str(i + 1), {r["element"].casefold()})
                for i, r in enumerate(resources)
            )
            if request.include_rejected:
                groups.append(("overrated", set(per_resource)))
            current = []
            seen_plans = set()
            for name, group in groups:
                plans = []
                for key, (plan, _) in per_resource.items():
                    plans.append(
                        {
                            "element": plan["element"],
                            "bus": plan["bus"],
                            "kw": plan["kw"] if key in group else [0] * count,
                        }
                    )
                if name == "overrated":
                    plans[0]["kw"] = [resources[0]["rated_kw"] * 2] * count
                signature = tuple(
                    (p["element"].casefold(), tuple(round(v, 6) for v in p["kw"])) for p in plans
                )
                if signature in seen_plans:
                    continue
                seen_plans.add(signature)
                cid = control + "-" + name
                spec = {
                    "command_id": str(uuid4()),
                    "scenario": cid,
                    "validity": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS",
                    "config": {
                        "duration_hours": request.hours,
                        "step_minutes": request.step_minutes,
                        "telemetry": True,
                        "simulation_start": request.start.isoformat(),
                        "profile_source": "values",
                        "load_multipliers": [request.load_multiplier] * count,
                    },
                    "plans": plans,
                    "voltage_min_pu": request.voltage_min_pu,
                    "voltage_max_pu": request.voltage_max_pu,
                }
                if len(candidates) >= min(
                    100, int(getattr(remote, "config", {}).get("research_max_candidates", 24))
                ):
                    raise ValueError("CANDIDATE_LIMIT_REACHED; inspect completed candidates")
                store.checkpoint_reliability_search(
                    rid,
                    "COMMAND_PENDING",
                    {
                        "candidate_id": cid,
                        "session_id": session,
                        "spec": spec,
                        "spec_sha256": hashlib.sha256(
                            json.dumps(spec, sort_keys=True).encode()
                        ).hexdigest(),
                    },
                )
                uncertain = True
                try:
                    job = await motor.call("POST", base + "/reliability/scenarios", json=spec)
                except UpstreamError as exc:
                    if exc.code in {
                        "AUTH_ERROR",
                        "HTTP_400",
                        "HTTP_403",
                        "HTTP_409",
                        "HTTP_422",
                        "HTTP_429",
                    }:
                        uncertain = False
                        store.checkpoint_reliability_search(
                            rid, "COMMAND_REJECTED", {"candidate_id": cid, "code": exc.code}
                        )
                    raise
                store.checkpoint_reliability_search(
                    rid, "COMMAND_CONFIRMED", {"candidate_id": cid, "job_id": job["job_id"]}
                )
                config = getattr(remote, "config", {})
                deadline = perf_counter() + min(
                    request.timeout_seconds,
                    float(config.get("research_job_timeout_seconds", request.timeout_seconds)),
                )
                poll = max(
                    0.05,
                    min(
                        30,
                        float(
                            config.get(
                                "research_poll_seconds",
                                3 if motor.source["mode"] == "AWS_CLOUDFRONT" else 0.3,
                            )
                        ),
                    ),
                )
                while job["status"] in {"RUNNING", "QUEUED"}:
                    if perf_counter() > deadline:
                        raise TimeoutError(
                            "Study still running; reconcile job_id before any new command"
                        )
                    await asyncio.sleep(min(poll, max(0, deadline - perf_counter())))
                    if config.get("research_poll_jitter", False):
                        await asyncio.sleep(random.uniform(0, min(0.5, poll / 10)))
                    if perf_counter() >= deadline:
                        raise TimeoutError("Native job deadline reached; consult existing job_id")
                    async with asyncio.timeout(max(0.001, deadline - perf_counter())):
                        job = await motor.call(
                            "GET",
                            base + "/scenario-status/" + job["job_id"],
                            timeout=min(30, deadline - perf_counter()),
                        )
                    store.checkpoint_reliability_search(
                        rid,
                        "JOB_PROGRESS",
                        {
                            "candidate_id": cid,
                            "job_id": job["job_id"],
                            "status": job["status"],
                            "completed_steps": job.get("completed_steps"),
                        },
                    )
                    poll = min(
                        max(poll, min(30, float(config.get("research_poll_max_seconds", 10)))),
                        poll * max(1, min(2, float(config.get("research_poll_backoff", 1.25)))),
                    )
                uncertain = False
                steps = []
                if job["status"] == "COMPLETED":
                    after = 0
                    while after < count:
                        page = await motor.call(
                            "GET",
                            base
                            + "/asset-series/"
                            + job["job_id"]
                            + f"?after_step={after}&limit=1000",
                        )
                        if not page["rows"]:
                            raise ValueError("Incomplete native series")
                        if page["next_after_step"] <= after:
                            raise ValueError("Non advancing native pagination")
                        steps.extend(page["rows"])
                        after = page["next_after_step"]
                assessment = assess_portfolio(
                    job, steps, inventory, request, selected, per_resource, control
                )
                candidate = {
                    "candidate_id": cid,
                    "control": control,
                    "group": sorted(group),
                    "job_id": job["job_id"],
                    "assessment": assessment,
                    "native": job.get("result"),
                    "steps": steps,
                    "plans": plans,
                    "planned_soc": {
                        key: {"kind": "PLANNED", "kwh": plan["planned_soc_kwh"]}
                        for key, (plan, _) in per_resource.items()
                        if key in group
                    },
                    "knowledge_uris": sorted(
                        {
                            uri
                            for _, contexts in per_resource.values()
                            for c in contexts
                            for uri in c.get("evidence_uris", [])
                        }
                    ),
                }
                current.append(candidate)
                candidates.append(candidate)
                store.checkpoint_reliability_search(
                    rid, "CANDIDATE_EVALUATED", {k: v for k, v in candidate.items() if k != "steps"}
                )
            feasible = [c for c in current if c["assessment"]["status"] == "FEASIBLE_OBSERVED"]
            best = min(feasible, key=lambda c: c["assessment"]["objective"]) if feasible else None
            controls[control] = {
                "best_candidate_id": best["candidate_id"] if best else None,
                "status": "BEST_EVALUATED_NOT_GLOBAL" if best else "NO_FEASIBLE_CANDIDATE",
            }
        result = {
            "status": "EXPERIMENTAL",
            "request_id": rid,
            "source": motor.source,
            "session_id": session,
            "engine_version": inventory.get("engine_version"),
            "request": request.model_dump(mode="json"),
            "model_fingerprint": fingerprint,
            "preflight": inventory,
            "critical_asset": request.critical_asset,
            "controls": controls,
            "candidates": candidates,
            "selection_scope": "BEST_EVALUATED_NOT_GLOBAL",
            "wall_seconds": perf_counter() - started,
            "criticality_source": "ASSUMED_USER_WEIGHT",
            "topology_source": "OpenDSS.branch_catalog",
            "tariff_source": "ASSUMED_RESEARCH_AUD",
            "validity": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS",
            "pv_control": "NOT_ACTUATED",
            "flexible_load": "NOT_ACTUATED",
        }
        persist_portfolio(store, result)
        store.finish_reliability_search(rid, result)
        return result
    except (Exception, asyncio.CancelledError) as exc:
        store.finish_reliability_search(
            rid,
            {
                "status": "RECONCILIATION_REQUIRED" if uncertain else "BLOCKED",
                "source": motor.source,
                "session_id": session,
                "reason": getattr(exc, "code", type(exc).__name__),
                "candidates": candidates,
            },
        )
        raise
    finally:
        # Never close an uncertain native job: retain the session for reconciliation.
        if own_session and session and not uncertain:
            await motor.call("DELETE", f"/simulations/{session}")


def assess_portfolio(job, steps, inventory, request, selected, per_resource, control):
    if job["status"] != "COMPLETED":
        return {"status": "REJECTED", "reasons": [job.get("reason", job["status"])]}
    if len(steps) != request.hours * 60 // request.step_minutes or [
        s["step"] for s in steps
    ] != list(range(1, len(steps) + 1)):
        return {"status": "INCOMPLETE", "reasons": ["Native interval count or sequence mismatch"]}
    if (job.get("result") or {}).get("model_fingerprint") != inventory["model_fingerprint"]:
        return {"status": "INCOMPLETE", "reasons": ["Native model fingerprint mismatch"]}
    try:
        for index, step in enumerate(steps):
            expected = request.start + timedelta(minutes=index * request.step_minutes)
            if datetime.fromisoformat(
                step["interval_start_utc"]
            ) != expected or datetime.fromisoformat(
                step["interval_end_utc"]
            ) != expected + timedelta(minutes=request.step_minutes):
                return {"status": "INCOMPLETE", "reasons": ["Native interval timestamp mismatch"]}
    except (ValueError, TypeError, KeyError):
        return {"status": "INCOMPLETE", "reasons": ["Native interval timestamp missing or invalid"]}
    values = dict.fromkeys(OPERATIONAL_UNITS, 0.0)
    violations = []
    initial = {r["element"].casefold(): r for r in inventory["storage"]}
    for index, step in enumerate(steps):
        dt = step["duration_hours"]
        if not step["converged"]:
            violations.append({"time": step["interval_start_utc"], "reason": "NONCONVERGENCE"})
        if (
            step["min_voltage_pu"] < request.voltage_min_pu
            or step["max_voltage_pu"] > request.voltage_max_pu
        ):
            violations.append({"time": step["interval_start_utc"], "reason": "VOLTAGE"})
        for a in step["assets"]:
            u = a["utilization"]
            if u is None:
                return {"status": "INCOMPLETE", "reasons": ["Unverified rating"]}
            importance = (
                request.criticality
                if a["asset_id"].casefold() == request.critical_asset.casefold()
                else 1
            )
            values["utilization"] += importance * u * u * dt
            values["overload"] += importance * max(0, u - 1) ** 2 * dt
            if u > 1:
                violations.append(
                    {
                        "time": step["interval_start_utc"],
                        "asset_id": a["asset_id"],
                        "reason": "OVERLOAD",
                        "utilization": u,
                    }
                )
        for s in step["storage"]:
            resource = initial[s["asset_id"].casefold()]
            if index == 0 and abs(s["soc_before_kwh"] - resource["soc_kwh"]) > 1e-6:
                return {"status": "INCOMPLETE", "reasons": ["Initial SOC mismatch"]}
            if (
                not resource["reserve_kwh"] - 1e-6
                <= s["soc_after_kwh"]
                <= resource["capacity_kwh"] + 1e-6
            ):
                violations.append(
                    {"time": step["interval_end_utc"], "asset_id": s["asset_id"], "reason": "SOC"}
                )
            context = per_resource[s["asset_id"].casefold()][1][index]
            if (
                control == "B2"
                and context.get("availability") == "UNAVAILABLE"
                and s["state"].casefold() != "idling"
            ):
                violations.append(
                    {
                        "time": step["interval_end_utc"],
                        "asset_id": s["asset_id"],
                        "reason": "TKG_AVAILABILITY",
                    }
                )
            if s["soc_after_kwh"] < context.get("min_soc_kwh", 0) - 1e-6:
                violations.append(
                    {
                        "time": step["interval_end_utc"],
                        "asset_id": s["asset_id"],
                        "reason": "TKG_RESERVE",
                    }
                )
            values["throughput"] += abs(s["observed_kw"]) * dt
        values["losses"] += step["loss_kw"] * dt
        values["cost"] += max(0, -step["total_kw"]) * 0.1 * dt
    score = reliability_objective(values, request.references, request.weights)
    return {
        "status": "VIOLATION_REMAINS" if violations else "FEASIBLE_OBSERVED",
        "objective": score,
        "values": values,
        "units": OPERATIONAL_UNITS,
        "violations": violations,
        "reasons": [],
        "references": request.references,
        "weights": request.weights,
    }


def persist_portfolio(store, result):
    ds = Dataset()
    run = result["request_id"]
    for c in result["candidates"]:
        graph = ds.graph(URIRef(f"urn:derms:research:{run}:{c['candidate_id']}"))
        candidate = URIRef(str(graph.identifier) + ":decision")
        graph.add((candidate, K.status, Literal(c["assessment"]["status"])))
        run_node = URIRef("urn:derms:research:" + run)
        graph.add((candidate, K.run, run_node))
        graph.add((candidate, K.nativeJobId, Literal(c["job_id"])))
        graph.add((run_node, K.modelFingerprint, Literal(result["model_fingerprint"])))
        if result.get("session_id"):
            graph.add((run_node, K.nativeSessionId, Literal(result["session_id"])))
        origin = result.get("source", {})
        if origin.get("mode"):
            graph.add((run_node, K.originMode, Literal(origin["mode"])))
            graph.add((run_node, K.publicOrigin, URIRef(origin["public_origin"])))
        for service in origin.get("ecs_images", []):
            for item in service["images"]:
                image = URIRef("urn:derms:image:" + item["ecr_digest"])
                graph.add((run_node, K.engineImage, image))
                graph.add((image, K.repositoryTag, Literal(item["repository_tag"])))
        if c["assessment"].get("objective") is not None:
            graph.add((candidate, K.operationalObjective, Literal(c["assessment"]["objective"])))
            graph.add((candidate, K.objectiveUnit, Literal("dimensionless")))
        zone = ((c.get("native") or {}).get("reliability") or {}).get("zone") or {}
        for field, predicate, unit in [
            ("saidi_hours_per_customer_year", K.saidiAnnual, "h/customer/year"),
            ("saifi_interruptions_per_customer_year", K.saifiAnnual, "interruptions/customer/year"),
        ]:
            if zone.get(field) is not None:
                observation = URIRef(str(candidate) + ":" + field)
                graph.add((candidate, predicate, observation))
                graph.add((observation, K.value, Literal(zone[field])))
                graph.add((observation, K.unit, Literal(unit)))
                graph.add(
                    (
                        observation,
                        K.source,
                        Literal("OpenDSS.DoReliabilityCalc; ASSUMED_NOT_CALIBRATED"),
                    )
                )

        for uri in c["knowledge_uris"]:
            graph.add((candidate, K.usedKnowledge, URIRef(uri)))
        for step in c["steps"]:
            for item in step["assets"] + step["storage"]:
                asset = asset_uri(result["model_fingerprint"], item["asset_id"])
                state = URIRef(
                    str(graph.identifier)
                    + f":state:{step['step']}:"
                    + quote(item["asset_id"], safe="")
                )
                graph.add((state, RDF.type, K.ObservedState))
                graph.add((state, K.asset, asset))
                graph.add((state, K.candidate, candidate))
                graph.add((state, K.time, Literal(step["interval_end_utc"], datatype=XSD.dateTime)))
                graph.add((state, K.source, Literal("OBSERVED_FROM_OPENDSS")))
                graph.add(
                    (
                        state,
                        K.intervalStart,
                        Literal(step["interval_start_utc"], datatype=XSD.dateTime),
                    )
                )
                for key in (
                    "utilization",
                    "soc_before_kwh",
                    "soc_after_kwh",
                    "soc_after_percent",
                    "requested_kw",
                    "observed_kw",
                    "overload_hours",
                ):
                    if item.get(key) is not None:
                        graph.add((state, K[key], Literal(item[key])))
    store.merge_dataset(ds)
