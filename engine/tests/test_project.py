import math
from collections.abc import Callable
from dataclasses import replace

import pytest

from elec_engine.calculations.arc_flash_ieee1584 import Electrodes, Enclosure, ieee1584_arc_flash
from elec_engine.calculations.design_current import SystemType
from elec_engine.calculations.fault_protection import (
    Curve,
    short_circuit_max_length,
    tn_max_length,
)
from elec_engine.core.errors import InvalidInputError
from elec_engine.data.tables import load_table
from elec_engine.reports.network import Source
from elec_engine.reports.project import (
    ArcFlashInput,
    Board,
    CatalogueDevice,
    Earthing,
    Generator,
    Laying,
    Load,
    Project,
    Ups,
    design_project,
)
from elec_engine.standards.iec.cable_sizing import select_section
from elec_engine.standards.iec.protective_conductor import simplified_pe_section
from elec_engine.standards.iec.short_circuit import lv_three_phase_max
from elec_engine.standards.iec.voltage_drop import check_voltage_drop

SUPPLY = Source(20_000, 14_434, 11_547, 630_000, 410, 4, 6_500)
E = Laying("E", insulation="XLPE")
C = Laying("C")
B1 = Laying("B1")
BOARDS = (Board("TGBT", None, 10, E), Board("TD1", "TGBT", 40, C, diversity_factor=0.8))
LOADS = (
    Load("Lighting", "TD1", 2_000, 0.9, 1, 30, B1, use="lighting"),
    Load("Sockets", "TD1", 3_500, 0.9, 1, 25, B1),
    Load("Motor", "TD1", 15_000, 0.85, 3, 60, C),
    Load("Pump", "TGBT", 30_000, 0.85, 3, 250, C),
)


def project(**changes: object) -> Project:
    base = {"supply": SUPPLY, "boards": BOARDS, "loads": LOADS}
    base.update(changes)
    return Project(**base)  # type: ignore[arg-type]


def test_proposed_diagram_is_complete_and_compliant() -> None:
    result = design_project(project())
    assert result.compliant
    assert [e.name for e in result.elements] == [
        "TGBT",
        "TD1",
        "Lighting",
        "Sockets",
        "Motor",
        "Pump",
    ]
    lighting = result.element("Lighting")
    assert lighting.ib_a == pytest.approx(2_000 / (230 * 0.9))
    assert lighting.device is not None and lighting.device.rating_a == 10
    assert lighting.device.trip_current_a == 100  # curve C, 10 In
    td1 = result.element("TD1")
    # Sockets (the larger single-phase load) on L1, Lighting on L2, the motor
    # on all three: L1 carries the most.
    assert result.element("Sockets").phase == "L1"
    assert result.element("Lighting").phase == "L2"
    loads = sum(result.element(n).ib_a or 0 for n in ("Sockets", "Motor"))
    assert td1.ib_a == pytest.approx(0.8 * loads)
    assert td1.device is not None and td1.device.rating_a == 40


def test_adjustable_breaker_above_125_a() -> None:
    workshop = Load("Workshop", "TGBT", 90_000, 0.8, 3, 80, E)
    tgbt = design_project(project(boards=LARGE, loads=(*LOADS, workshop))).element("TGBT")
    assert tgbt.device is not None
    assert tgbt.device.kind == "adjustable"
    assert tgbt.device.rating_a == math.ceil(tgbt.ib_a or 0)
    assert tgbt.device.trip_current_a == pytest.approx(1.2 * 10 * tgbt.device.rating_a)


def test_breaking_capacity_is_the_fault_level_of_the_board_feeding_the_device() -> None:
    result = design_project(project())
    origin, _ = lv_three_phase_max(20_000, 14_434, 630_000, 410, 4, 6_500, 400)
    tgbt, td1 = result.element("TGBT"), result.element("TD1")
    assert tgbt.device is not None and td1.device is not None
    assert tgbt.device.breaking_capacity_needed_a == pytest.approx(origin.ik3.value)
    assert td1.device.breaking_capacity_needed_a == pytest.approx(tgbt.ik3_max_a)
    assert tgbt.ik3_max_a is not None and td1.ik3_max_a is not None
    assert td1.ik3_max_a < tgbt.ik3_max_a < origin.ik3.value
    assert td1.ik3_min_a is not None and td1.ik3_min_a < td1.ik3_max_a


def test_iz_is_the_capacity_of_the_chosen_section() -> None:
    motor = design_project(project()).element("Motor")
    assert motor.section_mm2 is not None
    choice = select_section(32, C.installation(3), minimum_section_mm2=motor.section_mm2)
    assert motor.iz_a == pytest.approx(choice.capacity.value)


def test_long_circuit_raised_for_fault_protection_in_tn() -> None:
    pump = design_project(project()).element("Pump")
    keys = {c.key for c in pump.corrections if not c.key.startswith("alternative_")}
    assert keys <= {"section_raised_fault_protection", "section_raised_short_circuit"}
    assert keys
    assert pump.max_length_m is not None and pump.length_m <= pump.max_length_m
    assert pump.short_circuit_max_length_m is not None
    assert pump.length_m <= pump.short_circuit_max_length_m


