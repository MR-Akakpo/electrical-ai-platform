"""Guided sizing, for users who are not electrical designers: one circuit from a
single figure of its load, and a stand-alone solar system from its appliances."""

from typing import Annotated, Literal

from elec_engine.calculations.off_grid import Appliance, DcCable, PanelSheet, size_off_grid
from elec_engine.calculations.sunshine import find_cities, sunshine
from elec_engine.core import Source
from elec_engine.reports.guided import (
    GuidedRequest,
    Known,
    Message,
    Needs,
    Option,
    Origin,
    Place,
    Receiver,
    size_circuit,
)
from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from elec_api.routes.calculations import Material, SourceOut, TracedOut

router = APIRouter(prefix="/guided", tags=["guided"])


def _sources(sources: tuple[Source, ...]) -> list[SourceOut]:
    return [
        SourceOut(document=s.document, edition=s.edition, locator=s.locator, note=s.note)
        for s in sources
    ]


class MessageOut(BaseModel):
    key: str
    params: dict[str, str]
    sources: list[SourceOut]

    @classmethod
    def of(cls, message: Message) -> "MessageOut":
        return cls(key=message.key, params=dict(message.params), sources=_sources(message.sources))


class GuidedCircuitIn(BaseModel):
    known: Known
    value: float = Field(gt=0, le=1e8, allow_inf_nan=False)  # A, VA or W
    phases: Literal[1, 3]
    voltage_v: float = Field(gt=0, le=1000)
    length_m: float = Field(gt=0, le=10_000)
    receiver: Receiver = Receiver.OTHER
    power_factor: float | None = Field(default=None, gt=0, le=1)
    efficiency: float | None = Field(default=None, gt=0, le=1)
    place: Place = Place.UNKNOWN
    circuits_together: int = Field(default=1, ge=1, le=20)
    ambient_temperature_c: float = 30
    conductor_material: Material = "copper"
    insulation: Literal["PVC", "XLPE"] = "PVC"
    supply: Literal["public", "private"] = "public"
    earthing: Literal["TT", "TN", "unknown"] = "unknown"
    upstream_drop_percent: float = Field(default=0, ge=0, lt=100)
    dwelling: bool = False
    origin: Origin = Origin.UNKNOWN
    short_circuit_ka: float | None = Field(default=None, gt=0, le=200)
    transformer_kva: float | None = Field(default=None, gt=0, le=10_000)
    incoming_length_m: float | None = Field(default=None, gt=0, le=10_000)
    incoming_section_mm2: float | None = Field(default=None, gt=0)
    incoming_material: Material = "copper"
    breaker_capacity_ka: float | None = Field(default=None, gt=0, le=200)


class OptionOut(BaseModel):
    section_mm2: float
    capacity_a: float
    drop_percent: float
    losses_w: float
    max_length_m: float
    compliant: bool
    failures: list[str]

    @classmethod
    def of(cls, o: Option) -> "OptionOut":
        return cls(
            section_mm2=o.section_mm2,
            capacity_a=o.capacity_a,
            drop_percent=o.drop_percent,
            losses_w=o.losses_w,
            max_length_m=o.max_length_m,
            compliant=o.compliant,
            failures=list(o.failures),
        )


class GuidedCheckOut(BaseModel):
    key: str
    value: float
    limit: float
    compliant: bool


class GuidedCircuitResult(BaseModel):
    compliant: bool
    current: TracedOut
    device_kind: str
    rating_a: float
    curve: str | None
    magnetic_setting_a: float | None
    section_mm2: float
    pe_mm2: float
    method: str
    capacity: TracedOut
    drop: TracedOut
    drop_total_percent: float
    drop_limit: TracedOut
    max_length_m: float
    short_circuit: TracedOut | None
    breaking_capacity_ka: float | None
    options: list[OptionOut]
    checks: list[GuidedCheckOut]
    assumptions: list[MessageOut]
    reasons: list[MessageOut]
    advice: list[MessageOut]
    unchecked: list[str]
    sources: list[SourceOut]


class GuidedCircuitOut(BaseModel):
    """Either a result, or the figure the user must give for one."""

    needs: MessageOut | None = None
    result: GuidedCircuitResult | None = None


@router.post("/circuit")
def post_guided_circuit(body: GuidedCircuitIn) -> GuidedCircuitOut:
    r = size_circuit(GuidedRequest(**body.model_dump()))
    if isinstance(r, Needs):
        return GuidedCircuitOut(needs=MessageOut(key=r.key, params=dict(r.params), sources=[]))
    return GuidedCircuitOut(
        result=GuidedCircuitResult(
            compliant=r.compliant,
            current=TracedOut.of(r.current),
            device_kind=r.device_kind,
            rating_a=r.rating_a,
            curve=r.curve,
            magnetic_setting_a=r.magnetic_setting_a,
            section_mm2=r.section_mm2,
            pe_mm2=r.pe_mm2,
            method=r.method,
            capacity=TracedOut.of(r.capacity),
            drop=TracedOut.of(r.drop),
            drop_total_percent=r.drop_total_percent,
            drop_limit=TracedOut.of(r.drop_limit),
            max_length_m=r.max_length_m,
            short_circuit=TracedOut.of(r.short_circuit) if r.short_circuit else None,
            breaking_capacity_ka=r.breaking_capacity_ka,
            options=[OptionOut.of(o) for o in r.options],
            checks=[
                GuidedCheckOut(key=key, value=value, limit=limit, compliant=ok)
                for key, value, limit, ok in r.checks
            ],
            assumptions=[MessageOut.of(m) for m in r.assumptions],
            reasons=[MessageOut.of(m) for m in r.reasons],
            advice=[MessageOut.of(m) for m in r.advice],
            unchecked=list(r.unchecked),
            sources=_sources(r.sources),
        )
    )


