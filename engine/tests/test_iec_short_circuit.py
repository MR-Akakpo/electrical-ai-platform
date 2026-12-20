import pytest

from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.iec.short_circuit import Cable, lv_three_phase_max


def test_tr_60909_4_example_with_c_from_the_table() -> None:
    # Same network as tests/test_short_circuit.py, c read from the derived table
    # (LV tolerance +6 % → cmax 1.05; MV → 1.10).
    result, used = lv_three_phase_max(
        20_000,
        10_000,
        630_000,
        410,
        4,
        6_500,
        400,
        cables=(Cable(0.077, 0.079, 10, parallel=2),),
        lv_tolerance_percent=6,
    )
    assert [c.value for c in used] == [1.10, 1.05]
    assert result.ik3.value / 1000 == pytest.approx(21.24, abs=0.01)


def test_ten_percent_class_gives_more_current() -> None:
    six, _ = lv_three_phase_max(20_000, 10_000, 630_000, 410, 4, 6_500, 400, lv_tolerance_percent=6)
    ten, used = lv_three_phase_max(20_000, 10_000, 630_000, 410, 4, 6_500, 400)
    assert used[1].value == 1.10
    assert ten.ik3.value > six.ik3.value


def test_feeder_voltage_out_of_range() -> None:
    with pytest.raises(InvalidInputError):
        lv_three_phase_max(400, 10_000, 630_000, 410, 4, 6_500, 400)


def test_minimum_current_with_c_from_the_table() -> None:
    from elec_engine.standards.iec.short_circuit import lv_three_phase_min

    result, used = lv_three_phase_min(
        20_000,
        8_000,
        630_000,
        410,
        4,
        6_500,
        400,
        cables=(Cable(0.077, 0.079, 10, parallel=2),),
        end_temperature_c=160,
    )
    assert [c.value for c in used] == [1.00, 0.95, 1.10]
    assert 15_000 < result.ik3.value < 21_240
