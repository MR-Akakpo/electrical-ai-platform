"""Whole-project design: the single-line diagram proposed and checked from the
boards and loads the engineer lists (``elec_engine.reports.project``)."""

from typing import Literal

from elec_engine.calculations.arc_flash_ieee1584 import Electrodes, Enclosure
from elec_engine.calculations.fault_protection import Curve
from elec_engine.reports.network import Source as Supply
from elec_engine.reports.project import (
    ArcFlashInput,
    Board,
    CatalogueDevice,
    Earthing,
    Element,
    Generator,
    Laying,
    Load,
    Project,
    Ups,
    design_project,
)
from fastapi import APIRouter
from pydantic import BaseModel, Field

from elec_api.messages import translate
from elec_api.routes.calculations import (
    DWELLING_KEYS,
    GROUPING_KEYS,
    SUPPLY_KEYS,
    USE_KEYS,
    CheckOut,
    IecInsulation,
    IecMethod,
    Material,
    NetworkSourceIn,
    SingleCoreArrangement,
    SourceOut,
)

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectLayingIn(BaseModel):
    method: IecMethod
    conductor_material: Material = "copper"
    insulation: IecInsulation = "PVC"
    ambient_temperature_c: float = 30
    ground_temperature_c: float = 20
    soil_thermal_resistivity_k_m_per_w: float = Field(default=2.5, gt=0)
    circuits_in_group: int = Field(default=1, ge=1)
    grouping_arrangement: str | None = Field(default=None, json_schema_extra=GROUPING_KEYS)
    single_core_arrangement: SingleCoreArrangement | None = None
    third_harmonic_percent: float | None = Field(default=None, ge=0, le=100)


class ProjectArcFlashIn(BaseModel):
    """Arc flash study of a board (IEEE 1584-2018 model): the engineer's data."""

    electrodes: Electrodes
    gap_mm: float = Field(gt=0)
    working_distance_mm: float = Field(gt=0)
    arc_duration_ms: float | None = Field(default=None, gt=0)
    reduced_arc_duration_ms: float | None = Field(default=None, gt=0)
    enclosure_width_mm: float | None = Field(default=None, gt=0)
    enclosure_height_mm: float | None = Field(default=None, gt=0)
    enclosure_depth_mm: float | None = Field(default=None, gt=0)

    def to_engine(self) -> ArcFlashInput:
        dims = (self.enclosure_width_mm, self.enclosure_height_mm, self.enclosure_depth_mm)
        enclosure = None
        if self.enclosure_width_mm and self.enclosure_height_mm and self.enclosure_depth_mm:
            enclosure = Enclosure(*(float(d or 0) for d in dims))
        return ArcFlashInput(
            self.electrodes,
            self.gap_mm,
            self.working_distance_mm,
            self.arc_duration_ms,
            self.reduced_arc_duration_ms,
            enclosure,
        )


class ProjectArcFlashOut(BaseModel):
    incident_energy_cal_cm2: float
    flash_boundary_mm: float
    arcing_current_ka: float
    reduced_arcing_current_ka: float
    energy_at_arcing_current_cal_cm2: float
    energy_at_reduced_current_cal_cm2: float | None
    governing_case: Literal["arcing", "reduced"]
    enclosure_factor: float
    ik_case: Literal["max", "min"]
    arc_duration_ms: float
    reduced_arc_duration_ms: float | None
    durations_derived: bool
    provenance: str

    @classmethod
    def of(cls, e: Element) -> "ProjectArcFlashOut | None":
        a = e.arc_flash
        if a is None:
            return None
        reduced = a.energy_at_reduced_current
        return cls(
            incident_energy_cal_cm2=a.incident_energy.value,
            flash_boundary_mm=a.flash_boundary.value,
            arcing_current_ka=a.arcing_current.value,
            reduced_arcing_current_ka=a.reduced_arcing_current.value,
            energy_at_arcing_current_cal_cm2=a.energy_at_arcing_current.value,
            energy_at_reduced_current_cal_cm2=reduced.value if reduced else None,
            governing_case="reduced" if a.governing_case == "reduced" else "arcing",
            enclosure_factor=a.enclosure_factor,
            ik_case="min" if e.arc_flash_ik_case == "min" else "max",
            arc_duration_ms=e.arc_flash_durations_ms[0] if e.arc_flash_durations_ms else 0,
            reduced_arc_duration_ms=e.arc_flash_durations_ms[1]
            if e.arc_flash_durations_ms
            else None,
            durations_derived=e.arc_flash_durations_derived,
            provenance=a.provenance,
        )


class ProjectBoardIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    parent: str | None = None
    length_m: float = Field(ge=0, le=10_000)
    laying: ProjectLayingIn
    diversity_factor: float = Field(default=1.0, gt=0, le=1)
    rated_current_a: float | None = Field(default=None, gt=0)
    magnetic_setting_a: float | None = Field(default=None, gt=0)
    curve: Curve = Curve.C
    section_mm2: float | None = Field(default=None, gt=0)
    parallel_cables: int | None = Field(default=None, ge=1, le=8)
    arc_flash: ProjectArcFlashIn | None = None


class ProjectLoadIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    board: str
    power_w: float = Field(gt=0)
    power_factor: float = Field(gt=0, le=1)
    phases: Literal[1, 3]
    length_m: float = Field(gt=0, le=10_000)
    laying: ProjectLayingIn
    use: str = Field(default="other uses", json_schema_extra=USE_KEYS)
    utilisation_factor: float = Field(default=1.0, gt=0, le=1)
    curve: Curve = Curve.C
    rated_current_a: float | None = Field(default=None, gt=0)
    section_mm2: float | None = Field(default=None, gt=0)
    parallel_cables: int | None = Field(default=None, ge=1, le=8)
    phase: Literal["L1", "L2", "L3"] | None = None  # single-phase loads; None: balanced
    starting_current_ratio: float | None = Field(default=None, ge=1, le=20)
    starting_power_factor: float | None = Field(default=None, gt=0, le=1)
    starting_drop_limit_percent: float | None = Field(default=None, gt=0, le=50)
    # NF C 15-100 dwellings (part 7-771)
    dwelling_circuit: str | None = Field(default=None, json_schema_extra=DWELLING_KEYS)
    points: int | None = Field(default=None, ge=1, le=100)


class ProjectGeneratorIn(BaseModel):
    """Backup generator set (manufacturer's data sheet)."""

    board: str = Field(min_length=1, max_length=80)
    rated_power_va: float = Field(gt=0)
    sustained_sc_current_a: float = Field(gt=0)
    subtransient_reactance_percent: float | None = Field(default=None, gt=0, le=100)


class ProjectUpsIn(BaseModel):
    """UPS on battery (manufacturer's data sheet)."""

    board: str = Field(min_length=1, max_length=80)
    rated_power_va: float = Field(gt=0)
    sc_current_a: float = Field(gt=0)
    sc_duration_ms: float | None = Field(default=None, gt=0, le=60_000)


class ProjectCatalogueDeviceIn(BaseModel):
    """One reference of the engineer's catalogue (manufacturer's data)."""

    manufacturer: str = Field(min_length=1, max_length=80)
    reference: str = Field(min_length=1, max_length=80)
    kind: Literal["mcb", "adjustable"]
    rating_a: float = Field(gt=0, le=6_300)
    breaking_capacity_ka: float = Field(gt=0, le=200)
    curve: Literal["B", "C", "D"] | None = None
    poles: Literal[1, 2, 3, 4] | None = None
    ir_min_a: float | None = Field(default=None, gt=0)
    ir_max_a: float | None = Field(default=None, gt=0)


class ProjectReferenceOut(BaseModel):
    manufacturer: str
    reference: str
    breaking_capacity_ka: float


