import math
from typing import Any, Literal

from elec_engine.calculations import SystemType, design_current, voltage_drop
from elec_engine.calculations.arc_flash import lee_flash_boundary, lee_incident_energy
from elec_engine.calculations.arc_flash_ieee1584 import Electrodes, Enclosure, ieee1584_arc_flash
from elec_engine.calculations.compensation import (
    correction_effect,
    required_reactive_power,
    resonance_order,
)
from elec_engine.calculations.earthing import rod_resistance
from elec_engine.calculations.emergency_lighting import (
    Luminaire,
    en1838_escape_route,
    fr_erp_ambiance,
    nfpa101_egress,
    point_illuminance,
)
from elec_engine.calculations.fault_protection import (
    Curve,
    it_max_length,
    tn_max_length,
    trip_current_iec_60898,
    trip_current_iec_60947,
    tt_max_earth_resistance,
)
from elec_engine.calculations.load_flow import Branch, Bus, BusType, load_flow
from elec_engine.calculations.photovoltaic import max_string_voltage, string_protection
from elec_engine.calculations.power_balance import (
    Group,
    Load,
    balance,
    standard_transformer_rating,
)
from elec_engine.calculations.selectivity import Breaker, BreakerStandard, check_selectivity
from elec_engine.core import Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table
from elec_engine.reports.cable_schedule import cable_schedule
from elec_engine.reports.cable_schedule import to_csv as schedule_csv
from elec_engine.reports.circuit_note import Circuit, circuit_note, to_markdown
from elec_engine.reports.network import Link, analyse
from elec_engine.reports.network import Source as NetworkSource
from elec_engine.standards.bs_7671.earth_fault_loop import max_zs, max_zs_mcb
from elec_engine.standards.bs_7671.voltage_drop import Supply, Use
from elec_engine.standards.bs_7671.voltage_drop import check_voltage_drop as bs_voltage_drop
from elec_engine.standards.iec.cable_sizing import Installation, ProtectiveDevice, select_section
from elec_engine.standards.iec.protective_conductor import (
    adiabatic_pe_section,
    simplified_pe_section,
)
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max
from elec_engine.standards.iec.voltage_drop import check_voltage_drop
from elec_engine.standards.nec.conductor_sizing import Material as NecMaterial
from elec_engine.standards.nec.conductor_sizing import size_conductor
from elec_engine.standards.nf_c_15_100.dwelling import check_dwelling_circuit
from elec_engine.standards.nf_c_15_100.voltage_drop import Supply as NfSupply
from elec_engine.standards.nf_c_15_100.voltage_drop import Use as NfUse
from elec_engine.standards.nf_c_15_100.voltage_drop import check_voltage_drop as nf_voltage_drop
from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/calculations", tags=["calculations"])


Material = Literal["copper", "aluminium"]
IecMethod = Literal["A1", "A2", "B1", "B2", "C", "D1", "D2", "E", "F", "G"]
IecInsulation = Literal["PVC", "XLPE", "EPR"]
SingleCoreArrangement = Literal[
    "touching", "trefoil", "flat touching", "flat spaced horizontally", "flat spaced vertically"
]


def _table_keys(*axes: tuple[str, str]) -> dict[str, Any]:
    """Documents the keys a table accepts as an enum in the OpenAPI schema, so a
    client can offer them; the engine still validates the value itself."""
    keys: list[str] = []
    for table_id, axis_name in axes:
        axis = next(a for a in load_table(table_id).content.axes if a.name == axis_name)
        keys += [str(k) for k in axis.keys if str(k) not in keys]
    return {"enum": keys}


