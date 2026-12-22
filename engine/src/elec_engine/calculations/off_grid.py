"""Stand-alone (off-grid) photovoltaic system from a list of appliances.

Method and factors: SEIAPI / PPA, Off-Grid PV Power Systems, System Design
Guidelines, V3.1 (July 2019), and its training slides (August 2019):

* energy drawn from the battery: Ebat = EAC / ηinv, ηinv = 0.90;
* system voltage by daily energy: 12 V to 1 kWh, 24 V to 4 kWh, 48 V above
  (approximate in the guide);
* battery: C = Ebat · days / (V · DoD). DoD 0.6 for lead-acid (the guide's
  limit for regular discharge; also 0.6 for standard batteries in the French
  technical-school course eduscol 1358), 0.7 for lithium;
* array with an MPPT controller: P = 1.2 · Ebat / (PSH · ηsub · fT · fdirt · fman),
  ηsub = 0.97 cable · 0.95 MPPT · 0.80 battery, fdirt = 0.95, fman = 0.97,
  fT = 1 + γ · (Ta + 25 − 25), cells 25 °C above the ambient air;
* inverter: simultaneous load + 10 %, and a surge rating that starts the
  motors. The surge is taken as twice the continuous rating, as in the example
  of the cable slides (35.8 A continuous, 71.7 A surge), so a hard start raises
  the continuous rating too, and the battery cable and fuse with it;
* controller and array cable: 1.25 · Isc; array drop ≤ 3 %.

Kept on the safe side, by choice of this platform and not from the guide:
power factor 0.8 of the appliances, starting power of a motor or compressor
7 times its running power, battery-to-inverter drop ≤ 3 % (the guide allows
5 %), 1.25 on the battery-side current of the controller, and the lead-acid
battery efficiency for lithium too.

The peak sun hours of the worst month are asked for: they depend on the site
and no default is right. The module sunshine gives them for a town.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from elec_engine.calculations.photovoltaic import max_string_voltage
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table
from elec_engine.standards.iec.cable_sizing import SECTIONS, Installation, select_section

GUIDE = Source(
    "SEIAPI / PPA, Off-Grid PV Power Systems, System Design Guidelines",
    "V3.1, July 2019",
    "sections 8 to 21",
)
SLIDES = Source(
    "SEIAPI, Sizing the Array, Battery and Inverter in an Off-Grid System",
    "August 2019",
    "inverter, battery and MPPT array",
)
CABLES = Source(
    "SEIAPI, Determining Cable Sizes and Protection in an Off-Grid PV System",
    "July 2019",
    "battery to inverter cable; array cable; voltage drop",
)
EDUSCOL = Source("Eduscol STI, ressource 1358", "175 p. 32", "Pc = Ej / (0.6 · Ei); Dp = 0.6")

INVERTER_EFFICIENCY = 0.90
SUBSYSTEM_EFFICIENCY = 0.97 * 0.95 * 0.80
DIRT = 0.95
TOLERANCE = 0.97
OVERSIZE = 1.2
CELL_RISE_C = 25.0
DEPTH_OF_DISCHARGE = {"lead_acid": 0.6, "lithium": 0.7}
VOLTAGE_STEPS = ((1000.0, 12), (4000.0, 24), (math.inf, 48))
INVERTER_MARGIN = 1.1
APPLIANCE_POWER_FACTOR = 0.8
MOTOR_START_RATIO = 7.0
SURGE_RATIO = 2.0  # surge over continuous rating of an inverter
CURRENT_MARGIN = 1.25
DROP_LIMIT_PERCENT = 3.0
DESIGN_VOLTAGE_MARGIN = 0.95  # of the controller's maximum PV voltage
FUSE_RATINGS_A = (16, 20, 25, 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400)
MAX_CABLE_MM2 = 240.0


@dataclass(frozen=True, slots=True)
class Appliance:
    name: str
    power_w: float
    quantity: int
    hours_per_day: float
    motor: bool = False


@dataclass(frozen=True, slots=True)
class PanelSheet:
    """Data sheet of the panel and the controller's maximum PV voltage."""

    voc_v: float
    vmp_v: float
    isc_a: float
    voc_coefficient_per_k: float
    minimum_cell_temperature_c: float
    controller_max_voltage_v: float
    cable_length_m: float


@dataclass(frozen=True, slots=True)
class DcCable:
    current_a: float
    fuse_a: float | None
    section_mm2: float
    drop_percent: float


