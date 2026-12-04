"""MOCK/unit security and transport tests; never counted as AWS validation."""

import asyncio
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.research import router
from backend.app.integrations.opendss_http import RemoteOpenDSS, UpstreamError
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.integrations.research_destination import research_destination
from backend.app.persistence.sqlite_store import Store

ORIGIN = "https://authorized.cloudfront.net"


@pytest.mark.parametrize(
    "url,enabled,allowed,ok",
    [
        ("http://127.0.0.1:19101", False, "", True),
        ("http://localhost:8000", False, "", True),
        ("http://[::1]:8000", False, "", True),
        (ORIGIN, False, ORIGIN, False),
        (ORIGIN, True, ORIGIN, True),
        ("https://authorized.cloudfront.net:443", True, ORIGIN, True),
        ("http://authorized.cloudfront.net", True, ORIGIN, False),
        ("https://other.cloudfront.net", True, ORIGIN, False),
        ("https://authorized.cloudfront.net.evil.test", True, ORIGIN, False),
        ("https://u:p@authorized.cloudfront.net", True, ORIGIN, False),
        (ORIGIN + "/path", True, ORIGIN, False),
        (ORIGIN + "?x=1", True, ORIGIN, False),
        (ORIGIN + "#x", True, ORIGIN, False),
        ("https://authorized.cloudfront.net:8443", True, ORIGIN, False),
        ("https://authorized.cloudfront.net.", True, ORIGIN, False),
        ("http://user:pw@localhost", False, "", False),
        ("http://localhost/path", False, "", False),
        ("file://localhost", False, "", False),
    ],
)
def test_exact_origin_before_network(url, enabled, allowed, ok):
    remote = SimpleNamespace(
        base_url=url,
        config={"research_remote_enabled": enabled, "research_remote_allowed_origin": allowed},
    )
    if ok:
        assert research_destination(remote)["mode"] in {"LOCAL_REVIEW", "AWS_CLOUDFRONT"}
    else:
        with pytest.raises(ValueError, match="BLOCKED_REMOTE_DESTINATION"):
            research_destination(remote)


@pytest.mark.parametrize(
    "path,payload",
    [
        ("/research/v1/portfolios", {"start": "2025-01-01T00:00:00Z"}),
        ("/research/v1/preflight", {"case": "research_ieee13"}),
        ("/research/v1/import-model", None),
    ],
)
def test_all_research_entrypoints_reject_before_network(tmp_path, path, payload):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    remote = SimpleNamespace(base_url=ORIGIN, config={})
    app.state.services = SimpleNamespace(remote=remote, store=Store(tmp_path / "scope.sqlite"))
    with TestClient(app) as client:
        response = client.post("/api" + path, json=payload)
        assert response.status_code in {403, 422}
        assert "BLOCKED_REMOTE_DESTINATION" in response.text


class Token:
    async def token_for(self, client):
        return "fixture-token"

    def expire(self):
        pass


def remote_for(handler, **config):
    client = httpx.AsyncClient(
        base_url=ORIGIN, transport=httpx.MockTransport(handler), follow_redirects=True
    )
    remote = RemoteOpenDSS({"base_url": ORIGIN, **config}, client)
    remote.auth = Token()
    return remote


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [429, 502, 503, 504])
async def test_safe_get_retries_bounded_respects_retry_after(monkeypatch, status):
    calls = []
    waits = []

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", sleep)

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status if len(calls) == 1 else 200, json={"ok": True}, headers={"Retry-After": "2"}
        )

    remote = remote_for(handler)
    try:
        assert await remote.request("GET", "/models") == {"ok": True}
        assert len(calls) == 2 and waits == [2]
    finally:
        await remote.aclose()


@pytest.mark.asyncio
async def test_long_retry_after_does_not_retry_early():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"Retry-After": "999"})

    remote = remote_for(handler)
    try:
        with pytest.raises(UpstreamError, match="HTTP 429"):
            await remote.request("GET", "/models")
        assert len(calls) == 1
    finally:
        await remote.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [403, 409, 429, 502, 503, 504])
