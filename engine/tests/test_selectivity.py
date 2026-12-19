import pytest

from elec_engine.calculations.selectivity import Breaker, BreakerStandard, check_selectivity
from elec_engine.core.errors import InvalidInputError

MCB = BreakerStandard.IEC_60898_1


def test_current_selectivity_mccb_over_mcb() -> None:
    up = Breaker(250, instantaneous_a=2500)  # band 2000 to 3000 A
    down = Breaker(32, MCB, curve="C")  # band 160 to 320 A
    result = check_selectivity(up, down, 1500)
    assert result.method == "current"
    assert result.limit.value == pytest.approx(2000)
    assert result.total
    assert not check_selectivity(up, down, 3000).total
    assert result.limit.sources


def test_low_ir_ratio_gives_no_selectivity() -> None:
    result = check_selectivity(Breaker(150, instantaneous_a=1500), Breaker(100, MCB, curve="C"), 10)
    assert result.method == "none"
    assert not result.total


def test_time_selectivity_up_to_the_upstream_instantaneous_threshold() -> None:
    up = Breaker(1600, short_time_a=8000, short_time_delay_s=0.2, instantaneous_a=40000)
    down = Breaker(400, short_time_a=4000, short_time_delay_s=0.1, instantaneous_a=6000)
    result = check_selectivity(up, down, 25000)
    assert result.method == "time"
    assert result.limit.value == pytest.approx(32000)  # 40 kA − 20 %
    assert result.total


def test_instantaneous_off_is_limited_by_icw() -> None:
    up = Breaker(1600, short_time_a=8000, short_time_delay_s=0.3, icw_a=50000)
    down = Breaker(400, instantaneous_a=4000)
    result = check_selectivity(up, down, 45000)
    assert (result.method, result.limit.value, result.total) == ("time", 50000, True)


def test_too_short_delay_step_falls_back_to_current_selectivity() -> None:
    up = Breaker(1600, short_time_a=8000, short_time_delay_s=0.15, instantaneous_a=40000)
    down = Breaker(400, short_time_a=4000, short_time_delay_s=0.1, instantaneous_a=6000)
    result = check_selectivity(up, down, 25000)
    assert result.method == "current"
    assert result.limit.value == pytest.approx(6400)
    assert not result.total


def test_overlapping_bands_limit_to_the_overload_zone() -> None:
    up = Breaker(160, instantaneous_a=1000)  # 800 to 1200 A
    down = Breaker(63, MCB, curve="D")  # 630 to 1260 A
    result = check_selectivity(up, down, 2000)
    assert result.method == "overload only"
    assert result.limit.value == pytest.approx(630)


def test_tested_table_limit_is_used_only_when_higher() -> None:
    up = Breaker(250, instantaneous_a=2500)
    down = Breaker(32, MCB, curve="C")
    assert check_selectivity(up, down, 5000, tested_limit_a=6000).total
    assert check_selectivity(up, down, 5000, tested_limit_a=1000).limit.value == pytest.approx(2000)


def test_inconsistent_settings_are_refused() -> None:
    with pytest.raises(InvalidInputError):
        Breaker(32, MCB)
    with pytest.raises(InvalidInputError):
        Breaker(32, MCB, curve="C", instantaneous_a=300)
    with pytest.raises(InvalidInputError):
        Breaker(400)  # instantaneous off without Icw
    with pytest.raises(InvalidInputError):
        Breaker(400, short_time_a=4000, instantaneous_a=3000)
    with pytest.raises(InvalidInputError):
        Breaker(400, short_time_a=4000, instantaneous_a=6000)  # delay missing
    with pytest.raises(InvalidInputError):
        check_selectivity(Breaker(250, instantaneous_a=2500), Breaker(32, MCB, curve="C"), 0)


def test_gg_fuse_ratio() -> None:
    from elec_engine.calculations.selectivity import GG_SELECTIVITY_RATIO, gg_fuses_selective

    assert gg_fuses_selective(100, 63).value < 1.6
    assert gg_fuses_selective(160, 100).value >= GG_SELECTIVITY_RATIO
    with pytest.raises(InvalidInputError):
        gg_fuses_selective(16, 10)