class ProjectIn(BaseModel):
    supply: NetworkSourceIn
    boards: list[ProjectBoardIn] = Field(min_length=1, max_length=200)
    loads: list[ProjectLoadIn] = Field(max_length=2_000)
    installation_type: str = Field(
        default="B: supplied from a private LV supply", json_schema_extra=SUPPLY_KEYS
    )
    earthing: Earthing = Earthing.TN
    u0_v: float = Field(default=230, gt=0)
    rcd_residual_current_a: float | None = Field(default=None, gt=0)
    earth_resistance_ohm: float | None = Field(default=None, gt=0)
    target_power_factor: float | None = Field(default=None, gt=0, le=1)
    generator: ProjectGeneratorIn | None = None
    ups: ProjectUpsIn | None = None
    catalogue: list[ProjectCatalogueDeviceIn] = Field(default=[], max_length=5_000)
    standard: Literal["iec", "nf_c_15_100"] = "iec"
    transformers: int = Field(default=1, ge=1, le=4)
    transformers_min_in_service: int | None = Field(default=None, ge=1, le=4)


class ProjectDeviceOut(BaseModel):
    kind: str
    rating_a: float
    trip_current_a: float
    curve: str | None
    magnetic_setting_a: float | None
    breaking_capacity_needed_a: float | None


class ProjectSelectivityOut(BaseModel):
    upstream: str
    method: str
    limit_a: float
    total: bool


class ProjectCorrectionOut(BaseModel):
    key: str
    params: dict[str, str]


class ProjectElementOut(BaseModel):
    name: str
    kind: str
    parent: str | None
    compliant: bool
    refused: str | None
    refused_translations: dict[str, str]  # French and Spanish
    ib_a: float | None
    device: ProjectDeviceOut | None
    section_mm2: float | None
    parallel: int
    pe_mm2: float | None
    iz_a: float | None
    length_m: float
    drop_percent: float | None
    drop_from_origin_percent: float | None
    drop_limit_percent: float | None
    max_length_m: float | None
    starting_drop_percent: float | None
    short_circuit_max_length_m: float | None
    selectivity: ProjectSelectivityOut | None
    ik3_max_a: float | None
    ik3_min_a: float | None
    ik3_motors_a: float | None = Field(
        None, description='Boards: share of I"k3 max fed by the motors (IEC 60909)'
    )
    phase: str | None
    phase_assigned: bool
    phase_currents_a: tuple[float, float, float] | None
    neutral_current_a: float | None
    active_kw: float | None
    reactive_kvar: float | None
    apparent_kva: float | None
    arc_flash: ProjectArcFlashOut | None
    arc_flash_refused: str | None
    arc_flash_refused_translations: dict[str, str]
    backup_ik3_min_a: float | None
    ups_ik_min_a: float | None
    reference: ProjectReferenceOut | None
    checks: list[CheckOut]
    corrections: list[ProjectCorrectionOut]
    unchecked: list[str]


class ProjectSummaryOut(BaseModel):
    active_kw: float
    reactive_kvar: float
    apparent_kva: float
    power_factor: float
    transformer_loading_percent: float
    transformer_rating_needed_kva: float | None
    compensation_kvar: float | None
    resonance_order: float | None
    transformers: int
    transformers_in_service: int


class ProjectOut(BaseModel):
    compliant: bool
    summary: ProjectSummaryOut | None
    elements: list[ProjectElementOut]
    sources: list[SourceOut]


def _laying(body: ProjectLayingIn) -> Laying:
    return Laying(**body.model_dump())


