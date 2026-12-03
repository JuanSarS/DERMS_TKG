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
    reliability_inputs: dict[str, Any]
    stress_asset: str = Field(min_length=1, max_length=200)
    lambda_unit: str
    increment_per_overload_hour: float = Field(ge=0)
    calibration_source: str = Field(min_length=1, max_length=500)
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
