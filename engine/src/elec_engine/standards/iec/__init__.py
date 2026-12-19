"""IEC core: the international base shared by most national standards.

The tables it needs are listed in ``tables.py``. Their values are entered by
people who hold the standards, twice and independently, then merged.
"""

from elec_engine.core.units import UnitSystem
from elec_engine.regional.settings import Frequency
from elec_engine.standards.base import StandardModule
from elec_engine.standards.iec.tables import TABLES
from elec_engine.standards.registry import register

MODULE = register(
    StandardModule(
        id="iec",
        name="IEC core",
        documents=(
            "IEC 60364 (low-voltage electrical installations)",
            "IEC 60909 (short-circuit currents in three-phase AC systems)",
            "IEC 60947 (low-voltage switchgear and controlgear)",
        ),
        regions=("international",),
        default_frequency=Frequency.HZ_50,
        default_unit_system=UnitSystem.METRIC,
        required_tables=TABLES,
    )
)
