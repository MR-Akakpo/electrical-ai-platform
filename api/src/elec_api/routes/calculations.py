from elec_engine.calculations import SystemType, design_current, voltage_drop
from elec_engine.calculations.fault_protection import (
    Curve,
    tn_max_length,
    trip_current_iec_60898,
    trip_current_iec_60947,
)
from elec_engine.calculations.selectivity import Breaker, BreakerStandard, check_selectivity
from elec_engine.core import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.cable_sizing import Installation, ProtectiveDevice, select_section
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max
from elec_engine.standards.iec.voltage_drop import check_voltage_drop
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


class IecSectionIn(BaseModel):
    rated_current_a: float = Field(gt=0)
    method: str
    conductor_material: str
    insulation: str
    loaded_conductors: int
    ambient_temperature_c: float = 30
    ground_temperature_c: float = 20
    soil_thermal_resistivity_k_m_per_w: float = 2.5
    circuits_in_group: int = Field(default=1, ge=1)
    grouping_arrangement: str | None = None
    single_core_arrangement: str | None = None
    device: ProtectiveDevice = ProtectiveDevice.CIRCUIT_BREAKER


class IecSectionOut(BaseModel):
    cross_section_mm2: float
    capacity: TracedOut
    factors: list[TracedOut]


@router.post("/iec/cable-section")
def post_iec_cable_section(body: IecSectionIn) -> IecSectionOut:
    choice = select_section(
        body.rated_current_a,
        Installation(**body.model_dump(exclude={"rated_current_a", "device"})),
        body.device,
    )
    return IecSectionOut(
        cross_section_mm2=choice.cross_section_mm2,
        capacity=TracedOut.of(choice.capacity),
        factors=[TracedOut.of(f) for f in choice.factors],
    )


class IecVoltageDropIn(BaseModel):
    current_a: float = Field(ge=0)
    length_m: float = Field(ge=0)
    nominal_voltage_v: float = Field(gt=0)
    system: SystemType
    conductor_material: str
    cross_section_mm2: float = Field(gt=0)
    power_factor: float = Field(gt=0, le=1)
    installation_type: str
    use: str


class IecVoltageDropOut(BaseModel):
    volts: TracedOut
    percent: TracedOut
    limit: TracedOut
    compliant: bool


@router.post("/iec/voltage-drop")
def post_iec_voltage_drop(body: IecVoltageDropIn) -> IecVoltageDropOut:
    check = check_voltage_drop(**body.model_dump())
    return IecVoltageDropOut(
        volts=TracedOut.of(check.drop.volts),
        percent=TracedOut.of(check.drop.percent),
        limit=TracedOut.of(check.limit),
        compliant=check.compliant,
    )


class CableIn(BaseModel):
    resistance_ohm_per_km: float = Field(gt=0)
    reactance_ohm_per_km: float = Field(ge=0)
    length_m: float = Field(ge=0)
    parallel: int = Field(default=1, ge=1)


class IecShortCircuitIn(BaseModel):
    feeder_voltage_v: float = Field(gt=0)
    feeder_sc_current_a: float = Field(gt=0)
    transformer_power_va: float = Field(gt=0)
    transformer_lv_voltage_v: float = Field(gt=0)
    transformer_ukr_percent: float = Field(gt=0)
    transformer_losses_w: float = Field(ge=0)
    nominal_voltage_v: float = Field(gt=0)
    cables: list[CableIn] = []
    lv_tolerance_percent: int = 10
    feeder_r_over_x: float = Field(default=0.1, ge=0)


class IecShortCircuitOut(BaseModel):
    ik3: TracedOut
    ip: TracedOut
    kappa: float
    impedance_mohm: tuple[float, float]
    voltage_factors: list[TracedOut]


@router.post("/iec/short-circuit")
def post_iec_short_circuit(body: IecShortCircuitIn) -> IecShortCircuitOut:
    data = body.model_dump(exclude={"cables"})
    result, used = lv_three_phase_max(
        **data, cables=tuple(Cable(**c.model_dump()) for c in body.cables)
    )
    return IecShortCircuitOut(
        ik3=TracedOut.of(result.ik3),
        ip=TracedOut.of(result.ip),
        kappa=result.kappa,
        impedance_mohm=(result.impedance_ohm.real * 1000, result.impedance_ohm.imag * 1000),
        voltage_factors=[TracedOut.of(c) for c in used],
    )


class TnMaxLengthIn(BaseModel):
    phase_section_mm2: float = Field(gt=0)
    pe_section_mm2: float = Field(gt=0)
    conductor_material: str = "copper"
    u0_v: float = Field(default=230, gt=0)
    parallel_phase_conductors: int = Field(default=1, ge=1)
    curve: Curve | None = None
    rated_current_a: float | None = Field(default=None, gt=0)
    magnetic_setting_a: float | None = Field(default=None, gt=0)


@router.post("/tn-max-length")
def post_tn_max_length(body: TnMaxLengthIn) -> TracedOut:
    if body.curve is not None and body.rated_current_a is not None:
        ia = trip_current_iec_60898(body.curve, body.rated_current_a)
    elif body.magnetic_setting_a is not None:
        ia = trip_current_iec_60947(body.magnetic_setting_a)
    else:
        raise InvalidInputError("Give a curve and rated current, or a magnetic setting")
    return TracedOut.of(
        tn_max_length(
            body.phase_section_mm2,
            body.pe_section_mm2,
            ia,
            body.conductor_material,
            body.u0_v,
            body.parallel_phase_conductors,
        )
    )


class BreakerIn(BaseModel):
    ir_a: float = Field(gt=0)
    standard: BreakerStandard = BreakerStandard.IEC_60947_2
    curve: str | None = None
    instantaneous_a: float | None = None
    short_time_a: float | None = None
    short_time_delay_s: float | None = None
    instantaneous_tolerance: float = 0.20
    short_time_tolerance: float = 0.20
    icw_a: float | None = None


class SelectivityIn(BaseModel):
    upstream: BreakerIn
    downstream: BreakerIn
    max_fault_current_a: float = Field(gt=0)
    tested_limit_a: float | None = Field(default=None, gt=0)


class SelectivityOut(BaseModel):
    method: str
    limit: TracedOut
    total: bool
    overload_ratio: float
    notes: list[str]


@router.post("/selectivity")
def post_selectivity(body: SelectivityIn) -> SelectivityOut:
    result = check_selectivity(
        Breaker(**body.upstream.model_dump()),
        Breaker(**body.downstream.model_dump()),
        body.max_fault_current_a,
        body.tested_limit_a,
    )
    return SelectivityOut(
        method=result.method,
        limit=TracedOut.of(result.limit),
        total=result.total,
        overload_ratio=result.overload_ratio,
        notes=list(result.notes),
    )
