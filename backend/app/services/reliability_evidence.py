"""Named RDF graphs for this experimental run; existing graphs remain unchanged."""

from rdflib import RDF, Dataset, Literal, Namespace, URIRef

NS = Namespace("https://example.org/derms/reliability#")


def evidence_dataset(run_id: str, result: dict) -> Dataset:
    dataset = Dataset()
    base = f"https://example.org/derms/run/{run_id}"
    provenance = dataset.graph(URIRef(base + "/provenance"))
    run = URIRef(base)
    provenance.add((run, RDF.type, NS.Run))
    provenance.add((run, NS.sourceKind, Literal("ASSUMED")))
    provenance.add((run, NS.status, Literal(result["status"])))
    graph = dataset.graph(URIRef(base + "/reliability"))
    for name in ("baseline", "degraded", "derms"):
        item = result.get("scenarios", {}).get(name)
        if not item or not item.get("zone"):
            continue
        zone = item["zone"]
        subject = URIRef(base + "/scenario/" + name)
        graph.add((subject, RDF.type, NS.ZoneEvaluation))
        graph.add((subject, NS.sourceKind, Literal("SIMULATED")))
        graph.add((subject, NS.zone, Literal(zone["meter"])))
        graph.add((subject, NS.horizon, Literal("annual")))
        graph.add((subject, NS.saidiHoursPerCustomerYear, Literal(zone["saidi_hours_per_customer_year"])))
        graph.add((subject, NS.saifiInterruptionsPerCustomerYear, Literal(zone["saifi_interruptions_per_customer_year"])))
    decisions = dataset.graph(URIRef(base + "/decision"))
    for index, command in enumerate(result.get("commands", []), 1):
        subject = URIRef(base + f"/decision/{index}")
        decisions.add((subject, RDF.type, NS.StorageDecision))
        decisions.add((subject, NS.sourceKind, Literal("SIMULATED")))
        decisions.add((subject, NS.status, Literal(command.get("status", "NO_DATA"))))
        if command.get("observed_kw") is not None:
            decisions.add((subject, NS.observedKW, Literal(command["observed_kw"])))
    return dataset