GROUPING_KEYS = _table_keys(
    ("iec_60364_5_52.grouping_in_air", "arrangement"),
    ("iec_60364_5_52.grouping_buried_direct", "spacing"),
    ("iec_60364_5_52.grouping_buried_ducts", "spacing"),
)
SUPPLY_KEYS = _table_keys(("iec_60364_5_52.voltage_drop_limits", "installation_type"))
USE_KEYS = _table_keys(("iec_60364_5_52.voltage_drop_limits", "use"))
DWELLING_KEYS = _table_keys(("nf_c_15_100.dwelling_min_section", "circuit_type"))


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
    method: IecMethod
    conductor_material: Material
    insulation: IecInsulation
    loaded_conductors: int = Field(ge=2, le=3)
    ambient_temperature_c: float = 30
    ground_temperature_c: float = 20
    soil_thermal_resistivity_k_m_per_w: float = 2.5
    circuits_in_group: int = Field(default=1, ge=1)
    grouping_arrangement: str | None = Field(default=None, json_schema_extra=GROUPING_KEYS)
    single_core_arrangement: SingleCoreArrangement | None = None
    third_harmonic_percent: float | None = Field(default=None, ge=0, le=100)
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
    conductor_material: Material
    cross_section_mm2: float = Field(gt=0)
    power_factor: float = Field(gt=0, le=1)
    installation_type: str = Field(json_schema_extra=SUPPLY_KEYS)
    use: str = Field(json_schema_extra=USE_KEYS)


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
    conductor_material: Material = "copper"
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


class PfCorrectionIn(BaseModel):
    active_power_kw: float = Field(gt=0)
    pf_initial: float = Field(gt=0, le=1)
    pf_target: float = Field(gt=0, le=1)
    short_circuit_power_kva: float | None = Field(default=None, gt=0)


class PfCorrectionOut(BaseModel):
    reactive_power: TracedOut
    current_ratio: float
    loss_ratio: float
    resonance_order: TracedOut | None


@router.post("/power-factor-correction")
def post_pf_correction(body: PfCorrectionIn) -> PfCorrectionOut:
    q = required_reactive_power(body.active_power_kw, body.pf_initial, body.pf_target)
    effect = correction_effect(body.active_power_kw, body.pf_initial, body.pf_target)
    h0 = None
    if body.short_circuit_power_kva is not None and q.value > 0:
        h0 = TracedOut.of(resonance_order(body.short_circuit_power_kva, q.value))
    return PfCorrectionOut(
        reactive_power=TracedOut.of(q),
        current_ratio=effect.current_ratio,
        loss_ratio=effect.loss_ratio,
        resonance_order=h0,
    )


class LoadIn(BaseModel):
    name: str
    rated_power_kw: float = Field(ge=0)
    power_factor: float
    efficiency: float = 1.0
    utilisation_factor: float = 1.0
    quantity: int = 1


class GroupIn(BaseModel):
    name: str
    simultaneity_factor: float = 1.0
    loads: list[LoadIn] = []
    groups: list["GroupIn"] = []

    def build(self) -> Group:
        items: list[Load | Group] = [Load(**load.model_dump()) for load in self.loads]
        items += [g.build() for g in self.groups]
        return Group(self.name, items, self.simultaneity_factor)


class PowerBalanceIn(BaseModel):
    root: GroupIn
    reserve_factor: float = Field(default=1.0, ge=1)


class PowerBalanceOut(BaseModel):
    active_kw: TracedOut
    reactive_kvar: TracedOut
    apparent_kva: TracedOut
    power_factor: float
    transformer_kva: float


@router.post("/power-balance")
def post_power_balance(body: PowerBalanceIn) -> PowerBalanceOut:
    result = balance(body.root.build())
    return PowerBalanceOut(
        active_kw=TracedOut.of(result.active_kw),
        reactive_kvar=TracedOut.of(result.reactive_kvar),
        apparent_kva=TracedOut.of(result.apparent_kva),
        power_factor=result.power_factor,
        transformer_kva=standard_transformer_rating(result.apparent_kva.value, body.reserve_factor),
    )


class ItMaxLengthIn(TnMaxLengthIn):
    distributed_neutral: bool
    neutral_section_mm2: float | None = Field(default=None, gt=0)


@router.post("/it-max-length")
def post_it_max_length(body: ItMaxLengthIn) -> TracedOut:
    if body.curve is not None and body.rated_current_a is not None:
        ia = trip_current_iec_60898(body.curve, body.rated_current_a)
    elif body.magnetic_setting_a is not None:
        ia = trip_current_iec_60947(body.magnetic_setting_a)
    else:
        raise InvalidInputError("Give a curve and rated current, or a magnetic setting")
    if body.parallel_phase_conductors != 1:
        raise InvalidInputError("Parallel conductors are not covered for IT systems")
    return TracedOut.of(
        it_max_length(
            body.phase_section_mm2,
            body.pe_section_mm2,
            ia,
            body.distributed_neutral,
            body.neutral_section_mm2,
            body.conductor_material,
            body.u0_v,
        )
    )