@router.post("/design")
def post_design(body: ProjectIn) -> ProjectOut:
    project = Project(
        supply=Supply(**body.supply.model_dump()),
        boards=tuple(
            Board(
                **b.model_dump(exclude={"laying", "arc_flash"}),
                laying=_laying(b.laying),
                arc_flash=b.arc_flash.to_engine() if b.arc_flash else None,
            )
            for b in body.boards
        ),
        loads=tuple(
            Load(**ld.model_dump(exclude={"laying"}), laying=_laying(ld.laying))
            for ld in body.loads
        ),
        installation_type=body.installation_type,
        earthing=body.earthing,
        u0_v=body.u0_v,
        rcd_residual_current_a=body.rcd_residual_current_a,
        earth_resistance_ohm=body.earth_resistance_ohm,
        target_power_factor=body.target_power_factor,
        generator=Generator(**body.generator.model_dump()) if body.generator else None,
        ups=Ups(**body.ups.model_dump()) if body.ups else None,
        catalogue=tuple(CatalogueDevice(**c.model_dump()) for c in body.catalogue),
        standard=body.standard,
        transformers=body.transformers,
        transformers_min_in_service=body.transformers_min_in_service,
    )
    result = design_project(project)
    summary = result.summary
    return ProjectOut(
        compliant=result.compliant,
        summary=None
        if summary is None
        else ProjectSummaryOut(
            active_kw=summary.active_kw,
            reactive_kvar=summary.reactive_kvar,
            apparent_kva=summary.apparent_kva,
            power_factor=summary.power_factor,
            transformer_loading_percent=summary.transformer_loading_percent,
            transformer_rating_needed_kva=summary.transformer_rating_needed_kva,
            compensation_kvar=summary.compensation_kvar,
            resonance_order=summary.resonance_order,
            transformers=summary.transformers,
            transformers_in_service=summary.transformers_in_service,
        ),
        elements=[
            ProjectElementOut(
                name=e.name,
                kind=e.kind,
                parent=e.parent,
                compliant=e.compliant,
                refused=e.refused,
                refused_translations=translate(e.refused or ""),
                ib_a=e.ib_a,
                device=None
                if e.device is None
                else ProjectDeviceOut(
                    kind=e.device.kind,
                    rating_a=e.device.rating_a,
                    trip_current_a=e.device.trip_current_a,
                    curve=e.device.curve,
                    magnetic_setting_a=e.device.magnetic_setting_a,
                    breaking_capacity_needed_a=e.device.breaking_capacity_needed_a,
                ),
                section_mm2=e.section_mm2,
                parallel=e.parallel,
                pe_mm2=e.pe_mm2,
                iz_a=e.iz_a,
                length_m=e.length_m,
                drop_percent=e.drop_percent,
                drop_from_origin_percent=e.drop_from_origin_percent,
                drop_limit_percent=e.drop_limit_percent,
                max_length_m=e.max_length_m,
                starting_drop_percent=e.starting_drop_percent,
                short_circuit_max_length_m=e.short_circuit_max_length_m,
                selectivity=None
                if e.selectivity is None
                else ProjectSelectivityOut(
                    upstream=e.selectivity.upstream,
                    method=e.selectivity.method,
                    limit_a=e.selectivity.limit_a,
                    total=e.selectivity.total,
                ),
                ik3_max_a=e.ik3_max_a,
                ik3_min_a=e.ik3_min_a,
                ik3_motors_a=e.ik3_motors_a,
                phase=e.phase,
                phase_assigned=e.phase_assigned,
                phase_currents_a=e.phase_currents_a,
                neutral_current_a=e.neutral_current_a,
                active_kw=e.active_kw,
                reactive_kvar=e.reactive_kvar,
                apparent_kva=e.apparent_kva,
                arc_flash=ProjectArcFlashOut.of(e),
                arc_flash_refused=e.arc_flash_refused,
                arc_flash_refused_translations=translate(e.arc_flash_refused or ""),
                backup_ik3_min_a=e.backup_ik3_min_a,
                ups_ik_min_a=e.ups_ik_min_a,
                reference=ProjectReferenceOut(
                    manufacturer=e.reference.manufacturer,
                    reference=e.reference.reference,
                    breaking_capacity_ka=e.reference.breaking_capacity_ka,
                )
                if e.reference
                else None,
                checks=[
                    CheckOut(
                        key=c.key, value=c.value, requirement=c.requirement, compliant=c.compliant
                    )
                    for c in e.checks
                ],
                corrections=[
                    ProjectCorrectionOut(key=c.key, params=dict(c.params)) for c in e.corrections
                ],
                unchecked=list(e.unchecked),
            )
            for e in result.elements
        ],
        sources=[
            SourceOut(document=s.document, edition=s.edition, locator=s.locator, note=s.note)
            for s in result.sources
        ],
    )
