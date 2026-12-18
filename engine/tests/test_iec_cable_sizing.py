import pytest

from elec_engine.core.errors import DisputedNormativeDataError, InvalidInputError
from elec_engine.standards.iec.cable_sizing import Installation, ProtectiveDevice, select_section


def test_reference_conditions_pick_the_table_value() -> None:
    inst = Installation("C", "copper", "XLPE", 3)
    choice = select_section(90, inst)
    assert choice.cross_section_mm2 == 16  # C, XLPE, 3 loaded: 16 mm² → 96 A
    assert choice.capacity.value == 96


def test_hot_ambient_and_grouping_reduce_the_capacity() -> None:
    inst = Installation(
        "C",
        "copper",
        "PVC",
        3,
        ambient_temperature_c=40,
        circuits_in_group=3,
        grouping_arrangement="2. single layer on wall, floor or unperforated tray (method C)",
    )
    choice = select_section(63, inst)
    # k = 0.87 (40 °C, PVC) × 0.79 (3 circuits) = 0.6873; 25 mm²: 96 × 0.6873 = 66.0 A
    assert choice.cross_section_mm2 == 25
    assert choice.capacity.value == pytest.approx(96 * 0.87 * 0.79)
    assert [f.formula for f in choice.factors] == ["k_ambient", "k_grouping"]


def test_buried_direct_with_dry_soil() -> None:
    inst = Installation("D2", "copper", "XLPE", 3, soil_thermal_resistivity_k_m_per_w=1.0)
    choice = select_section(150, inst)
    # k_ground(20 °C) = 1, k_soil(1.0, direct) = 1.5; 25 mm² Cu D2 XLPE = 107 A → 160.5 A
    assert choice.cross_section_mm2 == 25
    assert choice.capacity.value == pytest.approx(160.5)


def test_aluminium_skips_untabulated_sizes_but_stops_on_a_disputed_one() -> None:
    # Below 16 mm² no source lists aluminium (skipped); 16 mm² D2 is disputed
    # (Prysmian leaves it empty, Eupen gives 64 A), so the choice is refused.
    inst = Installation("D2", "aluminium", "XLPE", 3)
    with pytest.raises(DisputedNormativeDataError, match="disputed"):
        select_section(50, inst)


def test_unconfirmed_cells_are_refused_not_skipped() -> None:
    inst = Installation("A1", "copper", "XLPE", 3)  # A1 XLPE: single free source
    with pytest.raises(DisputedNormativeDataError):
        select_section(10, inst)


def test_inputs_outside_the_scope_are_refused() -> None:
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("E", "copper", "XLPE", 3))
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3), ProtectiveDevice.FUSE)
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3, ambient_temperature_c=37))
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3, circuits_in_group=2))
