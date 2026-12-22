import math

import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.reports.guided import (
    GuidedRequest,
    GuidedResult,
    Known,
    Needs,
    Origin,
    Place,
    Receiver,
    size_circuit,
)


def solve(**changes: object) -> GuidedResult:
    base: dict[str, object] = {
        "known": Known.CURRENT,
        "value": 12.0,
        "phases": 1,
        "voltage_v": 230.0,
        "length_m": 20.0,
        "place": Place.SURFACE,
    }
    result = size_circuit(GuidedRequest(**{**base, **changes}))  # type: ignore[arg-type]
    assert isinstance(result, GuidedResult)
    return result


def keys(messages: object) -> list[str]:
    return [m.key for m in messages]  # type: ignore[attr-defined]


def test_four_ways_to_describe_the_same_load() -> None:
    # 400 V, 20 A, cos φ 0.8, η 0.9: S = 13 856 VA, P = 11 085 W, Pu = 9 977 W
    s = math.sqrt(3) * 400 * 20
    common = {"phases": 3, "voltage_v": 400.0, "power_factor": 0.8}
    for known, value in (
        (Known.CURRENT, 20),
        (Known.APPARENT, s),
        (Known.ACTIVE, s * 0.8),
        (Known.USEFUL, s * 0.8 * 0.9),
    ):
        result = solve(known=known, value=value, efficiency=0.9, **common)
        assert result.current.value == pytest.approx(20)
        assert (result.rating_a, result.section_mm2) == (20, solve(value=20, **common).section_mm2)


def test_known_circuit_by_hand() -> None:
    # 12 A, C13, method C, PVC, 2 loaded: 1.5 mm² carries 19.5 A.
    # R = 0.0225 · 1000 / 1.5 = 15 Ω/km: ΔU = 2 · 12 · 0.02 · 15 = 7.2 V = 3.13 %.
    result = solve(power_factor=1.0, earthing="TT")
    assert (result.rating_a, result.section_mm2, result.pe_mm2) == (13, 1.5, 1.5)
    assert result.capacity.value == pytest.approx(19.5)
    assert result.drop_total_percent == pytest.approx(100 * 7.2 / 230, rel=1e-3)
    assert result.compliant
    assert result.options[0].losses_w == pytest.approx(2 * 0.3 * 144)


def test_unknown_power_factor_never_understates_the_drop() -> None:
    for amps in (12.0, 60.0, 120.0):
        bound = solve(value=amps, length_m=60, earthing="TT")
        for pf in (1.0, 0.95, 0.8, 0.5):
            same = [
                o
                for o in solve(value=amps, length_m=60, power_factor=pf, earthing="TT").options
                if o.section_mm2 == bound.section_mm2
            ]
            assert all(o.drop_percent <= bound.drop_total_percent + 1e-9 for o in same)


def test_long_cable_is_raised_and_explained() -> None:
    result = solve(length_m=100)
    assert result.section_mm2 > 1.5
    assert result.reasons
    lower = result.options[0]
    assert lower.section_mm2 < result.section_mm2 and not lower.compliant
    assert result.max_length_m >= 100


def test_max_length_is_the_real_limit() -> None:
    result = solve(value=20, length_m=30)
    just = solve(value=20, length_m=result.max_length_m * 0.999)
    beyond = solve(value=20, length_m=result.max_length_m * 1.01)
    assert just.section_mm2 == result.section_mm2
    assert beyond.section_mm2 > result.section_mm2


def test_motor_from_shaft_power() -> None:
    motor = {"known": Known.USEFUL, "receiver": Receiver.MOTOR, "phases": 3, "voltage_v": 400.0}
    result = solve(value=7500, **motor)
    assert result.current.value == pytest.approx(15.5)
    assert "motor_table" in keys(result.assumptions)
    assert "motor_protection" in keys(result.advice)
    assert result.curve == "D"  # a start at 7 to 8 In would trip a C curve
    # between two sizes, the larger one
    assert solve(value=6000, **motor).current.value == pytest.approx(15.5)


@pytest.mark.parametrize(
    ("changes", "key"),
    [
        ({"value": 45_000, "phases": 3, "voltage_v": 400}, "motor_large"),
        ({"value": 1_500}, "motor_single_phase"),
        ({"value": 1_500, "phases": 3, "voltage_v": 208}, "motor_voltage"),
        ({"value": 1_500, "receiver": Receiver.OTHER}, "efficiency"),
        ({"value": 900, "known": Known.CURRENT}, "too_large"),
    ],
)
def test_asks_instead_of_guessing(changes: dict[str, object], key: str) -> None:
    base = {
        "known": Known.USEFUL,
        "phases": 1,
        "voltage_v": 230,
        "length_m": 20,
        "receiver": Receiver.MOTOR,
    }
    result = size_circuit(GuidedRequest(**{**base, **changes}))  # type: ignore[arg-type]
    assert isinstance(result, Needs)
    assert result.key == key


