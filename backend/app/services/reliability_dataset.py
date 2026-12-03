"""One RDF dataset view combining preserved historical graphs and new observations."""
from urllib.parse import quote

from rdflib import RDF, XSD, Dataset, Literal, Namespace, URIRef

from backend.app.services.tkg_builder import RESOURCE, TKG

REL = Namespace("https://example.org/derms/reliability#")


def build_dataset(search_id, search, historical=None, cim_mapping=None):
    dataset = Dataset()
    for name, graph in (historical or {}).items():
        target = dataset.graph(URIRef(name))
        for triple in graph:
            target.add(triple)
    network = dataset.graph(URIRef("https://example.org/derms/graph/network/reference"))
    for dss, cim_uri in (cim_mapping or {}).items():
        asset = RESOURCE["DSS/" + quote(dss.casefold(), safe="")]
        network.add((asset, RDF.type, TKG.Asset))
        network.add((asset, REL.dssIdentifier, Literal(dss)))
        network.add((asset, REL.mapsToCIM, URIRef(cim_uri)))
        network.add((asset, REL.mappingStatus, Literal("USER_SUPPLIED_NOT_INDEPENDENTLY_VERIFIED")))
    for candidate in search.get("candidates", []):
        cid = candidate["candidate_id"]
        base = f"https://example.org/derms/search/{search_id}/candidate/{cid}"
        graph = dataset.graph(URIRef(base))
        c = URIRef(base)
        graph.add((c, RDF.type, REL.Candidate))
        graph.add((c, REL.status, Literal(candidate.get("assessment", {}).get("status", "INCOMPLETE"))))
        objective = candidate.get("assessment", {}).get("objective")
        if objective is not None:
            graph.add((c, REL.objective, Literal(objective, datatype=XSD.double)))
        report = candidate.get("report", {})
        for scenario in ("baseline", "degraded", "derms"):
            zone = report.get("scenarios", {}).get(scenario, {}).get("zone")
            if not zone:
                continue
            evaluation = URIRef(base + "/evaluation/" + scenario)
            graph.add((c, REL.hasEvaluation, evaluation))
            graph.add((evaluation, REL.scenario, Literal(scenario)))
            graph.add((evaluation, REL.zone, Literal(zone["meter"])))
            graph.add((evaluation, REL.horizon, Literal("annual")))
            graph.add((evaluation, REL.sourceKind, Literal("SIMULATED")))
            graph.add((evaluation, REL.saidi, Literal(zone["saidi_hours_per_customer_year"])))
            graph.add((evaluation, REL.saifi, Literal(zone["saifi_interruptions_per_customer_year"])))
        steps = report.get("scenarios", {}).get("derms_qsts", [])
        commands = report.get("commands", [])
        dispatch = report.get("dispatch", {}).get("rows", [])
        context = report.get("tkg_context", [])
        for index, step in enumerate(steps):
            instant = step.get("interval_start_utc")
            for observation in (step.get("assets") or []) + step.get("storage", []):
                asset_name = observation["asset_id"]
                asset = RESOURCE["DSS/" + quote(asset_name.casefold(), safe="")]
                state = URIRef(base + f"/state/{index}/" + quote(asset_name.casefold(), safe=""))
                graph.add((state, RDF.type, REL.AssetState))
                graph.add((state, REL.asset, asset))
                graph.add((state, REL.scenario, Literal("derms")))
                graph.add((state, REL.sourceKind, Literal("SIMULATED")))
                if instant:
                    graph.add((state, REL.validFrom, Literal(instant, datatype=XSD.dateTime)))
                if step.get("interval_end_utc"):
                    graph.add((state, REL.validTo, Literal(step["interval_end_utc"], datatype=XSD.dateTime)))
                if observation.get("utilization") is not None:
                    graph.add((state, REL.utilization, Literal(observation["utilization"])))
                for field, unit in (("soc_before_kwh", "kWh"), ("soc_after_kwh", "kWh"),
                                    ("soc_before_percent", "%"), ("soc_after_percent", "%"),
                                    ("observed_kw", "kW"), ("requested_kw", "kW")):
                    if observation.get(field) is not None:
                        graph.add((state, REL[field], Literal(observation[field])))
                        graph.add((REL[field], REL.unit, Literal(unit)))
                if instant:
                    graph.add((state, REL.candidate, c))
                decision = URIRef(base + f"/decision/{index}")
                graph.add((state, REL.evaluates, decision))
            if index < len(commands):
                decision = URIRef(base + f"/decision/{index}")
                graph.add((c, REL.hasDecision, decision))
                graph.add((decision, RDF.type, REL.StorageDecision))
                if commands[index].get("observed_kw") is not None:
                    graph.add((decision, REL.observedKW, Literal(commands[index]["observed_kw"])))
                if index < len(dispatch):
                    graph.add((decision, REL.requestedDERMSKW, Literal(dispatch[index]["battery_kw"])))
                if index < len(context) and context[index].get("evidence_uri"):
                    graph.add((decision, TKG.usedKnowledge, URIRef(context[index]["evidence_uri"])))
        stress = report.get("scenarios", {}).get("derms_stress") or {}
        if stress.get("lambda_adjusted") is not None:
            graph.add((c, REL.adjustedFaultRate, Literal(stress["lambda_adjusted"])))
            graph.add((c, REL.faultRateUnit, Literal(stress.get("lambda_unit", "NO_DATA"))))
    return dataset


def query_asset_interval(dataset, asset_id, start, end, scenario="derms"):
    query = """PREFIX rel: <https://example.org/derms/reliability#>
      SELECT ?state ?time ?utilization ?soc_kwh ?soc_percent ?observed_kw WHERE { GRAPH ?g {
        ?state a rel:AssetState ; rel:asset ?asset ; rel:scenario ?scenario ; rel:validFrom ?time .
        OPTIONAL { ?state rel:utilization ?utilization }
        OPTIONAL { ?state rel:soc_after_kwh ?soc_kwh }
        OPTIONAL { ?state rel:soc_after_percent ?soc_percent }
        OPTIONAL { ?state rel:observed_kw ?observed_kw }
        FILTER (?time >= ?start && ?time < ?end)
      }} ORDER BY ?time"""
    asset = RESOURCE["DSS/" + quote(asset_id.casefold(), safe="")]
    bindings = {"asset": asset, "scenario": Literal(scenario),
                "start": Literal(start, datatype=XSD.dateTime), "end": Literal(end, datatype=XSD.dateTime)}
    return [{"state": str(row.state), "time": str(row.time),
             "utilization": float(row.utilization) if row.utilization is not None else None,
             "soc_kwh": float(row.soc_kwh) if row.soc_kwh is not None else None,
             "soc_percent": float(row.soc_percent) if row.soc_percent is not None else None,
             "observed_kw": float(row.observed_kw) if row.observed_kw is not None else None}
            for row in dataset.query(query, initBindings=bindings)]