async def test_post_never_replayed(status):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(status)

    remote = remote_for(handler)
    try:
        with pytest.raises(UpstreamError) as exc:
            await remote.request("POST", "/simulations", json={"topology": "research_ieee13"})
        assert exc.value.code == "HTTP_" + str(status)
        assert len(calls) == 1
        assert "fixture-token" not in str(exc.value)
    finally:
        await remote.aclose()


@pytest.mark.asyncio
async def test_uncertain_post_no_retry():
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("fixture transport drop", request=request)

    remote = remote_for(handler)
    try:
        with pytest.raises(UpstreamError) as exc:
            await remote.request("POST", "/simulations")
        assert exc.value.code == "NETWORK_ERROR" and len(calls) == 1
    finally:
        await remote.aclose()


@pytest.mark.asyncio
async def test_redirect_never_followed_even_injected_client():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(307, headers={"Location": "https://other.example/models"})

    remote = remote_for(handler)
    try:
        with pytest.raises(UpstreamError) as exc:
            await remote.request("GET", "/models")
        assert exc.value.code == "BLOCKED_REMOTE_DESTINATION" and len(calls) == 1
    finally:
        await remote.aclose()


@pytest.mark.asyncio
async def test_get_token_expiry_refresh_does_not_replay_command():
    calls = []
    gets = 0

    def handler(request):
        nonlocal gets
        calls.append(request.url.path)
        if request.url.path == "/auth/token":
            return httpx.Response(200, json={"access_token": "fake", "expires_in": 600})
        gets += 1
        return httpx.Response(401 if gets == 1 else 200, json={"ok": True})

    client = httpx.AsyncClient(base_url=ORIGIN, transport=httpx.MockTransport(handler))
    remote = RemoteOpenDSS(
        {"base_url": ORIGIN, "username": "fixture", "password": "not-a-real-secret"}, client
    )
    try:
        assert await remote.request("GET", "/models") == {"ok": True}
        assert calls.count("/auth/token") == 2
    finally:
        await remote.aclose()


@pytest.mark.asyncio
async def test_request_total_deadline_persists_uncertain_creation(tmp_path):
    from backend.app.contracts.research import PortfolioRequest
    from backend.app.services.research_portfolio import run_portfolio

    class Slow:
        base_url = "http://127.0.0.1:19101"

        async def create(self, case):
            await asyncio.sleep(10)

    store = Store(tmp_path / "deadline.sqlite")
    request = PortfolioRequest(start="2025-01-01T00:00:00Z", timeout_seconds=1)
    with pytest.raises(TimeoutError):
        await run_portfolio(Slow(), store, request)
    row = store.get_reliability_search(str(request.request_id))
    assert row["result"]["status"] == "RECONCILIATION_REQUIRED"
    assert row["events"][0]["stage"] == "SESSION_CREATE_PENDING"


@pytest.mark.asyncio
async def test_missing_job_is_context_lost_not_route_fallback():
    class Remote:
        base_url = "http://127.0.0.1:19101"

        async def checked(self, *args, **kwargs):
            raise UpstreamError("HTTP_404", "not found")

    with pytest.raises(UpstreamError) as exc:
        await ReliabilityMotor(Remote()).call("GET", "/simulations/s/research/v1/scenario-status/j")
    assert exc.value.code == "CONTEXT_LOST"