def test_section_raised_for_voltage_drop() -> None:
    long_lighting = Load("Lighting", "TD1", 2_000, 0.9, 1, 80, B1, use="lighting")
    result = design_project(
        project(
            loads=(long_lighting,),
            earthing=Earthing.TT,
            rcd_residual_current_a=0.03,
            earth_resistance_ohm=30,
        )
    )
    lighting = result.element("Lighting")
    assert "section_raised_voltage_drop" in [c.key for c in lighting.corrections]
    assert lighting.drop_from_origin_percent is not None
    assert lighting.drop_from_origin_percent <= 6
    assert result.compliant
    assert any(c.key == "tt_earth_resistance" for c in lighting.checks)


def test_tt_without_earth_data_is_unchecked_not_guessed() -> None:
    result = design_project(project(earthing=Earthing.TT))
    assert all(any(u.startswith("TT") for u in e.unchecked) for e in result.elements)


def test_imposed_rating_and_section_are_kept() -> None:
    motor = Load("Motor", "TD1", 15_000, 0.85, 3, 60, C, rated_current_a=40, section_mm2=16)
    result = design_project(project(loads=(motor,)))
    element = result.element("Motor")
    assert element.device is not None and element.device.rating_a == 40
    assert element.section_mm2 == 16


def test_imposed_section_too_small_is_refused_with_its_downstream() -> None:
    td1 = Board("TD1", "TGBT", 40, C, diversity_factor=0.8, section_mm2=1.5)
    result = design_project(project(boards=(BOARDS[0], td1)))
    assert result.element("TD1").refused is not None
    assert "upstream" in (result.element("Motor").refused or "")
    assert result.element("Pump").refused is None
    assert not result.compliant


def test_curve_b_trips_at_5_in() -> None:
    load = Load("Lighting", "TD1", 2_000, 0.9, 1, 30, B1, use="lighting", curve=Curve.B)
    element = design_project(project(loads=(load,))).element("Lighting")
    assert element.device is not None and element.device.trip_current_a == 50


@pytest.mark.parametrize(
    "boards",
    [
        (Board("A", "B", 10, C), Board("B", "A", 10, C)),
        (Board("A", "missing", 10, C),),
        (Board("A", None, 10, C), Board("A", None, 10, C)),
    ],
)
def test_structure_errors(boards: tuple[Board, ...]) -> None:
    load = Load("L", "A", 1_000, 0.9, 1, 10, B1)
    with pytest.raises(InvalidInputError):
        design_project(project(boards=boards, loads=(load,)))


def test_board_without_load_is_refused() -> None:
    with pytest.raises(InvalidInputError):
        design_project(project(boards=(Board("A", None, 10, C),), loads=()))


def test_voltage_drop_raises_the_cable_that_saves_most_per_copper() -> None:
    # A long lighting circuit behind a feeder: raising the shared 40 m feeder
    # one step costs less copper than raising the 120 m final circuit twice.
    loads = (
        Load("Lighting", "TD1", 2_000, 0.9, 1, 120, B1, use="lighting"),
        Load("Sockets", "TD1", 3_500, 0.9, 1, 25, B1),
        Load("AC", "TD1", 7_000, 0.85, 3, 35, C),
    )
    result = design_project(project(loads=loads))
    td1 = result.element("TD1")
    lighting = result.element("Lighting")
    assert [c.key for c in td1.corrections] == ["section_raised_voltage_drop"]
    assert lighting.drop_from_origin_percent is not None
    assert lighting.drop_from_origin_percent <= 6
    assert result.compliant


def test_short_circuit_length_is_checked_in_every_earthing_system() -> None:
    result = design_project(
        project(earthing=Earthing.TT, rcd_residual_current_a=0.03, earth_resistance_ohm=30)
    )
    pump = result.element("Pump")
    assert any(c.key == "sc_length" and c.compliant for c in pump.checks)
    assert pump.max_length_m is None  # the TN check does not apply in TT
    assert "section_raised_short_circuit" in [c.key for c in pump.corrections]


def test_selectivity_is_reported_against_the_board_feeder() -> None:
    result = design_project(project())
    lighting = result.element("Lighting")
    assert lighting.selectivity is not None
    assert lighting.selectivity.upstream == "TD1"
    # C10 under C40: current-based, limited to the upstream lowest threshold 5 × 40 A
    assert lighting.selectivity.method == "current"
    assert lighting.selectivity.limit_a == 200
    assert result.element("TGBT").selectivity is None


def test_third_harmonics_size_on_the_neutral_current() -> None:
    plain = design_project(project()).element("Motor")
    loaded = Laying("C", third_harmonic_percent=50)
    motor = Load("Motor", "TD1", 15_000, 0.85, 3, 60, loaded)
    harmonic = design_project(project(loads=(motor,))).element("Motor")
    assert harmonic.iz_a is not None and plain.iz_a is not None
    assert harmonic.section_mm2 is not None and plain.section_mm2 is not None
    assert harmonic.section_mm2 >= plain.section_mm2
    # above 45 %, the neutral current 3 · 50 % · In governs (Annex E)
    assert harmonic.iz_a >= 1.5 * 32 - 1e-6


def test_harmonics_on_a_single_phase_load_are_refused() -> None:
    lighting = Load("Lighting", "TD1", 2_000, 0.9, 1, 30, Laying("B1", third_harmonic_percent=20))
    result = design_project(project(loads=(lighting,)))
    assert result.element("Lighting").refused is not None


