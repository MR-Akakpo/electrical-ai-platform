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


def test_aluminium_16_is_confirmed_by_two_sources() -> None:
    # D2, 16 mm² XLPE: Eupen and Siemens both give 64 A; D2 has nothing smaller.
    assert select_section(50, Installation("D2", "aluminium", "XLPE", 3)).cross_section_mm2 == 16


def test_aluminium_is_never_proposed_below_10_mm2() -> None:
    # B1 PVC: 2.5 mm² would carry 16.5 A, but no confirmed conductor resistance.
    choice = select_section(10, Installation("B1", "aluminium", "PVC", 3))
    assert choice.cross_section_mm2 == 10
    assert choice.capacity.value == 39


def test_unconfirmed_cells_are_refused_not_skipped() -> None:
    # A1 aluminium XLPE at 10 mm²: one free source only (ABB), so the
    # walk up the sections stops there instead of skipping the cell.
    inst = Installation("A1", "aluminium", "XLPE", 3)
    with pytest.raises(DisputedNormativeDataError):
        select_section(10, inst)


def test_inputs_outside_the_scope_are_refused() -> None:
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("H", "copper", "XLPE", 3))
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3), ProtectiveDevice.FUSE)  # < 16 A
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3, ambient_temperature_c=37))
    with pytest.raises(InvalidInputError):
        select_section(10, Installation("C", "copper", "XLPE", 3, circuits_in_group=2))


def test_method_f_trefoil_on_ladder_reaches_630() -> None:
    inst = Installation("F", "copper", "XLPE", 3, single_core_arrangement="trefoil")
    assert select_section(1000, inst).cross_section_mm2 == 630  # 1088 A
    grouped = Installation(
        "F",
        "copper",
        "XLPE",
        3,
        single_core_arrangement="trefoil",
        circuits_in_group=3,
        grouping_arrangement="5. single layer on ladder support or cleats (methods E, F)",
    )
    choice = select_section(400, grouped)
    # k = 0.82; 240 mm²: 607 × 0.82 = 497.7 A; 185 mm²: 510 × 0.82 = 418.2 A
    assert choice.cross_section_mm2 == 185
    assert choice.capacity.value == pytest.approx(510 * 0.82)


def test_method_e_multicore_and_g_spaced() -> None:
    assert select_section(40, Installation("E", "copper", "PVC", 3)).cross_section_mm2 == 6
    g = Installation("G", "aluminium", "PVC", 3, single_core_arrangement="flat spaced vertically")
    assert select_section(150, g).cross_section_mm2 == 50  # 152 A


def test_method_e_aluminium_16_is_confirmed_by_two_sources() -> None:
    choice = select_section(50, Installation("E", "aluminium", "XLPE", 3))
    assert (choice.cross_section_mm2, choice.capacity.value) == (16, 77)  # Eupen, ABB


def test_free_air_scope_is_checked() -> None:
    with pytest.raises(InvalidInputError, match="not tabulated"):
        select_section(100, Installation("F", "copper", "PVC", 3))
    with pytest.raises(InvalidInputError, match="method G"):
        select_section(
            100,
            Installation(
                "G",
                "copper",
                "PVC",
                3,
                single_core_arrangement="flat spaced horizontally",
                circuits_in_group=2,
                grouping_arrangement="4. single layer on perforated horizontal or vertical tray",
            ),
        )
    with pytest.raises(InvalidInputError, match="rows 1, 4 or 5"):
        select_section(
            100,
            Installation(
                "E",
                "copper",
                "PVC",
                3,
                circuits_in_group=2,
                grouping_arrangement="2. single layer on wall (method C)",
            ),
        )
    with pytest.raises(InvalidInputError, match="methods F and G only"):
        select_section(
            100, Installation("C", "copper", "PVC", 3, single_core_arrangement="trefoil")
        )


def test_gg_fuse_needs_iz_of_1_6_in_over_1_45() -> None:
    inst = Installation("C", "copper", "XLPE", 3)
    assert select_section(80, inst, ProtectiveDevice.FUSE).cross_section_mm2 == 16  # 88.3 ≤ 96
    # 90 A breaker: 16 mm²; 90 A gG fuse needs 99.3 A, so 25 mm² (119 A)
    assert select_section(90, inst).cross_section_mm2 == 16
    assert select_section(90, inst, ProtectiveDevice.FUSE).cross_section_mm2 == 25


@pytest.mark.parametrize(
    ("h", "section"),
    [(0, 6), (20, 10), (40, 10), (50, 16)],
)
def test_third_harmonic_bands(h: float, section: float) -> None:
    # 39 A, four-core PVC cable on a wall (method C), copper; capacities 41/57/76 A:
    # 0 %: 39 ≤ 41; 20 %: 39/0.86 = 45.3; 40 %: 3·0.4·39/0.86 = 54.4; 50 %: 3·0.5·39 = 58.5
    inst = Installation("C", "copper", "PVC", 3, third_harmonic_percent=h)
    choice = select_section(39, inst)
    assert choice.cross_section_mm2 == section


def test_harmonic_boundary_keeps_the_larger_requirement() -> None:
    # At exactly 33 %: phase basis 39/0.86 = 45.3 A; neutral basis 3·0.33·39/0.86 = 44.9 A
    choice = select_section(39, Installation("C", "copper", "PVC", 3, third_harmonic_percent=33))
    assert choice.cross_section_mm2 == 10
    assert choice.factors[-1].formula == "k_harmonic"
    with pytest.raises(InvalidInputError, match="three loaded"):
        select_section(39, Installation("C", "copper", "PVC", 2, third_harmonic_percent=20))


def test_schneider_worked_example_37_a() -> None:
    # Schneider guide, "Sizing the neutral conductor": 37 A, method C, PVC, copper.
    # Same steps (43 A, 51.6 A, 55.5 A). The guide reads 16 mm² at 50 % from its own
    # capacity figure; with the cross-checked 57 A for 10 mm², 55.5 A fits in 10 mm².
    results = [
        select_section(
            37, Installation("C", "copper", "PVC", 3, third_harmonic_percent=h)
        ).cross_section_mm2
        for h in (0, 20, 40, 50)
    ]
    assert results == [6, 10, 10, 10]
