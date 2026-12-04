import pytest
from rdflib import RDF, XSD, Dataset, Literal, URIRef

from backend.app.contracts.research import PortfolioRequest
from backend.app.persistence.sqlite_store import Store
from backend.app.services.research_portfolio import (
    K,
    asset_uri,
    constraints_asof,
    downstream_resources,
    knowledge_graph,
    resource_plan,
)
from backend.app.services.research_rag import retrieve


def inventory():
    return {
        "model_fingerprint": "unit-model",
        "storage": [
            {
                "element": "Storage.test",
                "bus": "load",
                "rated_kw": 10,
                "capacity_kwh": 100,
                "soc_kwh": 60,
                "reserve_kwh": 20,
                "charge_efficiency_percent": 95,
                "discharge_efficiency_percent": 95,
            }
        ],
        "branches": [{"element": "Transformer.target", "bus_from": "source", "bus_to": "load"}],
    }


def test_persisted_topology_and_temporal_restriction_change_multi_resource_plan(tmp_path):
    data = inventory()
    request = PortfolioRequest(
        start="2025-01-01T00:00:00Z",
        critical_asset="Transformer.target",
        events=[
            {
                "element": "Storage.test",
                "start": "2025-01-01T17:00:00Z",
                "end": "2025-01-01T20:00:00Z",
                "available": False,
            }
        ],
    )
    ds, graph_id = knowledge_graph(data, request, "unit")
    store = Store(tmp_path / "knowledge.sqlite")
    store.merge_dataset(ds)
    restored = Store(store.path).dataset().graph(graph_id)
    assert downstream_resources(data, "Transformer.target") == {"storage.test"}
    unconstrained = resource_plan(data["storage"][0], request, [{"availability": "AVAILABLE"}] * 48)
    from datetime import timedelta

    contexts = [
        constraints_asof(
            restored, "unit-model", "Storage.test", request.start + timedelta(minutes=i * 30)
        )
        for i in range(48)
    ]
    constrained = resource_plan(data["storage"][0], request, contexts)
    assert any(v > 0 for v in unconstrained["kw"][34:40])
    assert all(abs(v) < 1e-7 for v in constrained["kw"][34:40])
    assert contexts[35]["evidence_uris"]


def test_rag_run_and_candidate_scope_never_returns_other_run(tmp_path):
    store = Store(tmp_path / "rag.sqlite")
    for rid, value in (("a", 42), ("other", 999)):
        assert store.begin_reliability_search(rid, {})
        store.finish_reliability_search(
            rid,
            {
                "status": "EXPERIMENTAL",
                "model_fingerprint": "unit-model",
                "candidates": [{"candidate_id": "B2-test", "assessment": {"objective": 1}}],
            },
        )
        ds = Dataset()
        graph = ds.graph(URIRef("urn:graph:" + rid))
        state = URIRef("urn:state:" + rid)
        for triple in [
            (state, RDF.type, K.ObservedState),
            (state, K.asset, asset_uri("unit-model", "Storage.test")),
            (state, K.candidate, URIRef(f"urn:derms:research:{rid}:B2-test:decision")),
            (state, K.time, Literal("2025-01-01T00:30:00Z", datatype=XSD.dateTime)),
            (state, K.soc_after_kwh, Literal(value)),
        ]:
            graph.add(triple)
        store.merge_dataset(ds)
    evidence = retrieve(
        store, "a", "B2-test", "Storage.test", "2025-01-01T00:00:00Z", "2025-01-02T00:00:00Z"
    )
    assert any(c["value"] == 42 for c in evidence["claims"])
    assert all(c["value"] != 999 for c in evidence["claims"])


@pytest.mark.asyncio
async def test_uncertain_session_creation_is_journalled_without_retry(tmp_path):
    from backend.app.services.research_portfolio import run_portfolio

    class Remote:
        base_url = "http://127.0.0.1:19101"
        calls = 0

        async def create(self, case):
            self.calls += 1
            raise TimeoutError("Creation response lost")

    store = Store(tmp_path / "uncertain.sqlite")
    request = PortfolioRequest(start="2025-01-01T00:00:00Z")
    remote = Remote()
    with pytest.raises(TimeoutError):
        await run_portfolio(remote, store, request)
    assert remote.calls == 1
    assert (
        store.get_reliability_search(str(request.request_id))["result"]["status"]
        == "RECONCILIATION_REQUIRED"
    )
    with pytest.raises(ValueError, match="already exists"):
        await run_portfolio(remote, store, request)
    assert remote.calls == 1


def test_tariff_vector_follows_actual_local_clock_over_multiple_days():
    from datetime import datetime, timedelta

    from backend.app.services.dispatcher import tariff

    start = datetime.fromisoformat("2025-01-01T18:00:00-05:00")
    prices = [0.5 if 17 <= (start + timedelta(hours=i)).hour < 20 else 0.1 for i in range(48)]
    scenario = {"tariff": {"buy_prices_aud_per_kwh": prices}}
    assert tariff(scenario, 0) == tariff(scenario, 24) == 0.5
    assert tariff(scenario, 2) == tariff(scenario, 26) == 0.1


def test_unknown_asset_has_no_unrelated_sql_claims(tmp_path):
    store = Store(tmp_path / "unknown.sqlite")
    store.begin_reliability_search("a", {})
    store.finish_reliability_search(
        "a",
        {
            "status": "EXPERIMENTAL",
            "model_fingerprint": "unit",
            "candidates": [{"candidate_id": "B2-test", "assessment": {"objective": 42}}],
        },
    )
    packet = retrieve(
        store, "a", "B2-test", "Storage.unknown", "2025-01-01T00:00:00Z", "2025-01-01T01:00:00Z"
    )
    assert packet["claims"] == [] and packet["missing"] == "NO_DATA"
