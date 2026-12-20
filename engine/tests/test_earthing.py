import math

import pytest

from elec_engine.calculations.earthing import rod_resistance
from elec_engine.core.errors import InvalidInputError


def test_dwight_rod() -> None:
    # 100 Ω·m, 3 m rod, 16 mm diameter: 100/(6π) · (ln(1500) − 1) = 33.5 Ω
    r = rod_resistance(100, 3, 0.016).value
    assert r == pytest.approx(100 / (6 * math.pi) * (math.log(1500) - 1))
    assert r == pytest.approx(33.5, abs=0.1)
    # Proportional to ρ; longer rod lowers it
    assert rod_resistance(200, 3, 0.016).value == pytest.approx(2 * r)
    assert rod_resistance(100, 6, 0.016).value < r


def test_inputs() -> None:
    with pytest.raises(InvalidInputError):
        rod_resistance(100, 0.1, 0.016)