@pytest.mark.parametrize(
    "path", ["/research/v1/portfolios", "/research/v1/preflight", "/research/v1/import-model"]
)
def test_authorized_cloud_reaches_all_three_entrypoints(monkeypatch, tmp_path, path):
    from backend.app.api import research as api

    app = FastAPI()
    app.include_router(router, prefix="/api")
    calls = []

    class FakeRemote:
        base_url = ORIGIN
        config = {"research_remote_enabled": True, "research_remote_allowed_origin": ORIGIN}

        async def create(self, case):
            calls.append("create")
            return {"session_id": "owned-fixture"}

        async def checked(self, method, path, **kwargs):
            calls.append(method)
            return {"status": "READY"}

        async def health(self):
            return {"state": "HEALTHY"}

        async def _get_token(self):
            return "fixture-only"

        client = httpx.AsyncClient(
            base_url=ORIGIN,
            transport=httpx.MockTransport(
                lambda req: httpx.Response(200, json={"model_id": "fixture"})
            ),
        )

    async def contract(*args):
        return {}

    async def portfolio(*args):
        calls.append("portfolio")
        return {"status": "MOCK"}

    monkeypatch.setattr(api, "cloud_contract", contract)
    monkeypatch.setattr(api, "run_portfolio", portfolio)
    app.state.services = SimpleNamespace(
        remote=FakeRemote(), store=Store(tmp_path / "entry.sqlite")
    )
    with TestClient(app) as client:
        if path.endswith("preflight"):
            response = client.post("/api" + path, json={"case": "research_ieee13"})
        elif path.endswith("import-model"):
            response = client.post("/api" + path, files={"file": ("fixture.zip", b"fixture")})
        else:
            response = client.post("/api" + path, json={"start": "2025-01-01T00:00:00Z"})
        assert response.status_code == 200
    assert calls or path.endswith("import-model")


def test_background_progress_idempotency_and_persisted_exports(monkeypatch, tmp_path):
    from backend.app.api import research as api

    app = FastAPI()
    app.include_router(router, prefix="/api")
    store = Store(tmp_path / "jobs.sqlite")
    app.state.services = SimpleNamespace(
        remote=SimpleNamespace(base_url="http://localhost:19101", config={}), store=store
    )
    calls = []

    async def execute(remote, db, payload, **kwargs):
        rid = str(payload.request_id)
        calls.append(rid)
        db.begin_reliability_search(rid, {})
        db.checkpoint_reliability_search(
            rid, "COMMAND_CONFIRMED", {"job_id": "job-fixture", "session_id": "session-fixture"}
        )
        db.finish_reliability_search(
            rid,
            {
                "status": "EXPERIMENTAL",
                "candidates": [
                    {
                        "candidate_id": "B0-test",
                        "control": "B0",
                        "job_id": "job-fixture",
                        "assessment": {"status": "FEASIBLE_OBSERVED", "objective": 1},
                        "native": None,
                    }
                ],
            },
        )

    monkeypatch.setattr(api, "run_portfolio", execute)
    with TestClient(app) as client:
        response = client.post(
            "/api/research/v1/portfolio-jobs", json={"start": "2025-01-01T00:00:00Z"}
        )
        assert response.status_code == 202
        rid = response.json()["request_id"]
        progress = client.get("/api/research/v1/portfolio-jobs/" + rid)
        assert progress.json()["result_available"]
        assert (
            next(e for e in progress.json()["events"] if e["stage"] == "COMMAND_CONFIRMED")["data"][
                "job_id"
            ]
            == "job-fixture"
        )
        assert (
            client.post(
                "/api/research/v1/portfolio-jobs",
                json={"request_id": rid, "start": "2025-01-01T00:00:00Z"},
            ).status_code
            == 409
        )
        assert calls == [rid]
        url = "/api/research/v1/portfolios/" + rid + "/export"
        assert client.get(url).json()["status"] == "EXPERIMENTAL"
        csv = client.get(url + "?format=csv")
        assert csv.status_code == 200 and "J_dimensionless" in csv.text and "B0-test" in csv.text
        assert client.get(url + "?format=not-a-format").status_code == 422
        assert client.get("/api/research/v1/portfolios/no-such-run/export").status_code == 404


@pytest.mark.asyncio
async def test_auth_redirect_does_not_send_password_to_next_host():
    calls = []

    def handler(request):
        calls.append(request.url.host)
        return httpx.Response(307, headers={"Location": "https://other.example/auth/token"})

    client = httpx.AsyncClient(
        base_url=ORIGIN, transport=httpx.MockTransport(handler), follow_redirects=True
    )
    remote = RemoteOpenDSS(
        {"base_url": ORIGIN, "username": "fixture", "password": "not-a-real-secret"}, client
    )
    try:
        with pytest.raises(UpstreamError) as exc:
            await remote.request("GET", "/models")
        assert exc.value.code == "AUTH_ERROR" and calls == ["authorized.cloudfront.net"]
        assert "not-a-real-secret" not in str(exc.value)
    finally:
        await remote.aclose()


