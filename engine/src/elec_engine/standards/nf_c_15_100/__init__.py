"""NF C 15-100: France and French-speaking Africa. Builds on the IEC core."""

from elec_engine.core.units import UnitSystem
from elec_engine.regional.settings import Frequency
from elec_engine.standards.base import StandardModule
from elec_engine.standards.iec import MODULE as IEC_CORE
from elec_engine.standards.nf_c_15_100.tables import TABLES
from elec_engine.standards.registry import register

MODULE = register(
    StandardModule(
        id="nf_c_15_100",
        name="NF C 15-100",
        documents=("NF C 15-100 (installations électriques à basse tension)",),
        regions=("FR", "francophone Africa"),
        default_frequency=Frequency.HZ_50,
        default_unit_system=UnitSystem.METRIC,
        extends=IEC_CORE.id,
        required_tables=TABLES,
    )
)
