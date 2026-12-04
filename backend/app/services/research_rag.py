"""SQL/RDF retrieval with bounded verified claims, not free-form operating instructions."""

from datetime import datetime
from math import isfinite
from urllib.parse import quote

from rdflib import XSD, Literal, URIRef

from backend.app.services.research_portfolio import asset_uri


def sql_claims(result, run_id, candidate_id=None):
    claims = []
    for candidate in result.get("candidates", []):
        cid = candidate["candidate_id"]
        if candidate_id and cid != candidate_id:
            continue
        native = candidate.get("native") or {}
        zone = native.get("reliability", {}).get("zone") or candidate.get("report", {}).get(
            "scenarios", {}
        ).get("derms", {}).get("zone")
        values = [
            (
                "operational_objective",
                candidate.get("assessment", {}).get("objective"),
                "dimensionless",
            )
        ]
        if candidate.get("control") in result.get("controls", {}):
            values.append(
                (
                    "best_evaluated",
                    int(result["controls"][candidate["control"]].get("best_candidate_id") == cid),
                    "indicator",
                )
            )
        if native.get("assets"):
            values.append(
                (
                    "overload_asset_hours",
                    sum(a["overload_hours"] for a in native["assets"]),
                    "asset-h",
                )
            )
        if zone:
            values.extend(
                [
                    ("SAIDI", zone.get("saidi_hours_per_customer_year"), "h/customer/year"),
                    (
                        "SAIFI",
                        zone.get("saifi_interruptions_per_customer_year"),
                        "interruptions/customer/year",
                    ),
                ]
            )
        for name, value, unit in values:
            if value is not None and not isfinite(float(value)):
                continue
            claims.append(
                {
                    "id": f"urn:derms:claim:{quote(run_id, safe='')}:{quote(cid, safe='')}:{name}",
                    "name": name,
                    "value": value,
                    "unit": unit,
                    "candidate_id": cid,
                    "run_id": run_id,
                    "source_kind": "SIMULATED" if name != "operational_objective" else "DERIVED",
                    "source": "persisted_native_result"
                    if name != "operational_objective"
                    else "persisted_operational_assessment",
                    "zone": zone.get("meter") if zone else None,
                    "horizon": "annual" if name in {"SAIDI", "SAIFI"} else "simulation_window",
                    "model_fingerprint": native.get("model_fingerprint")
                    or result.get("model_fingerprint"),
                }
            )
    return claims


def retrieve(store, run_id, candidate_id=None, asset_id=None, start=None, end=None):
    record = store.get_reliability_search(run_id)
    if not record or not record.get("result"):
        raise ValueError("Stored result unavailable")
    result = record["result"]
    if candidate_id and candidate_id not in {
        c["candidate_id"] for c in result.get("candidates", [])
    }:
        raise ValueError("Candidate does not belong to this run")
    claims = [] if asset_id else sql_claims(result, run_id, candidate_id)
    if asset_id:
        if not start or not end:
            raise ValueError("Asset retrieval requires start/end with timezone")
        a, b = (datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (start, end))
        if a.utcoffset() is None or b.utcoffset() is None or a >= b:
            raise ValueError("Invalid evidence interval")
        ds = store.dataset()
        asset = asset_uri(result["model_fingerprint"], asset_id)
        query = """PREFIX k:<https://example.org/derms/research#>
            SELECT ?state ?time ?soc ?utilization ?requested ?observed ?percent WHERE { GRAPH ?g {
              ?state a k:ObservedState; k:asset ?asset; k:time ?time; k:candidate ?candidate .
              OPTIONAL {?state k:soc_after_kwh ?soc} OPTIONAL {?state k:utilization ?utilization}
              OPTIONAL {?state k:requested_kw ?requested} OPTIONAL {?state k:observed_kw ?observed}
              OPTIONAL {?state k:soc_after_percent ?percent}
              FILTER(?time>=?start && ?time<?end)
            }} ORDER BY ?time LIMIT 96"""
        # Candidate binding ensures a run/asset query never leaks another run's state.
        ids = (
            [candidate_id]
            if candidate_id
            else [c["candidate_id"] for c in result.get("candidates", [])]
        )
        for cid in ids:
            bindings = {
                "asset": asset,
                "start": Literal(start, datatype=XSD.dateTime),
                "end": Literal(end, datatype=XSD.dateTime),
                "candidate": URIRef(f"urn:derms:research:{run_id}:{cid}:decision"),
            }
            for row in ds.query(query, initBindings=bindings):
                for name, value, unit in (
                    ("soc_after_kwh", row.soc, "kWh"),
                    ("utilization", row.utilization, "pu"),
                    ("requested_kw", row.requested, "kW"),
                    ("observed_kw", row.observed, "kW"),
                    ("soc_after_percent", row.percent, "%"),
                ):
                    if value is not None:
                        claims.append(
                            {
                                "id": str(row.state) + ":" + name,
                                "name": name,
                                "value": float(value),
                                "unit": unit,
                                "time": str(row.time),
                                "asset_id": asset_id,
                                "candidate_id": cid,
                                "run_id": run_id,
                                "source_kind": "SIMULATED",
                                "source": str(row.state),
                                "model_fingerprint": result["model_fingerprint"],
                            }
                        )
        events = ds.query(
            """PREFIX k:<https://example.org/derms/research#>
            SELECT ?e ?available ?from ?to WHERE { GRAPH ?g {
                ?e k:resource ?asset; k:validFrom ?from; k:validTo ?to; k:available ?available .
                FILTER(?from < ?end && ?to > ?start)
            }}""",
            initBindings={
                "g": URIRef(f"urn:derms:research:{run_id}:knowledge"),
                "asset": asset,
                "start": Literal(start, datatype=XSD.dateTime),
                "end": Literal(end, datatype=XSD.dateTime),
            },
        )
        for event in events:
            instant = max(a, event[2].toPython())
            for cid in ids:
                claims.append(
                    {
                        "id": str(event.e) + ":" + quote(cid, safe="") + ":availability",
                        "name": "availability",
                        "value": "AVAILABLE" if event.available.toPython() else "UNAVAILABLE",
                        "unit": "state",
                        "run_id": run_id,
                        "candidate_id": cid,
                        "asset_id": asset_id,
                        "time": instant.isoformat(),
                        "validFrom": str(event[2]),
                        "validTo": str(event.to),
                        "source_kind": "ASSUMED",
                        "source": str(event.e),
                        "enforced_by_control": cid.startswith("B2-"),
                        "model_fingerprint": result["model_fingerprint"],
                    }
                )
    return {
        "run_id": run_id,
        "candidate_id": candidate_id,
        "asset_id": asset_id,
        "start": start,
        "end": end,
        "claims": claims,
        "scope": "PERSISTED_SQL_AND_RDF",
        "missing": "NO_DATA" if not claims else None,
    }


def render_claims(claims):
    if not claims:
        return "NO_DATA: no verified claims available."
    return "\n".join(
        f"{c['name']}: {c['value'] if c['value'] is not None else 'NO_DATA'} {c['unit']} [{c['id']}] ({c['source_kind']})"
        for c in claims
    )
