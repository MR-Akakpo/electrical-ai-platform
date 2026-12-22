import dataclasses

import pytest

from elec_engine.calculations.off_grid import Appliance, PanelSheet, size_off_grid
from elec_engine.core.errors import InvalidInputError

HOUSE = [
    Appliance("lamps", 10, 6, 5),  # 300 Wh
    Appliance("tv", 100, 1, 4),  # 400 Wh
    Appliance("fridge", 100, 1, 10, motor=True),  # 1000 Wh
]
SHEET = PanelSheet(49.5, 41.0, 13.9, -0.0027, 10, 150, 15)


def test_by_hand() -> None:
    s = size_off_grid(HOUSE, 5, 2, "lithium", 400, ambient_temperature_c=35)
    assert s.daily_energy_wh.value == pytest.approx(1700)
    assert s.battery_energy_wh.value == pytest.approx(1888.9, abs=0.1)
    assert s.system_voltage_v == 24
    assert s.battery_ah.value == pytest.approx(1888.9 * 2 / (24 * 0.7), abs=0.1)
    # fT = 1 − 0.0039 · 35 = 0.8635; 1.2 · 1888.9 / (5 · 0.7372 · 0.8635 · 0.95 · 0.97)
    assert s.array_w.value == pytest.approx(772.8, abs=0.5)
    assert (s.panels, s.installed_w) == (2, 800)
    assert s.inverter_va.value == pytest.approx((260 + 600) / 0.8 / 2)  # the start governs
    assert s.surge_va == pytest.approx((260 + 600) / 0.8)
    assert s.controller_a.value == pytest.approx(1.25 * 800 / 24)
    assert s.battery_cable is not None and s.battery_cable.fuse_a is not None
    assert s.battery_cable.current_a <= s.battery_cable.fuse_a
    assert s.battery_cable.drop_percent <= 3


def test_guide_derating_example() -> None:
    # Guide, example 21: 330 W · 0.883 · 0.95 · 0.97 = 268.5 W (Ta 30 °C, γ −0.39 %/°C)
    s = size_off_grid(HOUSE, 5, 2, "lithium", 330, ambient_temperature_c=30)
    needed = 1.2 * s.battery_energy_wh.value / (5 * 0.97 * 0.95 * 0.8)
    assert s.array_w.value * 268.5 / 330 == pytest.approx(needed, rel=1e-3)


def test_more_prudent_than_the_school_rule() -> None:
    s = size_off_grid(HOUSE, 5, 2, "lead_acid", 400)
    assert s.array_w.value > 1700 / (0.6 * 5)


def test_layout_respects_the_controller() -> None:
    s = size_off_grid(HOUSE, 3, 3, "lithium", 400, sheet=SHEET)
    assert s.layout is not None
    assert s.layout.max_voltage_v <= 150 * 0.95
    assert s.panels == s.layout.in_series * s.layout.in_parallel
    assert s.installed_w >= s.array_w.value
    assert s.layout.voltage_ok
    assert s.layout.in_series == 2  # an even array rather than a single long cable run
    low = dataclasses.replace(SHEET, controller_max_voltage_v=50)
    with pytest.raises(InvalidInputError):
        size_off_grid(HOUSE, 3, 3, "lithium", 400, sheet=low)


def test_no_motor_leaves_the_ten_percent_margin() -> None:
    s = size_off_grid([Appliance("lamps", 10, 6, 5)], 5, 2, "lithium", 400)
    assert s.inverter_va.value == pytest.approx(1.1 * 60 / 0.8)


def test_large_system_leaves_the_cable_open() -> None:
    big = [Appliance("workshop", 30_000, 1, 5)]
    assert size_off_grid(big, 5, 2, "lithium", 400).battery_cable is None


def test_inputs_checked() -> None:
    with pytest.raises(InvalidInputError):
        size_off_grid([], 5, 2, "lithium", 400)
    with pytest.raises(InvalidInputError):
        size_off_grid(HOUSE, 0, 2, "lithium", 400)
    with pytest.raises(InvalidInputError):
        size_off_grid([Appliance("x", 10, 1, 25)], 5, 2, "lithium", 400)