class ApplianceIn(BaseModel):
    name: str = Field(default="", max_length=80)
    power_w: float = Field(gt=0, le=1e6)
    quantity: int = Field(default=1, ge=1, le=1000)
    hours_per_day: float = Field(gt=0, le=24)
    motor: bool = False


class PanelSheetIn(BaseModel):
    voc_v: float = Field(gt=0)
    vmp_v: float = Field(gt=0)
    isc_a: float = Field(gt=0)
    voc_coefficient_per_k: float = Field(ge=-0.01, le=0)
    minimum_cell_temperature_c: float = Field(ge=-60, le=25)
    controller_max_voltage_v: float = Field(gt=0, le=1500)
    cable_length_m: float = Field(gt=0, le=1000)


class OffGridIn(BaseModel):
    appliances: list[ApplianceIn] = Field(min_length=1, max_length=200)
    peak_sun_hours: float = Field(ge=0.5, le=9)
    autonomy_days: float = Field(default=3, ge=0.5, le=20)
    battery: Literal["lead_acid", "lithium"]
    panel_w: float = Field(gt=0, le=2000)
    ambient_temperature_c: float = 35
    power_coefficient_per_k: float = Field(default=-0.0039, ge=-0.01, le=0)
    system_voltage_v: Literal[12, 24, 48] | None = None
    battery_cable_length_m: float = Field(default=2, gt=0, le=100)
    sheet: PanelSheetIn | None = None


class DcCableOut(BaseModel):
    current_a: float
    fuse_a: float | None
    section_mm2: float
    drop_percent: float

    @classmethod
    def of(cls, c: DcCable | None) -> "DcCableOut | None":
        if c is None:
            return None
        return cls(
            current_a=c.current_a,
            fuse_a=c.fuse_a,
            section_mm2=c.section_mm2,
            drop_percent=c.drop_percent,
        )


class PanelLayoutOut(BaseModel):
    in_series: int
    in_parallel: int
    max_voltage_v: float
    cable: DcCableOut | None
    voltage_ok: bool


class OffGridOut(BaseModel):
    daily_energy_wh: TracedOut
    battery_energy_wh: TracedOut
    system_voltage_v: int
    battery_ah: TracedOut
    battery_kwh: float
    depth_of_discharge: float
    array_w: TracedOut
    panels: int
    installed_w: float
    inverter_va: TracedOut
    surge_va: float
    controller_a: TracedOut
    battery_cable: DcCableOut | None
    layout: PanelLayoutOut | None
    sources: list[SourceOut]


@router.post("/off-grid")
def post_off_grid(body: OffGridIn) -> OffGridOut:
    s = size_off_grid(
        appliances=[Appliance(**a.model_dump()) for a in body.appliances],
        sheet=PanelSheet(**body.sheet.model_dump()) if body.sheet else None,
        **body.model_dump(exclude={"appliances", "sheet"}),
    )
    layout = None
    if s.layout is not None:
        layout = PanelLayoutOut(
            in_series=s.layout.in_series,
            in_parallel=s.layout.in_parallel,
            max_voltage_v=s.layout.max_voltage_v,
            cable=DcCableOut.of(s.layout.cable),
            voltage_ok=s.layout.voltage_ok,
        )
    return OffGridOut(
        daily_energy_wh=TracedOut.of(s.daily_energy_wh),
        battery_energy_wh=TracedOut.of(s.battery_energy_wh),
        system_voltage_v=s.system_voltage_v,
        battery_ah=TracedOut.of(s.battery_ah),
        battery_kwh=s.battery_kwh,
        depth_of_discharge=s.depth_of_discharge,
        array_w=TracedOut.of(s.array_w),
        panels=s.panels,
        installed_w=s.installed_w,
        inverter_va=TracedOut.of(s.inverter_va),
        surge_va=s.surge_va,
        controller_a=TracedOut.of(s.controller_a),
        battery_cable=DcCableOut.of(s.battery_cable),
        layout=layout,
        sources=_sources(s.sources),
    )


class SunshineOut(BaseModel):
    names: list[str]  # one for all, or French, English, Spanish and maybe the local one
    country: str
    latitude: float
    longitude: float
    tilt_deg: int
    monthly: list[float]
    worst_month: int
    peak_sun_hours: float
    sources: list[SourceOut]


@router.get("/sunshine")
def get_sunshine(q: Annotated[str, Query(max_length=80)]) -> list[SunshineOut]:
    """Towns whose name matches, with the peak sun hours of their worst month."""
    return [
        SunshineOut(
            names=list(s.city.names),
            country=s.city.country,
            latitude=s.city.latitude,
            longitude=s.city.longitude,
            tilt_deg=s.tilt_deg,
            monthly=list(s.monthly),
            worst_month=s.worst_month,
            peak_sun_hours=s.peak_sun_hours,
            sources=_sources(s.sources),
        )
        for s in map(sunshine, find_cities(q))
    ]
