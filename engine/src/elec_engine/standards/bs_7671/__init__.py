"""BS 7671: United Kingdom and Commonwealth. Builds on the IEC core."""

from elec_engine.core.units import UnitSystem
from elec_engine.regional.settings import Frequency
from elec_engine.standards.base import StandardModule
from elec_engine.standards.iec import MODULE as IEC_CORE
from elec_engine.standards.registry import register

MODULE = register(
    StandardModule(
        id="bs_7671",
        name="BS 7671",
        documents=("BS 7671 (Requirements for Electrical Installations, IET Wiring Regulations)",),
        regions=("GB", "Commonwealth"),
        default_frequency=Frequency.HZ_50,
        default_unit_system=UnitSystem.METRIC,
        extends=IEC_CORE.id,
    )
)
