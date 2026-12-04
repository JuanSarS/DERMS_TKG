from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel

from backend.app.api.dependencies import require_mutation, services
from backend.app.contracts.research import PortfolioRequest
from backend.app.integrations.reliability_motor import ReliabilityMotor
from backend.app.services.research_portfolio import run_portfolio

router = APIRouter()


@router.post("/research/v1/portfolios", dependencies=[Depends(require_mutation)])
async def create_portfolio(payload: PortfolioRequest, s=Depends(services)):
    try:
        return await run_portfolio(s.remote, s.store, payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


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
    motor = ReliabilityMotor(s.remote)
    session = (await s.remote.create(payload.case))["session_id"]
    try:
        return await motor.call("GET", f"/simulations/{session}/research/v1/model/preflight")
    finally:
        await motor.call("DELETE", f"/simulations/{session}")


@router.post("/research/v1/import-model", dependencies=[Depends(require_mutation)])
async def import_model(request: Request, s=Depends(services)):
    ReliabilityMotor(s.remote)  # enforce the local-only research destination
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
