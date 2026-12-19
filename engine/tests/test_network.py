import math

import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.reports.network import Link, Source, analyse
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max

SOURCE = Source(20_000, 10_000, 8_000, 630_000, 410, 4, 6_500, lv_tolerance_percent=6)
MAIN = Link("TGBT", None, Cable(0.077, 0.079, 10, parallel=2), "XLPE", 800, 0.9)
SUB = Link("TD1", "TGBT", Cable(0.387, 0.08, 60), "PVC", 100, 0.85)


def test_short_circuits_match_the_iec_module_along_the_path() -> None:
    results = analyse(SOURCE, (MAIN, SUB), end_of_fault_temperature_c=160)
    # TGBT: same network as the IEC TR 60909-4 example → 21.24 kA
    assert results["TGBT"].ik3_max_a / 1000 == pytest.approx(21.24, abs=0.01)
    direct, _ = lv_three_phase_max(
        20_000,
        10_000,
        630_000,
        410,
        4,
        6_500,
        400,
        cables=(MAIN.cable, SUB.cable),
        lv_tolerance_percent=6,
    )
    assert results["TD1"].ik3_max_a == pytest.approx(direct.ik3.value)
    assert results["TD1"].path == ("TGBT", "TD1")
    assert results["TD1"].ik3_min_a < results["TD1"].ik3_max_a < results["TGBT"].ik3_max_a


def test_voltage_drop_with_hot_resistance_accumulates() -> None:
    results = analyse(SOURCE, (MAIN, SUB), end_of_fault_temperature_c=160)
    r_hot = 0.387 * (1 + 0.004 * 50)  # PVC 70 °C
    expected = (
        100 * math.sqrt(3) * 100 * 0.06 * (r_hot * 0.85 + 0.08 * math.sqrt(1 - 0.85**2)) / 400
    )
    assert results["TD1"].link_drop_percent == pytest.approx(expected)
    assert results["TD1"].drop_from_origin_percent == pytest.approx(
        results["TGBT"].link_drop_percent + expected
    )


def test_topology_errors() -> None:
    with pytest.raises(InvalidInputError, match="fed twice"):
        analyse(SOURCE, (MAIN, MAIN), 160)
    with pytest.raises(InvalidInputError, match="no feeding link"):
        analyse(SOURCE, (SUB,), 160)
    loop = (Link("A", "B", SUB.cable, "PVC", 10, 1.0), Link("B", "A", SUB.cable, "PVC", 10, 1.0))
    with pytest.raises(InvalidInputError, match="Loop"):
        analyse(SOURCE, loop, 160)