def test_motor_starting_drop_needs_the_engineer_data() -> None:
    motor = Load("Motor", "TD1", 15_000, 0.85, 3, 60, C, curve=Curve.D, starting_current_ratio=6)
    element = design_project(project(loads=(motor,))).element("Motor")
    assert element.starting_drop_percent is None
    assert "motor starting: cos φ at start needed" in element.unchecked


def test_motor_starting_drop_by_superposition() -> None:
    base = Load("Motor", "TD1", 15_000, 0.85, 3, 60, C, curve=Curve.D)
    running = design_project(project(loads=(base,))).element("Motor")
    motor = replace(
        base,
        starting_current_ratio=6,
        starting_power_factor=0.35,
        starting_drop_limit_percent=10,
    )
    element = design_project(project(loads=(motor,))).element("Motor")
    assert element.starting_drop_percent is not None
    assert running.drop_from_origin_percent is not None
    # far above the running drop, and the check is reported against the limit
    assert element.starting_drop_percent > 2 * running.drop_from_origin_percent
    check = next(c for c in element.checks if c.key == "starting_drop")
    assert check.compliant
    assert element.starting_drop_percent <= 10
    tight = design_project(project(loads=(replace(motor, starting_drop_limit_percent=6),))).element(
        "Motor"
    )
    assert tight.starting_drop_percent is not None and tight.starting_drop_percent <= 6
    raised = [
        c.key
        for name in ("Motor", "TD1", "TGBT")
        for c in design_project(project(loads=(replace(motor, starting_drop_limit_percent=6),)))
        .element(name)
        .corrections
    ]
    assert "section_raised_starting_drop" in raised


def test_motor_starting_drop_matches_the_hand_calculation() -> None:
    from elec_engine.calculations.design_current import SystemType
    from elec_engine.standards.iec.voltage_drop import check_voltage_drop

    motor = Load(
        "Motor",
        "TGBT",
        15_000,
        0.85,
        3,
        60,
        C,
        curve=Curve.D,
        starting_current_ratio=6,
        starting_power_factor=0.35,
    )
    boards = (Board("TGBT", None, 0, E),)
    element = design_project(project(boards=boards, loads=(motor,))).element("Motor")
    assert element.section_mm2 is not None and element.ib_a is not None
    expected = check_voltage_drop(
        6 * element.ib_a,
        60,
        400,
        SystemType.THREE_PHASE,
        "copper",
        element.section_mm2,
        0.35,
        "B: supplied from a private LV supply",
        "other uses",
    ).drop.percent.value
    assert element.starting_drop_percent == pytest.approx(expected)


def test_summary_adds_active_and_reactive_power_separately() -> None:
    result = design_project(project(target_power_factor=0.95))
    s = result.summary
    assert s is not None
    td1_p = 0.8 * (2_000 + 3_500 + 15_000)
    td1_q = 0.8 * (
        2_000 * math.tan(math.acos(0.9))
        + 3_500 * math.tan(math.acos(0.9))
        + 15_000 * math.tan(math.acos(0.85))
    )
    p = (td1_p + 30_000) / 1000
    q = (td1_q + 30_000 * math.tan(math.acos(0.85))) / 1000
    assert s.active_kw == pytest.approx(p)
    assert s.reactive_kvar == pytest.approx(q)
    assert s.power_factor == pytest.approx(p / math.hypot(p, q))
    assert s.transformer_loading_percent == pytest.approx(100 * math.hypot(p, q) / 630)
    assert s.transformer_rating_needed_kva == 63
    assert s.compensation_kvar == pytest.approx(
        p * (math.tan(math.acos(s.power_factor)) - math.tan(math.acos(0.95)))
    )
    assert s.resonance_order is not None and s.resonance_order > 20


def test_overloaded_transformer_is_not_compliant() -> None:
    small = Source(20_000, 14_434, 11_547, 50_000, 410, 4, 1_100)
    result = design_project(project(supply=small))
    assert result.summary is not None
    assert result.summary.transformer_loading_percent > 100
    assert not result.compliant


LADDER = Laying(
    "E",
    insulation="XLPE",
    grouping_arrangement="5. single layer on ladder support or cleats (methods E, F)",
)
BIG = Load("Compressor", "TGBT", 400_000, 0.85, 3, 60, LADDER)
LARGE = (replace(BOARDS[0], laying=LADDER), BOARDS[1])


def test_large_circuit_goes_to_cables_in_parallel_counted_as_a_group() -> None:
    result = design_project(project(boards=LARGE, loads=(*LOADS, BIG)))
    big = result.element("Compressor")
    assert big.device is not None and big.section_mm2 is not None
    assert big.parallel == 2
    assert big.section_mm2 <= 240
    one = select_section(
        big.device.rating_a / 2, replace(LADDER, circuits_in_group=2).installation(3)
    )
    assert big.section_mm2 == one.cross_section_mm2
    assert big.iz_a == pytest.approx(2 * one.capacity.value)
    sc = short_circuit_max_length(big.section_mm2, big.device.trip_current_a, "copper", 230)
    assert big.short_circuit_max_length_m == pytest.approx(2 * sc.value)
    pe = simplified_pe_section(big.section_mm2).value
    tn = tn_max_length(
        big.section_mm2, 2 * pe, big.device.trip_current_a, parallel_phase_conductors=2
    )
    assert big.max_length_m == pytest.approx(tn.value)
    drop = check_voltage_drop(
        (big.ib_a or 0) / 2,
        60,
        400,
        SystemType.THREE_PHASE,
        "copper",
        big.section_mm2,
        0.85,
        "B: supplied from a private LV supply",
        "other uses",
    )
    assert big.drop_percent == pytest.approx(drop.drop.percent.value)
    assert any("parallel cables" in note for note in big.unchecked)


