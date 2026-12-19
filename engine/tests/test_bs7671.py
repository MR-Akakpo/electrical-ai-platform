import pytest

from elec_engine.calculations.fault_protection import Curve
from elec_engine.standards.bs_7671.earth_fault_loop import max_zs, max_zs_mcb


def test_published_examples() -> None:
    assert max_zs_mcb(Curve.D, 50).value == pytest.approx(0.22, abs=0.005)  # IET: 0.22 Ω
    assert max_zs_mcb(Curve.C, 45).value == pytest.approx(0.48, abs=0.006)  # NICEIC: ≈ 0.48
    assert max_zs_mcb(Curve.B, 32).value == pytest.approx(230 * 0.95 / 160)  # 1.37 Ω
    assert max_zs(1000).value == pytest.approx(0.2185)
