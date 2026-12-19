"""BS 7671: maximum earth fault loop impedance for automatic disconnection.

    Zs ≤ U0 · Cmin / Ia,   Cmin = 0.95 (BS 7671:2018, Appendix 3)

Ia is the current that operates the device within the required time. For the
instantaneous trip of IEC 60898-1 circuit-breakers (0.4 s and below), Ia is the
upper limit of the band: B 5·In, C 10·In, D 20·In (same values as the IEC TN
check, fault_protection.py). For other times, take Ia from the device's
time-current curve.

Sources: IET, Wiring Matters, March 2023, "Determining the maximum earth
fault loop impedance for protective devices to BS EN 60898 / BS EN 60947-2"
(Cmin = 0.95; D50 at 0.4 s: Ia = 1000 A, 0.22 Ω); NICEIC, "Determining the
maximum earth fault loop impedance" (Cmin = 0.95; C45: about 0.48 Ω at 0.4 s).
"""

from __future__ import annotations

from elec_engine.calculations.fault_protection import Curve, trip_current_iec_60898
from elec_engine.core.citation import Source, Traced
from elec_engine.core.errors import InvalidInputError

C_MIN = 0.95
SOURCES = (
    Source(
        "IET, Wiring Matters",
        "March 2023",
        "Determining the maximum earth fault loop impedance (Cmin, Appendix 3 of BS 7671)",
    ),
    Source("NICEIC, technical newsletter", "online", "Determining the maximum Zs"),
)


def max_zs(trip_current_a: float, u0_v: float = 230.0) -> Traced[float]:
    if trip_current_a <= 0 or u0_v <= 0:
        raise InvalidInputError("Trip current and U0 must be positive")
    return Traced(
        value=u0_v * C_MIN / trip_current_a,
        unit="Ω",
        formula="Zs ≤ U0 · Cmin / Ia",
        sources=SOURCES,
        inputs=(("U0", f"{u0_v} V"), ("Cmin", f"{C_MIN}"), ("Ia", f"{trip_current_a:g} A")),
    )


def max_zs_mcb(curve: Curve, rated_current_a: float, u0_v: float = 230.0) -> Traced[float]:
    """Maximum Zs for 0.4 s (instantaneous trip) of a BS EN 60898 circuit-breaker."""
    return max_zs(trip_current_iec_60898(curve, rated_current_a), u0_v)