def test_without_an_arrangement_no_parallel_is_assumed() -> None:
    single = replace(LADDER, grouping_arrangement=None)
    alone = replace(BIG, power_w=330_000, laying=single)
    big = design_project(project(boards=LARGE, loads=(*LOADS, alone))).element("Compressor")
    assert big.parallel == 1
    assert big.section_mm2 is not None and big.section_mm2 > 240
    assert "conventional method not given above 240 mm²" in big.unchecked
    too_big = replace(BIG, laying=single)
    refused = design_project(project(boards=LARGE, loads=(*LOADS, too_big)))
    reason = refused.element("Compressor").refused
    assert reason is not None and "2 cables in parallel" in reason


def test_imposed_cables_in_parallel() -> None:
    kept = replace(BIG, parallel_cables=3, section_mm2=185)
    big = design_project(project(boards=LARGE, loads=(*LOADS, kept))).element("Compressor")
    assert (big.parallel, big.section_mm2) == (3, 185)
    small = replace(BIG, parallel_cables=2, section_mm2=95)
    refused = design_project(project(boards=LARGE, loads=(*LOADS, small))).element("Compressor")
    assert refused.refused is not None and "2 × 95 mm²" in refused.refused


def test_raising_a_long_circuit_can_add_a_cable_in_parallel() -> None:
    far = replace(BIG, length_m=400)
    big = design_project(project(boards=LARGE, loads=(*LOADS, far))).element("Compressor")
    assert big.parallel > 2
    assert big.compliant
    assert any(" × " in dict(c.params)["to"] for c in big.corrections)


def test_lower_magnetic_setting_is_offered_instead_of_copper() -> None:
    far = replace(BIG, length_m=150)
    big = design_project(project(boards=LARGE, loads=(*LOADS, far))).element("Compressor")
    assert (big.parallel, big.section_mm2) == (3, 185)  # raised for protection
    alternative = next(c for c in big.corrections if c.key == "alternative_magnetic_setting")
    params = dict(alternative.params)
    assert params["section"] == "2 × 150"
    ia = 1.2 * int(params["im"])
    sc = short_circuit_max_length(150, ia, "copper", 230).value * 2
    pe = simplified_pe_section(150).value
    tn = tn_max_length(150, 2 * pe, ia, parallel_phase_conductors=2).value
    assert min(sc, tn) >= 150
    assert min(sc, tn) * ia / (ia + 1.2) < 150  # the largest whole setting
    assert big.ib_a is not None and int(params["im"]) > big.ib_a


def test_lower_curve_is_offered_but_never_for_a_motor_start() -> None:
    motor = design_project(project()).element("Motor")
    assert motor.device is not None and motor.device.curve == "C"
    alternative = next(c for c in motor.corrections if c.key == "alternative_curve")
    assert dict(alternative.params) == {"section": "4", "curve": "B"}
    ia = 5 * motor.device.rating_a
    assert short_circuit_max_length(4, ia, "copper", 230).value >= 60
    assert tn_max_length(4, 4, ia).value >= 60
    started = replace(LOADS[2], starting_current_ratio=6)
    loads = (*LOADS[:2], started, LOADS[3])
    motor = design_project(project(loads=loads)).element("Motor")
    assert all(not c.key.startswith("alternative_") for c in motor.corrections)


def test_no_alternative_when_the_smaller_section_breaks_the_voltage_drop() -> None:
    far = replace(BIG, length_m=400)
    big = design_project(project(boards=LARGE, loads=(*LOADS, far))).element("Compressor")
    assert all(not c.key.startswith("alternative_") for c in big.corrections)


def test_no_lower_curve_on_a_board_feeder() -> None:
    boards = (Board("TGBT", None, 10, E), Board("TD", "TGBT", 60, E, diversity_factor=0.8))
    loads = (
        Load("Lathe", "TD", 15_000, 0.85, 3, 40, C),
        Load("Compressor", "TD", 22_000, 0.85, 3, 30, C),
    )
    td = design_project(project(boards=boards, loads=loads)).element("TD")
    keys = [c.key for c in td.corrections]
    assert keys == ["section_raised_short_circuit"]  # copper, not curve B upstream


def test_board_balance_adds_p_and_q_after_diversity() -> None:
    result = design_project(project())
    td1 = result.element("TD1")
    loads = [x for x in LOADS if x.board == "TD1"]
    p = 0.8 * sum(x.power_w for x in loads) / 1000
    q = 0.8 * sum(x.power_w * math.tan(math.acos(x.power_factor)) for x in loads) / 1000
    assert td1.active_kw == pytest.approx(p)
    assert td1.reactive_kvar == pytest.approx(q)
    assert td1.apparent_kva == pytest.approx(math.hypot(p, q))
    assert result.element("Lighting").apparent_kva is None


