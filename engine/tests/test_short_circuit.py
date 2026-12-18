"""IEC TR 60909-4, clause 3 (low-voltage network), as reproduced by ieccalc.com
("Short-circuit, bus by bus"): feeder 20 kV, I"kQ = 10 kA, R/X = 0.1, cmax 1.1;
T1 630 kVA, 20/0.41 kV, ukr 4 %, PkrT 6.5 kW; L1 = 10 m of 2 × (4 × 240 mm² Cu),
Z' = 0.077 + j0.079 Ω/km; LV cmax 1.05, Un = 400 V."""

import pytest

from elec_engine.calculations.short_circuit import (
    cable_impedance,
    feeder_impedance,
    three_phase_max,
    transformer_impedance,
)
from elec_engine.core.errors import InvalidInputError

ZQT = feeder_impedance(1.1, 20_000, 10_000, 20 / 0.41)
T1 = transformer_impedance(630_000, 410, 4, 6_500, 1.05)
L1 = cable_impedance(0.077, 0.079, 10, parallel=2)


def mohm(z: complex) -> tuple[float, float]:
    return round(z.real * 1000, 3), round(z.imag * 1000, 3)


def test_intermediate_impedances_match_the_report() -> None:
    assert mohm(ZQT) == pytest.approx((0.053, 0.531), abs=0.001)
    assert mohm(T1.uncorrected) == pytest.approx((2.753, 10.312), abs=0.001)
    assert T1.correction_kt == pytest.approx(0.975, abs=0.0005)
    assert mohm(T1.corrected) == pytest.approx((2.684, 10.053), abs=0.002)
    assert mohm(L1) == pytest.approx((0.385, 0.395), abs=0.001)


def test_busbar_a_and_fault_f1() -> None:
    at_a = three_phase_max(1.05, 400, ZQT, T1.corrected)
    assert abs(at_a.impedance_ohm) * 1000 == pytest.approx(10.932, abs=0.002)
    assert at_a.ik3.value / 1000 == pytest.approx(22.18, abs=0.01)
    assert at_a.kappa == pytest.approx(1.471, abs=0.001)
    assert at_a.ip.value / 1000 == pytest.approx(46.15, abs=0.02)
    at_f1 = three_phase_max(1.05, 400, ZQT, T1.corrected, L1)
    assert abs(at_f1.impedance_ohm) * 1000 == pytest.approx(11.414, abs=0.002)
    assert at_f1.ik3.value / 1000 == pytest.approx(21.24, abs=0.01)
    assert at_f1.kappa == pytest.approx(1.438, abs=0.001)
    assert at_f1.ip.value / 1000 == pytest.approx(43.19, abs=0.02)


def test_input_checks() -> None:
    with pytest.raises(InvalidInputError):
        transformer_impedance(630_000, 410, 1, 20_000, 1.05)  # R above Z
    with pytest.raises(InvalidInputError):
        three_phase_max(1.05, 400)
    with pytest.raises(InvalidInputError):
        cable_impedance(0.1, 0.08, 10, parallel=0)


def test_second_published_example_ecalpro() -> None:
    """ECalPro, "IEC 60909 short-circuit calculation: step-by-step walkthrough":
    250 MVA at 11 kV (R/X 0.1, c 1.1); 1000 kVA 11/0.415 kV, uk 6 %, R/X 0.2;
    30 m of 185 mm² Cu (0.0991 + j0.0783 Ω/km); c 1.05. Published: Zk = 13.81 mΩ,
    I"k3 = 18.21 kA, κ = 1.325, ip = 34.1 kA."""
    i_kq = 250e6 / (3**0.5 * 11_000)
    zq = feeder_impedance(1.1, 11_000, i_kq, 11 / 0.415)
    z_t = 0.06 * 415**2 / 1e6
    r_t = z_t * 0.2 / (1 + 0.2**2) ** 0.5
    losses = r_t * 1e6**2 / 415**2
    t = transformer_impedance(1e6, 415, 6, losses, 1.05)
    cable = cable_impedance(0.0991, 0.0783, 30)
    sc = three_phase_max(1.05, 415, zq, t.corrected, cable)
    assert t.correction_kt == pytest.approx(0.964, abs=0.001)
    assert abs(sc.impedance_ohm) * 1000 == pytest.approx(13.81, abs=0.02)
    assert sc.ik3.value / 1000 == pytest.approx(18.21, abs=0.03)
    assert sc.kappa == pytest.approx(1.325, abs=0.002)
    assert sc.ip.value / 1000 == pytest.approx(34.1, abs=0.1)
