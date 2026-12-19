import pytest

from elec_engine.core import InvalidInputError
from elec_engine.core.units import awg_area_mm2, feet_to_metres, kcmil_to_mm2, mm2_to_kcmil
from elec_engine.regional import Frequency, RegionalSettings


def test_definitional_conversions() -> None:
    assert feet_to_metres(1) == pytest.approx(0.3048)
    assert kcmil_to_mm2(1) == pytest.approx(0.506707, rel=1e-6)
    assert mm2_to_kcmil(kcmil_to_mm2(250)) == pytest.approx(250)


def test_awg_definition() -> None:
    # 36 AWG is defined as 0.005 in = 0.127 mm diameter.
    assert awg_area_mm2(36) == pytest.approx(3.14159265 / 4 * 0.127**2)
    with pytest.raises(ValueError):
        awg_area_mm2(41)


def test_regional_settings_validation() -> None:
    RegionalSettings(Frequency.HZ_60, 208, 120, locale="es")
    with pytest.raises(InvalidInputError):
        RegionalSettings(Frequency.HZ_50, 230, 400)
    with pytest.raises(InvalidInputError):
        RegionalSettings(Frequency.HZ_50, 400, 230, locale="de")
