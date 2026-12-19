import pytest

from elec_engine.core import InvalidInputError
from elec_engine.regional import Frequency
from elec_engine.standards import DataStatus, available_standards, coverage, get_standard


def test_builtin_modules_are_registered() -> None:
    assert [m.id for m in available_standards()] == ["bs_7671", "iec", "nec", "nf_c_15_100"]


def test_national_modules_build_on_iec_core() -> None:
    assert get_standard("nf_c_15_100").extends == "iec"
    assert get_standard("bs_7671").extends == "iec"
    assert get_standard("iec").extends is None


def test_nec_defaults_to_60_hz() -> None:
    assert get_standard("nec").default_frequency is Frequency.HZ_60


def test_status_is_computed_from_available_tables() -> None:
    iec = coverage(get_standard("iec"))
    assert iec.status is DataStatus.PARTIAL
    assert iec.verified == ()
    assert len(iec.provisional) == 17
    nf = coverage(get_standard("nf_c_15_100"))
    assert nf.status is DataStatus.PARTIAL
    assert len(nf.provisional) == 3
    nec = coverage(get_standard("nec"))
    assert len(nec.provisional) == 1
    others = [m for m in available_standards() if m.id not in ("iec", "nf_c_15_100", "nec")]
    assert all(coverage(m).status is DataStatus.NOT_LOADED for m in others)


def test_iec_core_lists_its_tables_with_locators_to_confirm() -> None:
    tables = get_standard("iec").required_tables
    assert len(tables) == 17
    assert not any(spec.locator_confirmed for spec in tables)
    assert all(spec.standard == "iec" for spec in tables)


def test_unknown_module() -> None:
    with pytest.raises(InvalidInputError):
        get_standard("unknown")