class TtEarthIn(BaseModel):
    rcd_rated_residual_current_a: float = Field(gt=0)
    special_location: bool = False


@router.post("/tt-max-earth-resistance")
def post_tt_earth(body: TtEarthIn) -> TracedOut:
    return TracedOut.of(
        tt_max_earth_resistance(body.rcd_rated_residual_current_a, body.special_location)
    )


class PvStringIn(BaseModel):
    modules_in_series: int = Field(ge=1)
    open_circuit_voltage_stc_v: float = Field(gt=0)
    voltage_temperature_coefficient_per_k: float
    minimum_cell_temperature_c: float
    parallel_strings: int = Field(ge=1)
    module_short_circuit_current_a: float = Field(gt=0)
    module_max_overcurrent_protection_a: float = Field(gt=0)


class PvStringOut(BaseModel):
    max_voltage: TracedOut
    protection_required: bool
    fuse_min_a: float
    fuse_max_a: float
    reverse_current_a: float
    notes: list[str]


@router.post("/pv-string")
def post_pv_string(body: PvStringIn) -> PvStringOut:
    voltage = max_string_voltage(
        body.modules_in_series,
        body.open_circuit_voltage_stc_v,
        body.voltage_temperature_coefficient_per_k,
        body.minimum_cell_temperature_c,
    )
    protection = string_protection(
        body.parallel_strings,
        body.module_short_circuit_current_a,
        body.module_max_overcurrent_protection_a,
    )
    return PvStringOut(
        max_voltage=TracedOut.of(voltage),
        protection_required=protection.required,
        fuse_min_a=protection.min_rating_a,
        fuse_max_a=protection.max_rating_a,
        reverse_current_a=protection.reverse_current_a,
        notes=list(protection.notes),
    )


class CircuitNoteIn(BaseModel):
    name: str
    design_current_a: float = Field(gt=0)
    installation: IecSectionIn
    length_m: float = Field(ge=0)
    nominal_voltage_v: float = Field(gt=0)
    system: SystemType
    power_factor: float = Field(gt=0, le=1)
    installation_type: str = Field(json_schema_extra=SUPPLY_KEYS)
    use: str = Field(json_schema_extra=USE_KEYS)
    upstream_drop_percent: float = Field(default=0, ge=0)
    let_through_energy_a2s: float | None = Field(default=None, gt=0)
    fault_current_a: float | None = Field(default=None, gt=0)
    clearing_time_s: float | None = Field(default=None, gt=0)
    trip_current_a: float | None = Field(default=None, gt=0)
    pe_section_mm2: float | None = Field(default=None, gt=0)
    u0_v: float = Field(default=230, gt=0)
    language: str = "fr"


class CheckOut(BaseModel):
    key: str
    value: str
    requirement: str
    compliant: bool


class CircuitNoteOut(BaseModel):
    cross_section_mm2: float
    compliant: bool
    checks: list[CheckOut]
    markdown: str


def _circuit(body: CircuitNoteIn) -> Circuit:
    inst = body.installation
    return Circuit(
        **body.model_dump(exclude={"installation", "language"}),
        rated_current_a=inst.rated_current_a,
        installation=Installation(**inst.model_dump(exclude={"rated_current_a", "device"})),
        device=inst.device,
    )


@router.post("/circuit-note")
def post_circuit_note(body: CircuitNoteIn) -> CircuitNoteOut:
    note = circuit_note(_circuit(body))
    return CircuitNoteOut(
        cross_section_mm2=note.cross_section_mm2,
        compliant=note.compliant,
        checks=[
            CheckOut(key=c.key, value=c.value, requirement=c.requirement, compliant=c.compliant)
            for c in note.checks
        ],
        markdown=to_markdown(note, body.language),
    )


class NetworkSourceIn(BaseModel):
    feeder_voltage_v: float = Field(gt=0)
    feeder_sc_max_a: float = Field(gt=0)
    feeder_sc_min_a: float = Field(gt=0)
    transformer_power_va: float = Field(gt=0)
    transformer_lv_voltage_v: float = Field(gt=0)
    transformer_ukr_percent: float = Field(gt=0)
    transformer_losses_w: float = Field(ge=0)
    nominal_voltage_v: float = Field(default=400, gt=0)
    lv_tolerance_percent: int = 10


