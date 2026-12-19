"""Tables the NEC module needs. Values are cross-checked from free
publications (derivations/crosschecks), never transcribed from NFPA 70."""

from elec_engine.data.spec import AxisSpec, TableSpec

STANDARD = "nec"

TABLES: tuple[TableSpec, ...] = (
    TableSpec(
        table_id="nec.ampacity_raceway",
        standard=STANDARD,
        title=(
            "Allowable ampacities, not more than three current-carrying conductors in raceway, "
            "cable or earth, 30 °C ambient"
        ),
        unit="A",
        document="NFPA 70, National Electrical Code (2017 and later)",
        locator="Table 310.16 (2017: Table 310.15(B)(16))",
        axes=(
            AxisSpec("conductor_material", "", "copper or aluminum"),
            AxisSpec("temperature_rating", "°C", "Conductor temperature rating: 60, 75 or 90"),
            AxisSpec("size", "", "AWG or kcmil, as named in the table"),
        ),
    ),
    TableSpec(
        table_id="nec.ambient_correction",
        standard=STANDARD,
        title="Ambient temperature correction factors, based on 30 °C",
        unit="1",
        document="NFPA 70, National Electrical Code (2020 and later)",
        locator="Table 310.15(B)(1) (2017: Table 310.15(B)(2)(a))",
        axes=(
            AxisSpec("temperature_rating", "°C", "Conductor temperature rating: 60, 75 or 90"),
            AxisSpec(
                "ambient_upper_c", "°C", "Upper bound of the ambient range (10 means 10 °C or less)"
            ),
        ),
    ),
    TableSpec(
        table_id="nec.adjustment_factors",
        standard=STANDARD,
        title="Adjustment factors for more than three current-carrying conductors",
        unit="1",
        document="NFPA 70, National Electrical Code (2020 and later)",
        locator="Table 310.15(C)(1) (2017: Table 310.15(B)(3)(a))",
        axes=(AxisSpec("conductors", "", "Number of current-carrying conductors, as a band"),),
    ),
)