@dataclass(frozen=True, slots=True)
class PanelLayout:
    in_series: int
    in_parallel: int
    max_voltage_v: float
    cable: DcCable | None
    voltage_ok: bool  # high enough above the battery to charge in hot weather


@dataclass(frozen=True, slots=True)
class OffGridSystem:
    daily_energy_wh: Traced[float]
    battery_energy_wh: Traced[float]
    system_voltage_v: int
    battery_ah: Traced[float]
    battery_kwh: float
    depth_of_discharge: float
    array_w: Traced[float]
    panels: int
    installed_w: float
    inverter_va: Traced[float]
    surge_va: float
    controller_a: Traced[float]
    battery_cable: DcCable | None  # None: too large for one cable up to 240 mm²
    layout: PanelLayout | None
    sources: tuple[Source, ...]


def _dc_cable(
    current_a: float,
    length_m: float,
    voltage_v: float,
    ambient_c: float,
    fused: bool,
) -> DcCable | None:
    fuse = next((f for f in FUSE_RATINGS_A if f >= current_a), None) if fused else None
    if fused and fuse is None:
        return None
    installation = Installation(
        method="B1",
        conductor_material="copper",
        insulation="XLPE",
        loaded_conductors=2,
        ambient_temperature_c=ambient_c,
    )
    rho = load_table("iec_60364_5_52.voltage_drop_resistivity").lookup(conductor_material="copper")
    try:
        smallest = select_section(fuse or current_a, installation).cross_section_mm2
    except InvalidInputError:
        return None
    for section in SECTIONS:
        if not smallest <= section <= MAX_CABLE_MM2:
            continue
        drop = 100 * 2 * length_m * current_a * rho / section / voltage_v
        if drop <= DROP_LIMIT_PERCENT:
            return DcCable(current_a, fuse, section, drop)
    return None


def _layout(
    sheet: PanelSheet, minimum_panels: int, battery_v: int, ambient_c: float, f_temp: float
) -> tuple[int, PanelLayout]:
    if min(sheet.voc_v, sheet.vmp_v, sheet.isc_a, sheet.controller_max_voltage_v) <= 0:
        raise InvalidInputError("The panel data are positive")
    if sheet.vmp_v >= sheet.voc_v or sheet.cable_length_m <= 0:
        raise InvalidInputError("Vmp is below Voc, and the cable has a length")
    one = max_string_voltage(
        1, sheet.voc_v, sheet.voc_coefficient_per_k, sheet.minimum_cell_temperature_c
    ).value
    longest = math.floor(sheet.controller_max_voltage_v * DESIGN_VOLTAGE_MARGIN / one)
    if longest < 1:
        raise InvalidInputError(
            f"One panel reaches {one:.0f} V in cold weather, too much for this controller"
        )
    # The longest strings (smaller current, smaller cable) that cost at most one
    # panel more than the energy needs.
    series = max(
        s for s in range(1, longest + 1) if s * math.ceil(minimum_panels / s) <= minimum_panels + 1
    )
    parallel = math.ceil(minimum_panels / series)
    cable = _dc_cable(
        CURRENT_MARGIN * sheet.isc_a * parallel,
        sheet.cable_length_m,
        series * sheet.vmp_v,
        ambient_c,
        fused=False,
    )
    # A battery charges some 20 % above its nominal voltage.
    voltage_ok = series * sheet.vmp_v * f_temp > 1.2 * battery_v
    return series * parallel, PanelLayout(series, parallel, series * one, cable, voltage_ok)