class LinkIn(BaseModel):
    board: str
    parent: str | None = None
    cable: CableIn
    insulation: IecInsulation
    current_a: float = Field(ge=0)
    power_factor: float = Field(gt=0, le=1)


class NetworkIn(BaseModel):
    source: NetworkSourceIn
    links: list[LinkIn]
    end_of_fault_temperature_c: float = Field(gt=20, le=400)


class BoardOut(BaseModel):
    board: str
    path: list[str]
    ik3_max_a: float
    ip_a: float
    ik3_min_a: float
    link_drop_percent: float
    drop_from_origin_percent: float


@router.post("/network")
def post_network(body: NetworkIn) -> list[BoardOut]:
    links = tuple(
        Link(
            board=link.board,
            parent=link.parent,
            cable=Cable(**link.cable.model_dump()),
            insulation=link.insulation,
            current_a=link.current_a,
            power_factor=link.power_factor,
        )
        for link in body.links
    )
    results = analyse(
        NetworkSource(**body.source.model_dump()), links, body.end_of_fault_temperature_c
    )
    return [
        BoardOut(
            board=r.board,
            path=list(r.path),
            ik3_max_a=r.ik3_max_a,
            ip_a=r.ip_a,
            ik3_min_a=r.ik3_min_a,
            link_drop_percent=r.link_drop_percent,
            drop_from_origin_percent=r.drop_from_origin_percent,
        )
        for r in results.values()
    ]


class PeSectionIn(BaseModel):
    phase_section_mm2: float = Field(gt=0)
    let_through_energy_a2s: float | None = Field(default=None, gt=0)
    conductor_material: Material = "copper"
    insulation: IecInsulation = "PVC"


class PeSectionOut(BaseModel):
    simplified: TracedOut
    adiabatic: TracedOut | None


@router.post("/iec/pe-section")
def post_pe_section(body: PeSectionIn) -> PeSectionOut:
    adiabatic = None
    if body.let_through_energy_a2s is not None:
        adiabatic = TracedOut.of(
            adiabatic_pe_section(
                body.let_through_energy_a2s, body.conductor_material, body.insulation
            )
        )
    return PeSectionOut(
        simplified=TracedOut.of(simplified_pe_section(body.phase_section_mm2)),
        adiabatic=adiabatic,
    )


class CableScheduleIn(BaseModel):
    circuits: list[CircuitNoteIn]


class CableScheduleOut(BaseModel):
    rows: list[dict[str, str]]
    csv: str


@router.post("/cable-schedule")
def post_cable_schedule(body: CableScheduleIn) -> CableScheduleOut:
    rows = cable_schedule([_circuit(c) for c in body.circuits])
    return CableScheduleOut(rows=[r.values for r in rows], csv=schedule_csv(rows))


class EarthRodIn(BaseModel):
    soil_resistivity_ohm_m: float = Field(gt=0)
    rod_length_m: float = Field(gt=0)
    rod_diameter_m: float = Field(gt=0)
    rcd_rated_residual_current_a: float | None = Field(default=None, gt=0)
    special_location: bool = False


class EarthRodOut(BaseModel):
    resistance: TracedOut
    tt_limit: TracedOut | None
    tt_compliant: bool | None


@router.post("/earth-rod")
def post_earth_rod(body: EarthRodIn) -> EarthRodOut:
    r = rod_resistance(body.soil_resistivity_ohm_m, body.rod_length_m, body.rod_diameter_m)
    if body.rcd_rated_residual_current_a is None:
        return EarthRodOut(resistance=TracedOut.of(r), tt_limit=None, tt_compliant=None)
    limit = tt_max_earth_resistance(body.rcd_rated_residual_current_a, body.special_location)
    return EarthRodOut(
        resistance=TracedOut.of(r),
        tt_limit=TracedOut.of(limit),
        tt_compliant=r.value <= limit.value,
    )


class BusIn(BaseModel):
    id: int
    type: BusType
    load_mw: float = 0
    load_mvar: float = 0
    generation_mw: float = 0
    voltage_pu: float = Field(default=1.0, gt=0)
    angle_deg: float = 0
    shunt_mw: float = 0
    shunt_mvar: float = 0


