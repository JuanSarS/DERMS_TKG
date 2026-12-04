"""Local-only experimental integration; does not target cloud resources."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from backend.app.api.dependencies import require_mutation, services
from backend.app.services.reliability_runner import run_reliability

router = APIRouter()


class ReliabilityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    session_id: str
    profile: dict[str, Any]
    scenario: dict[str, Any]
    objective: dict[str, Any]
    engine_load_multipliers: list[float] = Field(min_length=1, max_length=48)
    reliability_inputs: dict[str, Any] | None = None
    stress_asset: str = Field(default="", max_length=200)
    lambda_unit: str = "failures/mile/year"
    increment_per_overload_hour: float | None = Field(default=None, ge=0)
    calibration_source: str | None = Field(default=None, max_length=500)
    storage_element: str = Field(min_length=1, max_length=200)
    storage_bus: str = Field(min_length=1, max_length=200)
    readback_tolerance_kw: float = Field(default=0.1, ge=0, le=10)
    operational_events: list[dict[str, Any]] = Field(default_factory=list, max_length=48)


@router.post("/reliability-runs", dependencies=[Depends(require_mutation)])
async def reliability_run(payload: ReliabilityRequest, s=Depends(services)):
    result = await run_reliability(s.remote, payload.model_dump())
    run_id = s.store.save_reliability_result(payload.model_dump(), payload.objective, result)
    result["run_id"] = run_id
    return result


class ReliabilitySearchRequest(ReliabilityRequest):
    request_id: str
    calibration_window_description: str = Field(default="NOT_EVALUATED", max_length=1000)
    references: dict[str, float]
    weights: dict[str, float]
    variants: list[dict[str, float]] = Field(min_length=2, max_length=5)
    cim_mapping: dict[str, str] = Field(default_factory=dict)


@router.post("/reliability-search", dependencies=[Depends(require_mutation)])
async def reliability_search(payload: ReliabilitySearchRequest, s=Depends(services)):
    from uuid import UUID

    from fastapi import HTTPException

    from backend.app.services.reliability_search import search_reliability

    try:
        request_id = str(UUID(payload.request_id))
    except ValueError as exc:
        raise HTTPException(422, "request_id debe ser UUID") from exc
    request = payload.model_dump()
    allowed = {"energy", "peak", "battery", "curtail", "dispatch_scale"}
    if any(not variant or not set(variant).issubset(allowed) or any(value < 0 for value in variant.values())
           for variant in payload.variants):
        raise HTTPException(422, "Variantes MILP inválidas")
    from backend.app.services.reliability_objective import OPERATIONAL_UNITS, reliability_objective
    try:
        reliability_objective(dict.fromkeys(OPERATIONAL_UNITS, 0), payload.references, payload.weights)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if not s.store.begin_reliability_search(request_id, request):
        raise HTTPException(409, "La búsqueda ya existe; consulte su estado antes de cualquier nueva orden.")
    from rdflib import Dataset, URIRef

    from backend.app.services.operational_tkg import operational_asof, resolve_constraints
    try:
        _, operational = resolve_constraints(payload.profile,
            {**payload.scenario, "storage_element": payload.storage_element}, payload.operational_events)
        graph_id = "https://example.org/derms/graph/availability/" + request_id
        knowledge = Dataset()
        for triple in operational:
            knowledge.graph(URIRef(graph_id)).add(triple)
        s.store.migrate_historical_datasets()
        s.store.merge_dataset(knowledge)
        persisted = s.store.dataset().graph(URIRef(graph_id))
        request["resolved_tkg_context"] = [operational_asof(persisted, row["timestamp"]) for row in payload.profile["records"]]
    except (OSError, ValueError, KeyError) as exc:
        s.store.finish_reliability_search(request_id, {"status": "INCOMPLETE", "reason": str(exc)})
        raise HTTPException(422, str(exc)) from exc
    try:
        result = await search_reliability(s.remote, request, payload.references, payload.weights, payload.variants,
            checkpoint=lambda stage, data: s.store.checkpoint_reliability_search(request_id, stage, data))
    except Exception:
        # A command may have reached the worker; do not replay automatically.
        s.store.finish_reliability_search(request_id, {"status": "RECONCILIATION_REQUIRED"})
        raise
    from backend.app.services.cim_import import load_cim
    from backend.app.services.reliability_dataset import build_dataset

    try:
        graphs = {"https://example.org/derms/graph/network/reference": load_cim(),
                  "https://example.org/derms/graph/availability/" + request_id: operational}
        dataset = build_dataset(request_id, result, historical=graphs, cim_mapping=payload.cim_mapping)
        s.store.migrate_historical_datasets()
        s.store.merge_dataset(dataset)
        result["evidence_nquads"] = dataset.serialize(format="nquads")
    except (OSError, ValueError, KeyError) as exc:
        result["rdf_status"] = "INCOMPLETE"
        result["rdf_reason"] = str(exc)
    s.store.finish_reliability_search(request_id, result)
    return {"request_id": request_id, **result}


@router.get("/reliability-search/{request_id}")
def reliability_search_status(request_id: str, s=Depends(services)):
    from fastapi import HTTPException

    result = s.store.get_reliability_search(request_id)
    if result is None:
        raise HTTPException(404, "Búsqueda no encontrada")
    return result


@router.get("/reliability-search/{request_id}/asset-evidence")
def reliability_asset_evidence(request_id: str, asset_id: str, start: str, end: str, s=Depends(services)):
    from datetime import datetime

    from fastapi import HTTPException
    from rdflib import Dataset

    from backend.app.services.reliability_dataset import query_asset_interval

    record = s.store.get_reliability_search(request_id)
    data = (record or {}).get("result") or {}
    if not data.get("evidence_nquads"):
        raise HTTPException(404, "Evidencia RDF no disponible")
    try:
        a, b = (datetime.fromisoformat(value.replace("Z", "+00:00")) for value in (start, end))
        if a.utcoffset() is None or b.utcoffset() is None or a >= b:
            raise ValueError("Intervalo con zona horaria inválido")
        ds = Dataset()
        ds.parse(data=data["evidence_nquads"], format="nquads")
        return {"asset_id": asset_id, "scenario": "derms", "observations": query_asset_interval(ds, asset_id, start, end)}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/reliability-search/{request_id}/explain")
async def explain_reliability_search(request_id: str, s=Depends(services)):
    from fastapi import HTTPException

    from backend.app.integrations.ollama_http import Ollama

    record = s.store.get_reliability_search(request_id)
    if not record or not record.get("result"):
        raise HTTPException(404, "Resultado de búsqueda no disponible")
    result = record["result"]
    candidates = []
    for item in result.get("candidates", []):
        report = item.get("report", {})
        candidates.append({"candidate_id": item["candidate_id"], "assessment": item.get("assessment"),
                           "scenarios": {name: report.get("scenarios", {}).get(name, {"status": "NO_DATA"})
                                         for name in ("baseline", "degraded", "derms", "derms_stress")},
                           "commands": report.get("commands", []), "tkg_context": report.get("tkg_context", [])})
    evidence = {"request_id": request_id, "source_kind": "ASSUMED", "status": result.get("status"),
                "best_candidate_id": result.get("best_candidate_id"), "candidates": candidates,
                "rdf_available": bool(result.get("evidence_nquads")), "selection_scope": "BEST_EVALUATED_NOT_GLOBAL"}
    from backend.app.services.research_rag import sql_claims
    evidence["claims"] = sql_claims(result, request_id)
    answer = await Ollama().explain(evidence, "Explique las decisiones e índices con evidencia y limitaciones.")
    return {"evidence": evidence, "explanation": answer}


@router.get("/reliability-assets/evidence")
def persistent_asset_evidence(asset_id: str, start: str, end: str, s=Depends(services)):
    """Query one asset across preserved runs in the persistent logical dataset."""
    from datetime import datetime

    from fastapi import HTTPException

    from backend.app.services.reliability_dataset import query_asset_interval
    try:
        a, b = (datetime.fromisoformat(v.replace("Z", "+00:00")) for v in (start, end))
        if a.utcoffset() is None or b.utcoffset() is None or a >= b:
            raise ValueError("Intervalo con zona horaria inválido")
        return {"asset_id": asset_id, "observations": query_asset_interval(s.store.dataset(), asset_id, start, end)}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
