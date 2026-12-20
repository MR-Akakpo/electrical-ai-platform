"""NEC / NFPA 70: the Americas. Independent of the IEC core (AWG sizes, 60 Hz)."""

from elec_engine.core.units import UnitSystem
from elec_engine.regional.settings import Frequency
from elec_engine.standards.base import StandardModule
from elec_engine.standards.nec.tables import TABLES
from elec_engine.standards.registry import register

MODULE = register(
    StandardModule(
        id="nec",
        name="NEC / NFPA 70",
        documents=("NFPA 70, National Electrical Code",),
        regions=("US", "Americas"),
        default_frequency=Frequency.HZ_60,
        default_unit_system=UnitSystem.IMPERIAL,
        required_tables=TABLES,
    )
)
