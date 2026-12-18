import math
from dataclasses import replace
from pathlib import Path

import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.derivations.iec60287 import (
    BuriedConditions,
    SingleCoreCable,
    ac_resistance,
    trefoil_buried_rating,
)
from elec_engine.derivations.validation import VALIDATION_FILES, run_all

CABLE_70 = SingleCoreCable(
    cross_section_mm2=70,
    insulation_thickness_mm=1.1,
    sheath_thickness_mm=1.4,
    overall_diameter_mm=15.1,
    dc_resistance_20c_ohm_per_km=0.268,
)
CONDITIONS = BuriedConditions(
    ground_temperature_c=15,
    soil_thermal_resistivity_k_m_per_w=1.2,
    depth_to_axis_m=0.5,
    max_conductor_temperature_c=90,
    frequency_hz=50,
)


def test_ac_resistance_exceeds_dc_at_temperature() -> None:
    r_dc_90 = 0.268e-3 * (1 + 0.00393 * 70)
    r_ac, skin, proximity = ac_resistance(CABLE_70, 90, 50, spacing_mm=15.1)
    assert skin > 0 and proximity > 0
    assert r_ac > r_dc_90
    assert r_ac < 1.05 * r_dc_90  # skin/proximity are small at 70 mm²


def test_rating_drops_with_hotter_soil_and_higher_resistivity() -> None:
    base = trefoil_buried_rating(CABLE_70, CONDITIONS).current_a
    hot = replace(CONDITIONS, ground_temperature_c=30)
    dry = replace(CONDITIONS, soil_thermal_resistivity_k_m_per_w=2.5)
    assert trefoil_buried_rating(CABLE_70, hot).current_a < base
    assert trefoil_buried_rating(CABLE_70, dry).current_a < base
    # Same thermal circuit: current scales with sqrt of the temperature rise.
    ratio = trefoil_buried_rating(CABLE_70, hot).current_a / base
    assert math.isclose(ratio, math.sqrt(60 / 75), rel_tol=1e-9)


def test_invalid_inputs_are_refused() -> None:
    with pytest.raises(InvalidInputError):
        replace(CONDITIONS, ground_temperature_c=95)
    with pytest.raises(InvalidInputError):
        replace(CONDITIONS, depth_to_axis_m=0)
    with pytest.raises(InvalidInputError):
        trefoil_buried_rating(replace(CABLE_70, overall_diameter_mm=5.0), CONDITIONS)


def test_matches_manufacturer_catalogue_within_tolerance() -> None:
    assert len(VALIDATION_FILES) == 5
    for validation in run_all():
        assert validation.passed, validation.name
        assert sum(p.excluded_reason is None for p in validation.points) >= 14


def test_report_contains_validation_section() -> None:
    report = Path(__file__).parents[1] / "src/elec_engine/derivations/REPORT.md"
    assert "Model validations (IEC 60287)" in report.read_text(encoding="utf-8")