def size_off_grid(
    appliances: list[Appliance],
    peak_sun_hours: float,
    autonomy_days: float,
    battery: str,
    panel_w: float,
    ambient_temperature_c: float = 35,
    power_coefficient_per_k: float = -0.0039,
    system_voltage_v: int | None = None,
    battery_cable_length_m: float = 2,
    sheet: PanelSheet | None = None,
) -> OffGridSystem:
    if not appliances:
        raise InvalidInputError("Give at least one appliance")
    for a in appliances:
        if not (a.power_w > 0 and a.quantity >= 1 and 0 < a.hours_per_day <= 24):
            raise InvalidInputError(f"{a.name!r}: power > 0, quantity ≥ 1, 0 to 24 hours a day")
    if not 0.5 <= peak_sun_hours <= 9:
        raise InvalidInputError("Peak sun hours are between 0.5 and 9 a day")
    if not 0.5 <= autonomy_days <= 20 or panel_w <= 0 or battery_cable_length_m <= 0:
        raise InvalidInputError("Autonomy 0.5 to 20 days, panel power and cable length positive")
    if battery not in DEPTH_OF_DISCHARGE:
        raise InvalidInputError("Battery: lead_acid or lithium")
    if not -0.01 <= power_coefficient_per_k <= 0:
        raise InvalidInputError("γ is a small negative fraction per kelvin (e.g. -0.0039)")
    if system_voltage_v not in (None, 12, 24, 48):
        raise InvalidInputError("System voltage: 12, 24 or 48 V")

    energy = math.fsum(a.power_w * a.quantity * a.hours_per_day for a in appliances)
    daily = Traced(energy, "Wh", "E = Σ P · n · h")
    drawn = Traced(
        energy / INVERTER_EFFICIENCY,
        "Wh",
        "Ebat = E / ηinv",
        (GUIDE,),
        (("E", f"{energy:.0f} Wh"), ("ηinv", f"{INVERTER_EFFICIENCY}")),
    )
    voltage = system_voltage_v or next(v for top, v in VOLTAGE_STEPS if energy <= top)
    dod = DEPTH_OF_DISCHARGE[battery]
    capacity = Traced(
        drawn.value * autonomy_days / (voltage * dod),
        "Ah",
        "C = Ebat · N / (U · DoD)",
        (GUIDE, SLIDES),
        (
            ("Ebat", f"{drawn.value:.0f} Wh"),
            ("N", f"{autonomy_days:g} d"),
            ("U", f"{voltage} V"),
            ("DoD", f"{dod}"),
        ),
    )
    f_temp = 1 + power_coefficient_per_k * (ambient_temperature_c + CELL_RISE_C - 25)
    losses = SUBSYSTEM_EFFICIENCY * f_temp * DIRT * TOLERANCE
    array = Traced(
        OVERSIZE * drawn.value / (peak_sun_hours * losses),
        "W",
        "P = 1.2 · Ebat / (PSH · ηsub · fT · fdirt · fman)",
        (GUIDE, SLIDES),
        (
            ("Ebat", f"{drawn.value:.0f} Wh"),
            ("PSH", f"{peak_sun_hours:g} h"),
            ("ηsub", f"{SUBSYSTEM_EFFICIENCY:.3f}"),
            ("fT", f"{f_temp:.3f}"),
            ("fdirt", f"{DIRT}"),
            ("fman", f"{TOLERANCE}"),
        ),
    )
    panels = math.ceil(array.value / panel_w - 1e-9)
    layout = None
    if sheet is not None:
        panels, layout = _layout(sheet, panels, voltage, ambient_temperature_c, f_temp)
    installed = panels * panel_w

    running = math.fsum(a.power_w * a.quantity for a in appliances)
    # The largest motor starts while everything else runs.
    motor = max((a.power_w for a in appliances if a.motor), default=0.0)
    surge = (running + (MOTOR_START_RATIO - 1) * motor) / APPLIANCE_POWER_FACTOR
    inverter = Traced(
        max(INVERTER_MARGIN * running / APPLIANCE_POWER_FACTOR, surge / SURGE_RATIO),
        "VA",
        "S = max(1.1 · Σ P · n / cos φ ; Sstart / 2)",
        (SLIDES, CABLES),
        (
            ("Σ P · n", f"{running:.0f} W"),
            ("cos φ", f"{APPLIANCE_POWER_FACTOR}"),
            ("Sstart", f"{surge:.0f} VA"),
        ),
    )
    controller = Traced(
        CURRENT_MARGIN * installed / voltage,
        "A",
        "I = 1.25 · P / U",
        (GUIDE,),
        (("P", f"{installed:.0f} W"), ("U", f"{voltage} V")),
    )
    # The cable carries the whole inverter rating, not only today's load.
    battery_cable = _dc_cable(
        inverter.value / (INVERTER_EFFICIENCY * voltage),
        battery_cable_length_m,
        voltage,
        ambient_temperature_c,
        fused=True,
    )
    return OffGridSystem(
        daily_energy_wh=daily,
        battery_energy_wh=drawn,
        system_voltage_v=voltage,
        battery_ah=capacity,
        battery_kwh=capacity.value * voltage / 1000,
        depth_of_discharge=dod,
        array_w=array,
        panels=panels,
        installed_w=installed,
        inverter_va=inverter,
        surge_va=max(surge, inverter.value),
        controller_a=controller,
        battery_cable=battery_cable,
        layout=layout,
        sources=(GUIDE, SLIDES, CABLES, EDUSCOL),
    )
