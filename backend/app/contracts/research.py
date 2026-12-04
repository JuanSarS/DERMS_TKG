from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.services.reliability_objective import OPERATIONAL_UNITS


class ResourceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    element: str
    start: datetime
    end: datetime
    available: bool = True
    max_kw: float | None = Field(default=None, ge=0)
    min_soc_kwh: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def calendar(self):
        if self.start.utcoffset() is None or self.end.utcoffset() is None or self.start >= self.end:
            raise ValueError("A timezone-aware event interval is required")
        return self


class PortfolioRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    request_id: UUID = Field(default_factory=uuid4)
    case: str = "research_ieee13"
    session_id: UUID | None = None
    start: datetime
    hours: int = Field(default=24, ge=1, le=168)
    step_minutes: int = Field(default=30, ge=1, le=60)
    load_multiplier: float = Field(default=0.60, gt=0, le=5)
    voltage_min_pu: float = Field(default=0.95, gt=0)
    voltage_max_pu: float = Field(default=1.06, lt=1.5)
    critical_asset: str = "Transformer.xfm1"
    criticality: float = Field(default=10, gt=0, le=1000)
    events: list[ResourceEvent] = Field(default_factory=list, max_length=608)
    static_unavailable: list[str] = Field(default_factory=list)
    controls: list[Literal["B0", "B1", "B2"]] = Field(
        default_factory=lambda: ["B0", "B1", "B2"], min_length=1, max_length=3
    )
    include_rejected: bool = True
    timeout_seconds: float = Field(default=180, ge=1, le=3600)
    references: dict[str, float] = Field(
        default_factory=lambda: {
            "utilization": 24,
            "overload": 1,
            "voltage": 1,
            "throughput": 1000,
            "losses": 1000,
            "cost": 1000,
        }
    )
    weights: dict[str, float] = Field(
        default_factory=lambda: {
            "utilization": 1,
            "overload": 100,
            "voltage": 100,
            "throughput": 0.01,
            "losses": 0.01,
            "cost": 0,
        }
    )

    @model_validator(mode="after")
    def valid(self):
        from backend.app.services.reliability_objective import reliability_objective

        reliability_objective(dict.fromkeys(OPERATIONAL_UNITS, 0), self.references, self.weights)
        if (
            self.start.utcoffset() is None
            or (self.hours * 60) % self.step_minutes
            or self.voltage_min_pu >= self.voltage_max_pu
        ):
            raise ValueError("Invalid timestamp, resolution or voltage limits")
        if len(set(self.controls)) != len(self.controls):
            raise ValueError("Duplicate comparison control")
        return self