class BranchIn(BaseModel):
    from_bus: int
    to_bus: int
    r_pu: float = Field(ge=0)
    x_pu: float
    b_pu: float = 0
    ratio: float = Field(default=1.0, ge=0)
    shift_deg: float = 0


class LoadFlowIn(BaseModel):
    buses: list[BusIn]
    branches: list[BranchIn]
    base_mva: float = Field(default=100, gt=0)


class BusOut(BaseModel):
    id: int
    voltage_pu: float
    angle_deg: float
    generation_mw: float | None
    generation_mvar: float | None


class LoadFlowOut(BaseModel):
    buses: list[BusOut]
    iterations: int
    losses_mw: float


@router.post("/load-flow")
def post_load_flow(body: LoadFlowIn) -> LoadFlowOut:
    buses = [Bus(**b.model_dump()) for b in body.buses]
    result = load_flow(buses, [Branch(**b.model_dump()) for b in body.branches], body.base_mva)
    load = sum(b.load_mw for b in buses)
    generation = sum(result.generation_mw.values()) + sum(
        b.generation_mw for b in buses if b.id not in result.generation_mw
    )
    return LoadFlowOut(
        buses=[
            BusOut(
                id=b.id,
                voltage_pu=result.voltage_pu[b.id],
                angle_deg=result.angle_deg[b.id],
                generation_mw=result.generation_mw.get(b.id),
                generation_mvar=result.generation_mvar.get(b.id),
            )
            for b in buses
        ],
        iterations=result.iterations,
        losses_mw=generation - load,
    )


class ArcFlashIn(BaseModel):
    voltage_v: float = Field(gt=0)
    bolted_fault_ka: float = Field(gt=0)
    arcing_time_s: float = Field(gt=0)
    working_distance_mm: float = Field(gt=0)
    enclosed: bool
    boundary_energy_cal_cm2: float | None = Field(default=None, gt=0)


class ArcFlashOut(BaseModel):
    incident_energy: TracedOut
    flash_boundary: TracedOut | None


@router.post("/arc-flash-lee")
def post_arc_flash(body: ArcFlashIn) -> ArcFlashOut:
    energy = lee_incident_energy(
        body.voltage_v,
        body.bolted_fault_ka,
        body.arcing_time_s,
        body.working_distance_mm,
        body.enclosed,
    )
    boundary = None
    if body.boundary_energy_cal_cm2 is not None:
        boundary = TracedOut.of(
            lee_flash_boundary(
                body.voltage_v,
                body.bolted_fault_ka,
                body.arcing_time_s,
                body.boundary_energy_cal_cm2,
                body.enclosed,
            )
        )
    return ArcFlashOut(incident_energy=TracedOut.of(energy), flash_boundary=boundary)


class ArcFlash1584In(BaseModel):
    voltage_v: float = Field(ge=208, le=15_000)
    bolted_fault_ka: float = Field(gt=0)
    electrodes: Electrodes
    gap_mm: float = Field(gt=0)
    working_distance_mm: float = Field(gt=0)
    arc_duration_ms: float = Field(gt=0)
    reduced_arc_duration_ms: float | None = Field(default=None, gt=0)
    enclosure_width_mm: float | None = Field(default=None, gt=0)
    enclosure_height_mm: float | None = Field(default=None, gt=0)
    enclosure_depth_mm: float | None = Field(default=None, gt=0)


class ArcFlash1584Out(BaseModel):
    incident_energy: TracedOut
    flash_boundary: TracedOut
    arcing_current: TracedOut
    reduced_arcing_current: TracedOut
    energy_at_arcing_current: TracedOut
    energy_at_reduced_current: TracedOut | None
    governing_case: Literal["arcing", "reduced"]
    enclosure_factor: float
    shallow_enclosure: bool
    provenance: str
    unchecked: list[str]


