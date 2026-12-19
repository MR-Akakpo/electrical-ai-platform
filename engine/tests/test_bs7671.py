import pytest

from elec_engine.calculations.fault_protection import Curve
from elec_engine.core.errors import InvalidInputError
from elec_engine.standards.bs_7671.earth_fault_loop import max_zs, max_zs_mcb


def test_published_examples() -> None:
    assert max_zs_mcb(Curve.D, 50).value == pytest.approx(0.22, abs=0.005)  # IET: 0.22 Ω
    assert max_zs_mcb(Curve.C, 45).value == pytest.approx(0.48, abs=0.006)  # NICEIC: ≈ 0.48
    assert max_zs_mcb(Curve.B, 32).value == pytest.approx(230 * 0.95 / 160)  # 1.37 Ω
    assert max_zs(1000).value == pytest.approx(0.2185)


def test_bs_voltage_drop_ring_example() -> None:
    from elec_engine.data.tables import load_table
    from elec_engine.standards.bs_7671.voltage_drop import LIMITS_PERCENT, check_voltage_drop

    # 2.5 mm² twin and earth, 18 mV/A/m, 20 A over 30 m: 10.8 V = 4.7 % < 5 %.
    result = check_voltage_drop(18, 20, 30)
    assert result.volts.value == pytest.approx(10.8)
    assert result.percent.value == pytest.approx(4.696, abs=1e-3)
    assert result.compliant
    lighting = check_voltage_drop(29, 6, 45, use="lighting")  # 7.83 V = 3.4 % > 3 %
    assert not lighting.compliant
    # The BS limits are those of the cross-checked IEC Table G.52.1.
    iec = load_table("iec_60364_5_52.voltage_drop_limits")
    a = "A: supplied directly from a public LV distribution system"
    b = "B: supplied from a private LV supply"
    assert LIMITS_PERCENT[("public", "lighting")] == iec.lookup(installation_type=a, use="lighting")
    assert LIMITS_PERCENT[("private", "other")] == iec.lookup(installation_type=b, use="other uses")
    with pytest.raises(InvalidInputError):
        check_voltage_drop(0, 20, 30)


def test_twin_and_earth_mv_values_follow_from_physics() -> None:
    # 2 x R at 70 °C from the IEC 60228 maximum resistance at 20 °C (class 1 copper)
    # and α20 = 0.00393 /K reproduces the published 70 °C T&E values within 2 %.
    r20 = {1.5: 12.1, 2.5: 7.41, 4: 4.61, 6: 3.08, 10: 1.83, 16: 1.15}
    published = {1.5: 29, 2.5: 18, 4: 11, 6: 7.3, 10: 4.4, 16: 2.8}
    for section, r in r20.items():
        assert 2 * r * (1 + 0.00393 * 50) == pytest.approx(published[section], rel=0.02)
