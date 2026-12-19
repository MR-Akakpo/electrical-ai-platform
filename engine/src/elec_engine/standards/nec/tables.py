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
)