@router.post("/arc-flash-ieee-1584")
def post_arc_flash_1584(body: ArcFlash1584In) -> ArcFlash1584Out:
    dims = (body.enclosure_width_mm, body.enclosure_height_mm, body.enclosure_depth_mm)
    enclosure = None
    if all(d is not None for d in dims):
        width, height, depth = (float(d or 0) for d in dims)
        enclosure = Enclosure(width, height, depth)
    study = ieee1584_arc_flash(
        body.voltage_v,
        body.bolted_fault_ka,
        body.gap_mm,
        body.working_distance_mm,
        body.electrodes,
        body.arc_duration_ms,
        body.reduced_arc_duration_ms,
        enclosure,
    )
    reduced = study.energy_at_reduced_current
    return ArcFlash1584Out(
        incident_energy=TracedOut.of(study.incident_energy),
        flash_boundary=TracedOut.of(study.flash_boundary),
        arcing_current=TracedOut.of(study.arcing_current),
        reduced_arcing_current=TracedOut.of(study.reduced_arcing_current),
        energy_at_arcing_current=TracedOut.of(study.energy_at_arcing_current),
        energy_at_reduced_current=TracedOut.of(reduced) if reduced else None,
        governing_case="reduced" if study.governing_case == "reduced" else "arcing",
        enclosure_factor=study.enclosure_factor,
        shallow_enclosure=study.shallow_enclosure,
        provenance=study.provenance,
        unchecked=list(study.unchecked),
    )


class DwellingIn(BaseModel):
    circuit_type: str = Field(json_schema_extra=DWELLING_KEYS)
    section_mm2: float = Field(gt=0)
    breaker_a: float = Field(gt=0)
    points: int | None = Field(default=None, ge=1)


class DwellingOut(BaseModel):
    compliant: bool
    failures: list[str]
    min_section: TracedOut
    max_breaker: TracedOut
    max_points: TracedOut | None
    unchecked: list[str]


@router.post("/nf-c-15-100/dwelling-circuit")
def post_dwelling(body: DwellingIn) -> DwellingOut:
    check = check_dwelling_circuit(body.circuit_type, body.section_mm2, body.breaker_a, body.points)
    return DwellingOut(
        compliant=check.compliant,
        failures=list(check.failures),
        min_section=TracedOut.of(check.min_section),
        max_breaker=TracedOut.of(check.max_breaker),
        max_points=TracedOut.of(check.max_points) if check.max_points else None,
        unchecked=list(check.unchecked),
    )


class MaxZsIn(BaseModel):
    u0_v: float = Field(default=230, gt=0)
    curve: Curve | None = None
    rated_current_a: float | None = Field(default=None, gt=0)
    trip_current_a: float | None = Field(default=None, gt=0)


@router.post("/bs-7671/max-zs")
def post_max_zs(body: MaxZsIn) -> TracedOut:
    if body.curve is not None and body.rated_current_a is not None:
        return TracedOut.of(max_zs_mcb(body.curve, body.rated_current_a, body.u0_v))
    if body.trip_current_a is not None:
        return TracedOut.of(max_zs(body.trip_current_a, body.u0_v))
    raise InvalidInputError("Give a curve and rated current, or the trip current Ia")


class NecSizeIn(BaseModel):
    material: NecMaterial
    insulation_rating_c: int
    noncontinuous_a: float = Field(default=0.0, ge=0)
    continuous_a: float = Field(default=0.0, ge=0)
    ocpd_a: float | None = Field(default=None, gt=0)
    termination_rating_c: int | None = None
    listed_100_percent: bool = False
    ambient_c: float = 30.0
    current_carrying_conductors: int = Field(default=3, ge=1)


class NecSizeOut(BaseModel):
    size: str
    column_c: int
    required_ampacity: TracedOut
    ampacity: TracedOut
    corrected_ampacity: TracedOut
    rejected_sizes: list[str]


@router.post("/nec/conductor-size")
def post_nec_conductor_size(body: NecSizeIn) -> NecSizeOut:
    result = size_conductor(**body.model_dump())
    return NecSizeOut(
        size=result.size,
        column_c=result.column_c,
        required_ampacity=TracedOut.of(result.required_ampacity),
        ampacity=TracedOut.of(result.ampacity),
        corrected_ampacity=TracedOut.of(result.corrected_ampacity),
        rejected_sizes=list(result.reasons),
    )


class BsVoltageDropIn(BaseModel):
    mv_per_a_m: float = Field(gt=0)
    design_current_a: float = Field(gt=0)
    length_m: float = Field(gt=0)
    nominal_voltage_v: float = Field(default=230.0, gt=0)
    supply: Supply = "public"
    use: Use = "other"
    upstream_drop_v: float = Field(default=0.0, ge=0)


