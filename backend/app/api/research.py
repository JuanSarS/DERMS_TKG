import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel

from backend.app.api.dependencies import require_mutation, services
from backend.app.contracts.research import PortfolioRequest
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.integrations.research_cloud import cloud_contract
from backend.app.services.research_portfolio import run_portfolio

router = APIRouter()


def authorized_motor(remote):
    try:
        return ReliabilityMotor(remote)
    except ValueError as exc:
        raise HTTPException(
            403, "BLOCKED_REMOTE_DESTINATION: enable exact HTTPS origin in server configuration"
        ) from exc


@router.post("/research/v1/portfolios", dependencies=[Depends(require_mutation)])
async def create_portfolio(payload: PortfolioRequest, s=Depends(services)):
    authorized_motor(s.remote)
    if getattr(s, "direct_research_running", False) or any(
        not t.done() for t in getattr(s, "research_tasks", {}).values()
    ):
        raise HTTPException(409, "A portfolio is active; consult its ID")
    s.direct_research_running = True
    try:
        return await run_portfolio(s.remote, s.store, payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        s.direct_research_running = False


@router.get("/research/v1/portfolios/{run_id}")
def read_portfolio(run_id: str, s=Depends(services)):
    row = s.store.get_reliability_search(run_id)
    if row is None:
        raise HTTPException(404, "Portfolio not found")
    return row


class CaseRequest(BaseModel):
    case: str


@router.get("/research/v1/cases")
async def cases(s=Depends(services)):
    return await s.remote.models()


@router.post("/research/v1/preflight", dependencies=[Depends(require_mutation)])
async def inspect_case(payload: CaseRequest, s=Depends(services)):
    motor = authorized_motor(s.remote)
    await cloud_contract(s.remote, payload.case)
    session = (await s.remote.create(payload.case))["session_id"]
    try:
        return await motor.call("GET", f"/simulations/{session}/research/v1/model/preflight")
    finally:
        await motor.call("DELETE", f"/simulations/{session}")


@router.post("/research/v1/import-model", dependencies=[Depends(require_mutation)])
async def import_model(request: Request, s=Depends(services)):
    authorized_motor(s.remote)  # same server-side origin policy as preflight and portfolios
    kind = request.headers.get("content-type", "")
    if not kind.startswith("multipart/form-data;"):
        raise HTTPException(415, "Multipart model ZIP required")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 26 * 1024 * 1024:
            raise HTTPException(413, "Model upload exceeds local limit")
    if (await s.remote.health())["state"] != "HEALTHY":
        raise HTTPException(503, "Motor unavailable")
    response = await s.remote.client.post(
        "/models/upload",
        content=bytes(body),
        headers={"Content-Type": kind, "Authorization": "Bearer " + await s.remote._get_token()},
    )
    if not response.is_success:
        raise HTTPException(
            response.status_code, "Motor rejected model: permissions or archive validation"
        )
    return response.json()


@router.post("/research/v1/portfolios/{run_id}/explain")
async def explain_portfolio(
    run_id: str,
    question: str = Query(default="Describe verified claims with citations", max_length=500),
    candidate_id: str | None = None,
    asset_id: str | None = None,
    start: str | None = None,
    end: str | None = None,
    s=Depends(services),
):
    from backend.app.integrations.ollama_http import Ollama
    from backend.app.services.research_rag import retrieve

    try:
        evidence = retrieve(s.store, run_id, candidate_id, asset_id, start, end)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return {
        "evidence": evidence,
        "explanation": await Ollama().explain(evidence, question),
    }


@router.get("/research/v1/portfolios/{run_id}/evidence")
def portfolio_evidence(
    run_id: str,
    candidate_id: str | None = None,
    asset_id: str | None = None,
    start: str | None = None,
    end: str | None = None,
    s=Depends(services),
):
    from backend.app.services.research_rag import retrieve

    try:
        return retrieve(s.store, run_id, candidate_id, asset_id, start, end)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/research/v1/connection")
def research_connection(s=Depends(services)):
    try:
        source = ReliabilityMotor(s.remote).source
        return {
            **source,
            "state": "CONFIGURED",
            "poll_seconds": float(
                s.remote.config.get(
                    "research_poll_seconds", 3 if source["mode"] == "AWS_CLOUDFRONT" else 0.3
                )
            ),
        }
    except ValueError:
        return {"state": "BLOCKED_REMOTE_DESTINATION", "mode": "DISABLED"}


@router.post(
    "/research/v1/portfolio-jobs", status_code=202, dependencies=[Depends(require_mutation)]
)
async def queue_portfolio(payload: PortfolioRequest, s=Depends(services)):
    try:
        ReliabilityMotor(s.remote)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    rid = str(payload.request_id)
    tasks = getattr(s, "research_tasks", None)
    if tasks is None:
        tasks = s.research_tasks = {}
    if rid in tasks or s.store.get_reliability_search(rid):
        raise HTTPException(409, "Existing request_id: consult persisted state; do not recreate")
    if getattr(s, "direct_research_running", False) or any(not t.done() for t in tasks.values()):
        raise HTTPException(409, "One portfolio is already active; candidates run sequentially")

    if not s.store.begin_reliability_search(rid, payload.model_dump(mode="json")):
        raise HTTPException(409, "Existing persisted request_id")
    s.store.checkpoint_reliability_search(
        rid, "QUEUED", {"source": ReliabilityMotor(s.remote).source}
    )

    async def execute():
        try:
            await run_portfolio(s.remote, s.store, payload, registered=True)
        except Exception:
            # run_portfolio journals known native IDs and uncertainty; no automatic retry.
            pass

    tasks[rid] = asyncio.create_task(execute())
    return {"request_id": rid, "status": "QUEUED"}


@router.get("/research/v1/portfolio-jobs/{run_id}")
def portfolio_progress(run_id: str, s=Depends(services)):
    row = s.store.get_reliability_search(run_id)
    if row is None:
        if run_id in getattr(s, "research_tasks", {}):
            return {"request_id": run_id, "status": "QUEUED", "events": []}
        raise HTTPException(404, "Unknown request_id")
    events = row["events"]
    return {
        "request_id": run_id,
        "status": row["status"],
        "events": [
            {
                "stage": e["stage"],
                "recorded_at": e["recorded_at"],
                "data": {
                    k: v
                    for k, v in e["data"].items()
                    if k
                    in {
                        "session_id",
                        "job_id",
                        "candidate_id",
                        "source",
                        "spec_sha256",
                        "status",
                        "completed_steps",
                    }
                },
            }
            for e in events
        ],
        "result_available": row["result"] is not None,
    }


@router.get("/research/v1/portfolios/{run_id}/export")
def export_portfolio(
    run_id: str, format: str = Query(default="json", pattern="^(json|csv)$"), s=Depends(services)
):
    import csv
    import io

    from fastapi.responses import JSONResponse, Response

    row = s.store.get_reliability_search(run_id)
    if row is None:
        raise HTTPException(404, "Portfolio not found")
    if row["result"] is None:
        raise HTTPException(409, "No terminal persisted result; consult progress")
    result = row["result"]
    if format == "json":
        return JSONResponse(
            result, headers={"Content-Disposition": 'attachment; filename="portfolio.json"'}
        )
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "candidate_id",
            "control",
            "job_id",
            "status",
            "J_dimensionless",
            "SAIDI_h_customer_year",
            "SAIFI_interruptions_customer_year",
        ]
    )
    for candidate in result.get("candidates", []):
        zone = ((candidate.get("native") or {}).get("reliability") or {}).get("zone") or {}
        writer.writerow(
            [
                candidate["candidate_id"],
                candidate["control"],
                candidate["job_id"],
                candidate["assessment"]["status"],
                candidate["assessment"].get("objective"),
                zone.get("saidi_hours_per_customer_year"),
                zone.get("saifi_interruptions_per_customer_year"),
            ]
        )
    return Response(
        buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="portfolio.csv"'},
    )


@router.get("/research/v1/native-jobs/{session_id}/{job_id}")
async def inspect_existing_native_job(session_id: UUID, job_id: UUID, s=Depends(services)):
    motor = authorized_motor(s.remote)
    return {
        "source": motor.source,
        "job": await motor.call(
            "GET", f"/simulations/{session_id}/research/v1/scenario-status/{job_id}"
        ),
    }