def test_assumptions_are_listed() -> None:
    result = solve(known=Known.ACTIVE, value=2000, place=Place.UNKNOWN)
    assert result.current.value == pytest.approx(2000 / 230 / 0.8)
    assert {"pf_prudent", "place_unknown", "earthing_unknown"} <= set(keys(result.assumptions))
    heater = solve(known=Known.ACTIVE, value=2000, receiver=Receiver.HEATING)
    assert heater.current.value == pytest.approx(2000 / 230)


def test_dwelling_rules() -> None:
    sockets = solve(value=10, receiver=Receiver.SOCKETS, dwelling=True, length_m=10)
    assert sockets.section_mm2 == 2.5  # 1.5 mm² would carry it
    assert "raised_dwelling" in keys(sockets.reasons)
    assert "rcd_sockets" in keys(sockets.advice)
    heavy = solve(value=28, receiver=Receiver.SOCKETS, dwelling=True, length_m=10)
    assert not heavy.compliant  # C32 above the 20 A allowed
    cooking = solve(value=30, receiver=Receiver.COOKING, dwelling=True, length_m=10)
    assert cooking.section_mm2 == 6 and cooking.compliant


def test_harder_conditions_never_shrink_the_cable() -> None:
    base = solve(value=30)
    for harder in (
        {"ambient_temperature_c": 50},
        {"circuits_together": 6},
        {"place": Place.UNKNOWN},
        {"length_m": 60},
        {"conductor_material": "aluminium"},
        {"upstream_drop_percent": 3},
    ):
        assert solve(value=30, **harder).section_mm2 >= base.section_mm2


def test_every_place_and_supply_works() -> None:
    for place in Place:
        for phases, voltage in ((1, 230.0), (3, 400.0)):
            for together in (1, 3, 9):
                result = solve(
                    value=25,
                    place=place,
                    phases=phases,
                    voltage_v=voltage,
                    circuits_together=together,
                )
                assert result.compliant


def test_breaking_capacity_from_the_transformer() -> None:
    # 400 kVA, 4 %, 400 V, no loss, no network impedance: X = 16 mΩ, and
    # KT = 0.95 · 1.1 / (1 + 0.6 · 0.04) = 1.0205. Ik = 1.1 · 400 / (√3 · 16.33 mΩ) = 15.56 kA.
    result = solve(origin=Origin.TRANSFORMER, transformer_kva=400, phases=3, voltage_v=400.0)
    assert result.short_circuit is not None
    assert result.short_circuit.value == pytest.approx(15.56, abs=0.02)
    assert result.breaking_capacity_ka == 20
    assert "breaking_capacity" not in result.unchecked
    assert "sc_at_transformer" in keys(result.assumptions)
    # the same board seen from a single-phase circuit
    single = solve(origin=Origin.TRANSFORMER, transformer_kva=400, voltage_v=400 / math.sqrt(3))
    assert single.short_circuit is not None
    assert single.short_circuit.value == pytest.approx(result.short_circuit.value)


def test_cable_alone_bounds_every_transformer() -> None:
    cable = {"incoming_length_m": 30, "incoming_section_mm2": 16}
    bound = solve(origin=Origin.GRID, **cable).short_circuit
    assert bound is not None
    # |Z| = 30 · (1.15 ; 0.08) mΩ = 34.6 mΩ, U = 398.4 V
    assert bound.value == pytest.approx(1.1 * 230 / 34.58, rel=1e-3)
    for kva in (50, 400, 2500):
        real = solve(origin=Origin.TRANSFORMER, transformer_kva=kva, **cable).short_circuit
        assert real is not None and real.value < bound.value


def test_marked_breaker_is_checked() -> None:
    weak = solve(origin=Origin.KNOWN, short_circuit_ka=7, breaker_capacity_ka=6)
    assert not weak.compliant and weak.breaking_capacity_ka == 10
    assert solve(origin=Origin.KNOWN, short_circuit_ka=6, breaker_capacity_ka=6).compliant
    assert solve(origin=Origin.KNOWN, short_circuit_ka=31.2).breaking_capacity_ka == 32


@pytest.mark.parametrize("origin", [Origin.UNKNOWN, Origin.GRID, Origin.TRANSFORMER, Origin.KNOWN])
def test_breaking_capacity_is_never_guessed(origin: Origin) -> None:
    result = solve(origin=origin, breaker_capacity_ka=6)
    assert result.short_circuit is None and result.breaking_capacity_ka is None
    assert "breaking_capacity" in result.unchecked


def test_above_125_a_adjustable_breaker() -> None:
    result = solve(value=180.4, phases=3, voltage_v=400.0)
    assert (result.device_kind, result.rating_a, result.curve) == ("adjustable", 181, None)


@pytest.mark.parametrize(
    "changes",
    [{"value": 0}, {"value": math.inf}, {"length_m": -1}, {"power_factor": 1.2}, {"phases": 2}],
)
def test_inputs_checked(changes: dict[str, object]) -> None:
    with pytest.raises(InvalidInputError):
        solve(**changes)