def _singles(*phases: str | None) -> tuple[Load, ...]:
    return tuple(
        Load(f"S{i}", "TD1", 3_000, 0.9, 1, 20, B1, phase=ph) for i, ph in enumerate(phases)
    )


def test_single_phase_loads_are_spread_over_the_three_phases() -> None:
    result = design_project(project(loads=_singles(None, None, None)))
    assert sorted(result.element(f"S{i}").phase or "" for i in range(3)) == ["L1", "L2", "L3"]
    assert all(result.element(f"S{i}").phase_assigned for i in range(3))
    td1 = result.element("TD1")
    one = 3_000 / (230 * 0.9)
    assert td1.phase_currents_a == pytest.approx((0.8 * one,) * 3)
    assert td1.ib_a == pytest.approx(0.8 * one)
    assert td1.neutral_current_a == pytest.approx(0, abs=1e-9)


def test_imposed_phases_load_one_phase_and_the_neutral() -> None:
    result = design_project(project(loads=_singles("L1", "L1", "L1")))
    one = 3_000 / (230 * 0.9)
    td1 = result.element("TD1")
    assert td1.phase_currents_a == pytest.approx((0.8 * 3 * one, 0, 0))
    assert td1.ib_a == pytest.approx(0.8 * 3 * one)
    assert td1.neutral_current_a == pytest.approx(0.8 * 3 * one)
    assert not result.element("S0").phase_assigned
    # The worst phase adds |Z| · IN · L / U0 to the balanced drop.
    assert td1.section_mm2 is not None and td1.ib_a is not None
    balanced = check_voltage_drop(
        td1.ib_a,
        40,
        400,
        SystemType.THREE_PHASE,
        "copper",
        td1.section_mm2,
        0.9,
        "B: supplied from a private LV supply",
        "other uses",
    ).drop.percent.value
    rho1 = load_table("iec_60364_5_52.voltage_drop_resistivity").lookup(conductor_material="copper")
    r = rho1 * 1000 / td1.section_mm2  # Ω/km
    neutral = math.hypot(r, 0.08) * td1.ib_a * 0.040 / 230 * 100
    assert td1.drop_percent == pytest.approx(balanced + neutral, rel=1e-3)


def test_phase_is_refused_for_a_three_phase_load_or_an_unknown_phase() -> None:
    three = replace(LOADS[2], phase="L1")
    with pytest.raises(InvalidInputError):
        design_project(project(loads=(*LOADS[:2], three, LOADS[3])))
    with pytest.raises(InvalidInputError):
        design_project(project(loads=_singles("L4")))


def test_neutral_above_the_phases_sizes_the_feeder() -> None:
    # Resistive load on L1 (0°), a cos φ 0.5 load on L2 (−120° − 60°): the
    # currents are 60° apart and the neutral carries √3 times each.
    current = 4_000 / 230
    loads = (
        Load("Heater", "TD1", 4_000, 1.0, 1, 20, B1, phase="L2"),
        Load("Ballast", "TD1", 2_000, 0.5, 1, 20, B1, phase="L1"),
    )
    td1 = design_project(project(loads=loads)).element("TD1")
    assert td1.neutral_current_a == pytest.approx(0.8 * math.sqrt(3) * current)
    assert td1.phase_currents_a is not None and td1.neutral_current_a is not None
    assert td1.neutral_current_a > max(td1.phase_currents_a)
    assert td1.ib_a == pytest.approx(td1.neutral_current_a)
    assert any(c.key == "neutral_current" and c.compliant for c in td1.checks)


def test_arc_flash_at_a_board_uses_its_maximum_ik() -> None:
    data = ArcFlashInput(Electrodes.VCB, 32, 609.6, 60, 250, Enclosure(508, 508, 508))
    boards = (BOARDS[0], replace(BOARDS[1], arc_flash=data))
    result = design_project(project(boards=boards))
    td1 = result.element("TD1")
    assert td1.arc_flash is not None and td1.arc_flash_refused is None
    assert td1.ik3_max_a is not None
    alone = ieee1584_arc_flash(
        410, td1.ik3_max_a / 1000, 32, 609.6, Electrodes.VCB, 60, 250, Enclosure(508, 508, 508)
    )
    assert td1.arc_flash.incident_energy.value == pytest.approx(alone.incident_energy.value)
    assert td1.arc_flash_ik_case == "max"
    assert td1.arc_flash_durations_ms == (60, 250)
    assert not td1.arc_flash_durations_derived
    assert result.element("TGBT").arc_flash is None


def test_arc_flash_durations_derived_from_a_c_curve_mcb() -> None:
    # TD1 is fed by a C40 MCB (instantaneous from 400 A); the arcing currents
    # are above it at both Ik, so IEC 60898-1 bounds the clearing time to 0.1 s.
    data = ArcFlashInput(Electrodes.VCB, 32, 609.6, enclosure=Enclosure(508, 508, 508))
    boards = (BOARDS[0], replace(BOARDS[1], arc_flash=data))
    result = design_project(project(boards=boards))
    td1 = result.element("TD1")
    assert td1.device is not None and td1.device.kind == "mcb" and td1.device.curve == "C"
    assert td1.arc_flash is not None
    assert td1.arc_flash_durations_ms == (100, 100)
    assert td1.arc_flash_durations_derived
    assert td1.arc_flash.energy_at_reduced_current is not None
    assert any("9.10.2" in s.locator for s in result.sources)


