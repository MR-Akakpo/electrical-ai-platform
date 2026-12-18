from elec_engine.calculations import SystemType, design_current, voltage_drop
from elec_engine.core import Traced
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/calculations", tags=["calculations"])


class SourceOut(BaseModel):
    document: str
    edition: str
    locator: str
    note: str


class TracedOut(BaseModel):
    value: float
    unit: str
    formula: str
    inputs: dict[str, str]
    sources: list[SourceOut]

    @classmethod
    def of(cls, traced: Traced[float]) -> "TracedOut":
        return cls(
            value=traced.value,
            unit=traced.unit,
            formula=traced.formula,
            inputs=dict(traced.inputs),
            sources=[
                SourceOut(document=s.document, edition=s.edition, locator=s.locator, note=s.note)
                for s in traced.sources
            ],
        )


class DesignCurrentIn(BaseModel):
    active_power_w: float = Field(gt=0)
    voltage_v: float = Field(gt=0)
    system: SystemType
    power_factor: float | None = Field(default=None, gt=0, le=1)


@router.post("/design-current")
def post_design_current(body: DesignCurrentIn) -> TracedOut:
    return TracedOut.of(
        design_current(body.active_power_w, body.voltage_v, body.system, body.power_factor)
    )


class VoltageDropIn(BaseModel):
    current_a: float = Field(ge=0)
    length_m: float = Field(ge=0)
    nominal_voltage_v: float = Field(gt=0)
    system: SystemType
    resistance_ohm_per_km: float = Field(gt=0)
    reactance_ohm_per_km: float = Field(default=0.0, ge=0)
    power_factor: float | None = Field(default=None, gt=0, le=1)


class VoltageDropOut(BaseModel):
    volts: TracedOut
    percent: TracedOut


@router.post("/voltage-drop")
def post_voltage_drop(body: VoltageDropIn) -> VoltageDropOut:
    drop = voltage_drop(
        body.current_a,
        body.length_m,
        body.nominal_voltage_v,
        body.system,
        body.resistance_ohm_per_km,
        body.reactance_ohm_per_km,
        body.power_factor,
    )
    return VoltageDropOut(volts=TracedOut.of(drop.volts), percent=TracedOut.of(drop.percent))