def test_cloud_provenance_and_reliability_remain_in_rdf(tmp_path):
    from rdflib import Literal, URIRef

    from backend.app.services.research_portfolio import K, persist_portfolio

    db = Store(tmp_path / "provenance.sqlite")
    result = {
        "request_id": "run-fixture",
        "session_id": "native-session",
        "model_fingerprint": "model-fixture",
        "source": {"mode": "AWS_CLOUDFRONT", "public_origin": ORIGIN},
        "candidates": [
            {
                "candidate_id": "B0-test",
                "job_id": "job-fixture",
                "assessment": {"status": "FEASIBLE_OBSERVED", "objective": 4.5},
                "native": {
                    "reliability": {
                        "zone": {
                            "saidi_hours_per_customer_year": 0.48,
                            "saifi_interruptions_per_customer_year": 0.15,
                        }
                    }
                },
                "knowledge_uris": [],
                "steps": [],
            }
        ],
    }
    persist_portfolio(db, result)
    graph = Store(db.path).dataset().graph(URIRef("urn:derms:research:run-fixture:B0-test"))
    run = URIRef("urn:derms:research:run-fixture")
    candidate = URIRef("urn:derms:research:run-fixture:B0-test:decision")
    assert (run, K.originMode, Literal("AWS_CLOUDFRONT")) in graph
    assert (run, K.publicOrigin, URIRef(ORIGIN)) in graph
    assert (candidate, K.operationalObjective, Literal(4.5)) in graph
    assert any(graph.triples((candidate, K.saidiAnnual, None)))


@pytest.mark.parametrize("fault", ["count", "fingerprint", "timestamp"])
def test_incomplete_native_evidence_cannot_be_selected(fault):
    from backend.app.contracts.research import PortfolioRequest
    from backend.app.services.research_portfolio import assess_portfolio

    request = PortfolioRequest(start="2025-01-01T00:00:00Z", hours=1, step_minutes=30)
    steps = [
        {
            "step": 1,
            "interval_start_utc": "2025-01-01T00:00:00Z",
            "interval_end_utc": "2025-01-01T00:30:00Z",
        },
        {
            "step": 2,
            "interval_start_utc": "2025-01-01T00:30:00Z",
            "interval_end_utc": "2025-01-01T01:00:00Z",
        },
    ]
    job = {"status": "COMPLETED", "result": {"model_fingerprint": "expected"}}
    if fault == "count":
        steps.pop()
    elif fault == "fingerprint":
        job["result"]["model_fingerprint"] = "different"
    else:
        steps[0]["interval_end_utc"] = "2025-01-01T00:31:00Z"
    result = assess_portfolio(
        job, steps, {"model_fingerprint": "expected"}, request, set(), {}, "B0"
    )
    assert result["status"] == "INCOMPLETE" and "objective" not in result


@pytest.mark.asyncio
async def test_unverified_deployment_blocks_before_any_network(monkeypatch):
    from backend.app.integrations import research_cloud

    monkeypatch.setattr(
        research_cloud,
        "research_destination",
        lambda r: {"mode": "AWS_CLOUDFRONT", "public_origin": ORIGIN},
    )
    with pytest.raises(UpstreamError) as exc:
        await research_cloud.cloud_contract(object(), "research_ieee13")
    assert exc.value.code == "DEPLOYMENT_UNVERIFIED"


@pytest.mark.asyncio
async def test_fresh_deployment_still_requires_actual_research_routes(monkeypatch):
    from backend.app.integrations import research_cloud

    monkeypatch.setattr(
        research_cloud,
        "research_destination",
        lambda r: {
            "mode": "AWS_CLOUDFRONT",
            "public_origin": ORIGIN,
            "ecs_images": [{"proof": "MOCK"}],
        },
    )

    class Remote:
        async def checked(self, *args):
            return {"paths": {}}

    with pytest.raises(UpstreamError) as exc:
        await research_cloud.cloud_contract(Remote(), "research_ieee13")
    assert exc.value.code == "CONTRACT_INCOMPATIBLE"