def test_arc_flash_duration_not_derived_for_an_adjustable_breaker() -> None:
    data = ArcFlashInput(Electrodes.VCB, 32, 609.6, enclosure=Enclosure(508, 508, 508))
    boards = (BOARDS[0], replace(BOARDS[1], magnetic_setting_a=400, arc_flash=data))
    td1 = design_project(project(boards=boards)).element("TD1")
    assert td1.device is not None and td1.device.kind == "adjustable"
    assert td1.arc_flash is None
    assert td1.arc_flash_refused is not None and "clearing time" in td1.arc_flash_refused


def test_arc_flash_refusal_stays_on_the_board() -> None:
    data = ArcFlashInput(Electrodes.VCB, 32, 609.6, 60)  # no enclosure
    boards = (replace(BOARDS[0], arc_flash=data), BOARDS[1])
    tgbt = design_project(project(boards=boards)).element("TGBT")
    assert tgbt.arc_flash is None
    assert tgbt.arc_flash_refused is not None and "enclosure" in tgbt.arc_flash_refused
    assert tgbt.compliant


def test_backup_generator_checks_loading_and_tripping() -> None:
    gen = Generator("TGBT", 100_000, 3 * 144.3)  # 100 kVA, sustained Ik = 3 In
    result = design_project(project(generator=gen))
    tgbt = result.element("TGBT")
    loading = next(c for c in tgbt.checks if c.key == "generator_loading")
    assert loading.compliant
    assert tgbt.backup_ik3_min_a is not None
    # At the generator terminals: cmin · Ik sustained (cmin = 0.95 for LV)
    assert tgbt.backup_ik3_min_a == pytest.approx(0.95 * 3 * 144.3, rel=1e-3)
    pump = result.element("Pump")  # 30 kW, 250 m: far below the instantaneous trip
    trip = next(c for c in pump.checks if c.key == "backup_fault_trip")
    assert not trip.compliant and not pump.compliant
    lighting = result.element("Lighting")  # single-phase: needs x0 and x2
    assert all(c.key != "backup_fault_trip" for c in lighting.checks)
    assert any("phase-to-neutral" in u for u in lighting.unchecked)


def test_generator_too_small_is_flagged_and_unknown_board_refused() -> None:
    small = design_project(project(generator=Generator("TGBT", 20_000, 100)))
    assert not next(
        c for c in small.element("TGBT").checks if c.key == "generator_loading"
    ).compliant
    with pytest.raises(InvalidInputError, match="unknown board"):
        design_project(project(generator=Generator("TGBT-S", 100_000, 400)))


SOCKETS_25 = "sockets 16 A on 2.5 mm²"
DWELLING = (
    Load("Lights", "TD1", 300, 1.0, 1, 15, B1, use="lighting", dwelling_circuit="lighting"),
    Load("Plugs", "TD1", 1_500, 1.0, 1, 20, B1, dwelling_circuit=SOCKETS_25, points=10),
    Load("Plugs2", "TD1", 1_500, 1.0, 1, 20, B1, dwelling_circuit=SOCKETS_25),
    Load("Motor", "TD1", 15_000, 0.85, 3, 60, C),
)


def test_nf_dwelling_rules_floor_the_section_and_check_breaker_and_points() -> None:
    result = design_project(project(loads=DWELLING, standard="nf_c_15_100"))
    plugs = result.element("Plugs")
    # 1.5 kW needs far less than 2.5 mm² by current-carrying capacity: the
    # dwelling rule sets the floor.
    assert plugs.section_mm2 == 2.5
    keys = {c.key: c for c in plugs.checks}
    assert keys["dwelling_section"].compliant
    assert keys["dwelling_breaker"].compliant
    assert keys["dwelling_points"].compliant
    assert keys["dwelling_points"].requirement == "≤ 12"
    lights = result.element("Lights")
    assert lights.section_mm2 is not None and lights.section_mm2 >= 1.5
    assert all(c.key != "dwelling_points" for c in lights.checks)  # no tabulated limit
    plugs2 = result.element("Plugs2")
    assert any(u == "dwelling circuit: number of points to give" for u in plugs2.unchecked)
    # NF voltage drop limits: Table 52W, same values as IEC Table G.52.1.
    assert lights.drop_limit_percent == 6.0  # private LV supply, lighting
    assert any("52W" in str(s) for s in result.sources)


def test_nf_dwelling_breaker_and_points_over_the_limit_fail() -> None:
    over = (
        replace(DWELLING[1], rated_current_a=25, points=13),
        *DWELLING[2:],
    )
    plugs = design_project(project(loads=over, standard="nf_c_15_100")).element("Plugs")
    keys = {c.key: c for c in plugs.checks}
    assert not keys["dwelling_breaker"].compliant
    assert not keys["dwelling_points"].compliant
    assert not plugs.compliant