class BsVoltageDropOut(BaseModel):
    volts: TracedOut
    percent: TracedOut
    limit: TracedOut
    compliant: bool


@router.post("/bs-7671/voltage-drop")
def post_bs_voltage_drop(body: BsVoltageDropIn) -> BsVoltageDropOut:
    result = bs_voltage_drop(**body.model_dump())
    return BsVoltageDropOut(
        volts=TracedOut.of(result.volts),
        percent=TracedOut.of(result.percent),
        limit=TracedOut.of(result.limit),
        compliant=result.compliant,
    )


class NfVoltageDropIn(BaseModel):
    current_a: float = Field(ge=0)
    length_m: float = Field(ge=0)
    nominal_voltage_v: float = Field(gt=0)
    system: SystemType
    conductor_material: Material
    cross_section_mm2: float = Field(gt=0)
    power_factor: float = Field(gt=0, le=1)
    supply: NfSupply = "public"
    use: NfUse = "other"


@router.post("/nf-c-15-100/voltage-drop")
def post_nf_voltage_drop(body: NfVoltageDropIn) -> IecVoltageDropOut:
    check = nf_voltage_drop(**body.model_dump())
    return IecVoltageDropOut(
        volts=TracedOut.of(check.drop.volts),
        percent=TracedOut.of(check.drop.percent),
        limit=TracedOut.of(check.limit),
        compliant=check.compliant,
    )


class LuminaireIn(BaseModel):
    x_m: float
    y_m: float
    height_m: float = Field(gt=0)
    intensity_cd: list[tuple[float, float]] = Field(min_length=2)


class EmergencyRouteIn(BaseModel):
    regime: Literal["en_1838", "nfpa_101"]
    luminaires: list[LuminaireIn] = Field(min_length=1)
    start: tuple[float, float]
    end: tuple[float, float]
    step_m: float = Field(default=0.25, gt=0)
    end_of_duration: bool = False


class EmergencyCheckOut(BaseModel):
    minimum_lx: float
    maximum_lx: float
    average_lx: float
    requirements: list[tuple[str, bool]]
    compliant: bool
    sources: list[str]


@router.post("/emergency-lighting/route")
def post_emergency_route(body: EmergencyRouteIn) -> EmergencyCheckOut:
    """Illuminance along a route's centre line (point by point, direct light),
    checked against EN 1838 (escape route) or NFPA 101 (egress path)."""
    lums = [
        Luminaire(lum.x_m, lum.y_m, lum.height_m, tuple(lum.intensity_cd))
        for lum in body.luminaires
    ]
    (x0, y0), (x1, y1) = body.start, body.end
    length = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, math.ceil(length / body.step_m))
    if steps > 10000:
        raise InvalidInputError("Too many points: increase step_m")
    values = [
        point_illuminance(lums, x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps).value
        for i in range(steps + 1)
    ]
    check = (
        en1838_escape_route(values)
        if body.regime == "en_1838"
        else nfpa101_egress(values, body.end_of_duration)
    )
    return EmergencyCheckOut(
        minimum_lx=check.minimum_lx,
        maximum_lx=check.maximum_lx,
        average_lx=check.average_lx,
        requirements=list(check.requirements),
        compliant=check.compliant,
        sources=[f"{s.document} ({s.edition}), {s.locator}" for s in check.sources],
    )


class ErpAmbianceIn(BaseModel):
    floor_area_m2: float = Field(gt=0)
    luminaire_flux_lm: float = Field(gt=0)
    luminaires: int = Field(ge=1)
    mounting_height_m: float = Field(gt=0)
    spacing_m: float = Field(ge=0)


class ErpAmbianceOut(BaseModel):
    required_flux: TracedOut
    compliant: bool
    failures: list[str]


@router.post("/emergency-lighting/fr-erp-ambiance")
def post_fr_erp_ambiance(body: ErpAmbianceIn) -> ErpAmbianceOut:
    result = fr_erp_ambiance(**body.model_dump())
    return ErpAmbianceOut(
        required_flux=TracedOut.of(result.required_flux_lm),
        compliant=result.compliant,
        failures=list(result.failures),
    )
