import pytest

from elec_engine.core import InvalidInputError
from elec_engine.regional import Frequency
from elec_engine.standards import DataStatus, available_standards, get_standard


def test_builtin_modules_are_registered() -> None:
    assert [m.id for m in available_standards()] == ["bs_7671", "iec", "nec", "nf_c_15_100"]


def test_national_modules_build_on_iec_core() -> None:
    assert get_standard("nf_c_15_100").extends == "iec"
    assert get_standard("bs_7671").extends == "iec"
    assert get_standard("iec").extends is None


def test_nec_defaults_to_60_hz() -> None:
    assert get_standard("nec").default_frequency is Frequency.HZ_60


def test_no_module_claims_verified_data_yet() -> None:
    assert all(m.data_status is DataStatus.NOT_LOADED for m in available_standards())


def test_unknown_module() -> None:
    with pytest.raises(InvalidInputError):
        get_standard("unknown")