def test_dwelling_circuit_needs_nf_standard_and_a_known_type() -> None:
    with pytest.raises(InvalidInputError, match="choose that standard"):
        design_project(project(loads=DWELLING))
    bad = (replace(DWELLING[0], dwelling_circuit="sauna"), *DWELLING[1:])
    with pytest.raises(InvalidInputError, match="Unknown dwelling circuit"):
        design_project(project(loads=bad, standard="nf_c_15_100"))
    with pytest.raises(InvalidInputError, match="Standard"):
        design_project(project(standard="bs"))


def test_nf_unconfirmed_dwelling_limit_is_reported_unchecked(
    unconfirm: Callable[[str, str], None],
) -> None:
    unconfirm("nf_c_15_100.dwelling_min_section", "electric vehicle charging point 32 A")
    ev = Load(
        "EV", "TD1", 7_000, 1.0, 1, 20, B1, dwelling_circuit="electric vehicle charging point 32 A"
    )
    element = design_project(project(loads=(ev, DWELLING[3]), standard="nf_c_15_100")).element("EV")
    assert any(
        u == "dwelling circuit: minimum section not confirmed by two sources"
        for u in element.unchecked
    )


def test_transformers_in_parallel_raise_ik_max_and_keep_ik_min_on_those_in_service() -> None:
    single = design_project(project())
    double = design_project(project(transformers=2, transformers_min_in_service=1))
    one, two = single.element("TGBT"), double.element("TGBT")
    assert (
        one.ik3_max_a and two.ik3_max_a and two.ik3_max_a > 1.2 * one.ik3_max_a
    )  # TGBT is 10 m away
    assert two.ik3_min_a == pytest.approx(one.ik3_min_a)  # one unit left in service
    # Two units of 630 kVA, both in service: the same as one unit of 1260 kVA.
    both = design_project(project(transformers=2)).element("TGBT")
    big = replace(SUPPLY, transformer_power_va=1_260_000, transformer_losses_w=13_000)
    equivalent = design_project(project(supply=big)).element("TGBT")
    assert both.ik3_min_a == pytest.approx(equivalent.ik3_min_a)
    assert both.ik3_max_a == pytest.approx(equivalent.ik3_max_a)
    assert any("parallel" in u for u in two.unchecked)
    assert double.summary is not None and single.summary is not None
    assert double.summary.transformer_loading_percent == pytest.approx(
        single.summary.transformer_loading_percent
    )
    assert design_project(project(transformers=2)).summary.transformer_loading_percent == (  # type: ignore[union-attr]
        pytest.approx(single.summary.transformer_loading_percent / 2)
    )


def test_transformer_counts_are_checked() -> None:
    with pytest.raises(InvalidInputError, match="1 to 4"):
        design_project(project(transformers=5))
    with pytest.raises(InvalidInputError, match="left in service"):
        design_project(project(transformers=2, transformers_min_in_service=3))


def test_ups_on_battery_checks_loading_tripping_and_hold_time() -> None:
    # 40 kVA UPS on TD1, inverter limit 2.5 In for 100 ms (data sheet)
    rated = 40_000 / (math.sqrt(3) * 400)
    ups = Ups("TD1", 40_000, 2.5 * rated, sc_duration_ms=100)
    result = design_project(project(ups=ups))
    td1 = result.element("TD1")
    loading = next(c for c in td1.checks if c.key == "ups_loading")
    assert loading.compliant
    assert td1.ups_ik_min_a == pytest.approx(2.5 * rated)
    lighting = result.element("Lighting")  # single-phase: phase-to-neutral loop
    assert lighting.ups_ik_min_a is not None and lighting.ups_ik_min_a < 2.5 * rated
    trip = next(c for c in lighting.checks if c.key == "ups_fault_trip")
    assert trip.value.startswith("I1 min")
    assert trip.compliant == (lighting.ups_ik_min_a >= lighting.device.trip_current_a)  # type: ignore[union-attr]
    motor = result.element("Motor")  # 15 kW, C curve: Ia far above the inverter limit
    assert not next(c for c in motor.checks if c.key == "ups_fault_trip").compliant
    assert all(c.key != "ups_hold_time" for c in motor.checks)
    assert "Pump" not in [e.name for e in result.elements if e.ups_ik_min_a is not None]


def test_ups_hold_time_is_checked_only_with_a_reliable_bound() -> None:
    small = Load("Desk", "TD1", 500, 0.9, 1, 10, B1, curve=Curve.B)
    loads = (*LOADS, small)
    rated = 40_000 / (math.sqrt(3) * 400)
    short = design_project(project(loads=loads, ups=Ups("TD1", 40_000, 2.5 * rated, 50)))
    desk = short.element("Desk")
    hold = next(c for c in desk.checks if c.key == "ups_hold_time")
    assert not hold.compliant  # 50 ms < the 100 ms bound of a B curve
    unknown = design_project(project(loads=loads, ups=Ups("TD1", 40_000, 2.5 * rated)))
    assert any(u.startswith("UPS: the inverter") for u in unknown.element("Desk").unchecked)
    with pytest.raises(InvalidInputError, match="unknown board"):
        design_project(project(ups=Ups("X", 40_000, 150)))


def _catalogue() -> tuple[CatalogueDevice, ...]:
    mcbs = [
        CatalogueDevice("Maker", f"C{r:g}-{icn}", "mcb", r, icn, curve="C", poles=p)
        for r in (6, 10, 13, 16, 20, 25, 32, 40, 50, 63, 80, 100, 125)
        for icn in (6, 10, 25)
        for p in (2, 4)
    ]
    mccb = CatalogueDevice("Maker", "MCCB250-36", "adjustable", 250, 36, ir_min_a=100)
    return (*mcbs, mccb)


def test_catalogue_picks_the_leanest_reference_with_enough_breaking_capacity() -> None:
    result = design_project(project(catalogue=_catalogue()))
    for element in result.elements:
        ref = element.reference
        assert ref is not None and element.device is not None
        needed = element.device.breaking_capacity_needed_a
        assert needed is not None and ref.breaking_capacity_ka * 1000 >= needed
        check = next(c for c in element.checks if c.key == "breaking_capacity")
        assert check.compliant and ref.reference in check.value
        if element.device.kind == "mcb":
            assert ref.rating_a == element.device.rating_a
            # The leanest capacity that holds the fault level is taken.
            assert ref.breaking_capacity_ka == min(c for c in (6, 10, 25) if c * 1000 >= needed)
    lighting = result.element("Lighting")
    assert lighting.reference is not None and lighting.reference.poles == 2
    motor = result.element("Motor")
    assert motor.reference is not None and motor.reference.poles == 4


def test_catalogue_without_a_fitting_reference_is_reported() -> None:
    only_b = (CatalogueDevice("Maker", "B16", "mcb", 16, 6, curve="B"),)
    lighting = design_project(project(catalogue=only_b)).element("Lighting")
    assert lighting.reference is None
    assert any(u.startswith("catalogue: no reference matches") for u in lighting.unchecked)
    with pytest.raises(InvalidInputError, match="curve B, C or D"):
        design_project(project(catalogue=(CatalogueDevice("M", "X", "mcb", 16, 6),)))


# -- asynchronous motors feeding the fault (IEC 60909-0)


def _motor(board: str, ratio: float | None = 7, phases: int = 3) -> Load:
    return Load(
        "M", board, 110_000, 0.86, phases, 5, C, curve=Curve.D, starting_current_ratio=ratio
    )


def test_a_motor_adds_close_to_its_locked_rotor_current_at_its_board() -> None:
    without = design_project(
        project(boards=BOARDS[:1], loads=(replace(_motor("TGBT"), starting_current_ratio=None),))
    )
    with_motor = design_project(project(boards=BOARDS[:1], loads=(_motor("TGBT"),)))
    before, after = without.element("TGBT"), with_motor.element("TGBT")
    assert before.ik3_max_a is not None and after.ik3_max_a is not None
    assert before.ik3_motors_a is None
    rated = 110_000 / (math.sqrt(3) * 400 * 0.86)
    bound = 1.1 * 7 * rated  # c · ILR: the motor alone, without its cable
    added = after.ik3_max_a - before.ik3_max_a
    assert after.ik3_motors_a == pytest.approx(added)
    # behind 5 m of cable and added as phasors: a little less than c · ILR
    assert 0.85 * bound < added < bound
    # the minimum current is left without motors
    assert after.ik3_min_a == pytest.approx(before.ik3_min_a)
    # the breaking capacity needed follows the maximum current
    device = with_motor.element("M").device
    assert device is not None and device.breaking_capacity_needed_a == pytest.approx(
        after.ik3_max_a
    )


def test_a_motor_on_a_sub_board_feeds_every_board_upstream() -> None:
    result = design_project(project(loads=(_motor("TD1"),)))
    bound = 1.1 * 7 * 110_000 / (math.sqrt(3) * 400 * 0.86)
    for name in ("TD1", "TGBT"):
        added = result.element(name).ik3_motors_a
        # what the motor adds stays below c · ILR (phasors, cables in between)
        assert added is not None and 0 < added < bound


def test_only_three_phase_motors_given_id_in_feed_the_fault() -> None:
    single = replace(_motor("TGBT"), power_w=3_000, phases=1)
    for load in (_motor("TGBT", ratio=None), single):
        result = design_project(project(boards=BOARDS[:1], loads=(load,)))
        assert result.element("TGBT").ik3_motors_a is None


# -- residual current device instead of copper for the TN length


def test_an_rcd_is_offered_instead_of_copper_added_for_the_tn_length() -> None:
    pump = design_project(project()).element("Pump")
    assert pump.section_mm2 == 70 and pump.device is not None
    rcd = next(c for c in pump.corrections if c.key == "alternative_rcd")
    params = dict(rcd.params)
    assert params["section"] == "50" and params["idn"] == "300"
    ia = pump.device.trip_current_a
    # at 50 mm² the breaker still clears the minimum short circuit...
    assert short_circuit_max_length(50, ia, "copper", 230).value >= 250
    # ...but the conventional TN length is too short: only the RCD fits
    tn = tn_max_length(50, simplified_pe_section(50).value, ia).value
    assert tn < 250
    assert int(params["fault"]) == round(ia * tn / 250)
    assert int(params["fault"]) >= 7 * 0.3


def test_no_rcd_variant_outside_tn_or_when_copper_was_added_for_short_circuits() -> None:
    tt = design_project(project(earthing=Earthing.TT)).element("Pump")
    assert all(c.key != "alternative_rcd" for c in tt.corrections)
    motor = design_project(project()).element("Motor")  # raised for the short circuit alone
    assert all(c.key != "alternative_rcd" for c in motor.corrections)
