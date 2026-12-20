"""Tables the IEC core needs.

Locators come from the project catalogue, not from the standard itself. They
stay ``locator_confirmed=False`` until the person entering the table checks
them against their copy (table numbers can change between editions). No value
is written here: values are entered by people who hold the standard, twice,
independently (see docs/saisie-des-tables.md).
"""

from elec_engine.data.spec import AxisSpec, TableSpec

STANDARD = "iec"
IEC_60364_5_52 = "IEC 60364-5-52"
IEC_60364_4_43 = "IEC 60364-4-43"
IEC_60909_0 = "IEC 60909-0"
IEC_60228 = "IEC 60228"

METHOD_A_TO_D = AxisSpec(
    "installation_method",
    "",
    "Reference installation method as named in the table: A1 to D2",
)
MATERIAL = AxisSpec("conductor_material", "", "copper or aluminium")
SECTION = AxisSpec("cross_section", "mm²", "Nominal cross-sectional area, as listed in the table")
INSULATION = AxisSpec("insulation", "", "Insulation as named in the table, e.g. PVC, XLPE/EPR")


def _ampacity(slug: str, title: str, locator: str) -> TableSpec:
    return TableSpec(
        table_id=f"iec_60364_5_52.{slug}",
        standard=STANDARD,
        title=title,
        unit="A",
        document=IEC_60364_5_52,
        locator=locator,
        axes=(METHOD_A_TO_D, MATERIAL, SECTION),
    )


def _efg(slug: str, title: str, locator: str) -> TableSpec:
    return TableSpec(
        table_id=f"iec_60364_5_52.{slug}",
        standard=STANDARD,
        title=title,
        unit="A",
        document=IEC_60364_5_52,
        locator=locator,
        axes=(
            AxisSpec(
                "arrangement",
                "",
                "Column of the table: method (E, F, G), cable type and number of loaded conductors",
            ),
            MATERIAL,
            SECTION,
        ),
    )


TABLES: tuple[TableSpec, ...] = (
    _ampacity(
        "ampacity_pvc_2_loaded",
        "Current-carrying capacities, PVC insulation, two loaded conductors, methods A1 to D2",
        "Annex B, Table B.52.2",
    ),
    _ampacity(
        "ampacity_xlpe_2_loaded",
        "Current-carrying capacities, XLPE/EPR, two loaded conductors, methods A1 to D2",
        "Annex B, Table B.52.3",
    ),
    _ampacity(
        "ampacity_pvc_3_loaded",
        "Current-carrying capacities, PVC insulation, three loaded conductors, methods A1 to D2",
        "Annex B, Table B.52.4",
    ),
    _ampacity(
        "ampacity_xlpe_3_loaded",
        "Current-carrying capacities, XLPE/EPR, three loaded conductors, methods A1 to D2",
        "Annex B, Table B.52.5",
    ),
    _efg(
        "ampacity_pvc_methods_efg",
        "Current-carrying capacities, PVC insulation, methods E, F and G",
        "Annex B, Tables B.52.10 to B.52.13 (PVC columns)",
    ),
    _efg(
        "ampacity_xlpe_methods_efg",
        "Current-carrying capacities, XLPE/EPR insulation, methods E, F and G",
        "Annex B, Tables B.52.10 to B.52.13 (XLPE/EPR columns)",
    ),
    TableSpec(
        table_id="iec_60364_5_52.ambient_air_correction",
        standard=STANDARD,
        title="Correction factors for ambient air temperatures other than 30 °C",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.14",
        axes=(AxisSpec("ambient_temperature", "°C", "Ambient air temperature rows"), INSULATION),
    ),
    TableSpec(
        table_id="iec_60364_5_52.ground_temperature_correction",
        standard=STANDARD,
        title="Correction factors for ground temperatures other than 20 °C",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.15",
        axes=(AxisSpec("ground_temperature", "°C", "Ground temperature rows"), INSULATION),
    ),
    TableSpec(
        table_id="iec_60364_5_52.soil_resistivity_correction",
        standard=STANDARD,
        title="Correction factors for soil thermal resistivities other than 2.5 K·m/W",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.16",
        axes=(
            AxisSpec("laying", "", "Cables in buried ducts, or direct in the ground"),
            AxisSpec("soil_thermal_resistivity", "K·m/W", "Thermal resistivity columns"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.grouping_in_air",
        standard=STANDARD,
        title="Reduction factors for groups of circuits or multicore cables (air, surfaces, trays)",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.17",
        axes=(
            AxisSpec("arrangement", "", "Row of the table: arrangement of the cables"),
            AxisSpec("number_of_circuits", "", "Number of circuits or multicore cables"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.grouping_buried_direct",
        standard=STANDARD,
        title="Reduction factors for cables laid directly in the ground",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.18",
        axes=(
            AxisSpec("number_of_circuits", "", "Number of circuits"),
            AxisSpec("spacing", "", "Cable-to-cable clearance column, as named in the table"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.grouping_buried_ducts",
        standard=STANDARD,
        title="Reduction factors for cables in buried ducts",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex B, Table B.52.19",
        axes=(
            AxisSpec("number_of_circuits", "", "Number of cables or ducts"),
            AxisSpec("spacing", "", "Duct-to-duct clearance column, as named in the table"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.harmonic_reduction",
        standard=STANDARD,
        title="Reduction factors for harmonic currents in four-core and five-core cables",
        unit="1",
        document=IEC_60364_5_52,
        locator="Annex E, Table E.52.1",
        axes=(
            AxisSpec("third_harmonic_band", "%", "Third harmonic share of phase current"),
            AxisSpec("size_selection_basis", "", "Size chosen on phase or neutral current"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_4_43.k_values",
        standard=STANDARD,
        title="Values of k for line conductors (adiabatic short-circuit withstand)",
        unit="A·s^0.5/mm²",
        document=IEC_60364_4_43,
        locator="Clause 434.5.2, Table 43A",
        axes=(
            INSULATION,
            MATERIAL,
            AxisSpec("section_band", "", "Cross-section band where the table splits"),
        ),
    ),
    TableSpec(
        table_id="iec_60909_0.voltage_factor_c",
        standard=STANDARD,
        title="Voltage factor c for maximum and minimum short-circuit currents",
        unit="1",
        document=IEC_60909_0,
        locator="Table 1",
        axes=(
            AxisSpec("nominal_voltage_range", "", "Nominal voltage row, as named in the table"),
            AxisSpec("case", "", "cmax or cmin"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.voltage_drop_limits",
        standard=STANDARD,
        title="Maximum voltage drop between the origin of the installation and any load point",
        unit="%",
        document=IEC_60364_5_52,
        locator="Annex G, Table G.52.1",
        axes=(
            AxisSpec("installation_type", "", "A: public LV supply; B: private LV supply"),
            AxisSpec("use", "", "Lighting, or other uses"),
        ),
    ),
    TableSpec(
        table_id="iec_60364_5_52.voltage_drop_resistivity",
        standard=STANDARD,
        title="Conductor resistivity in normal service for the voltage drop formula",
        unit="Ω·mm²/m",
        document=IEC_60364_5_52,
        locator="Annex G, clause G.2 (ρ1 = 1.25 × ρ at 20 °C)",
        axes=(MATERIAL,),
    ),
    TableSpec(
        table_id="iec_60228.conductor_resistance",
        standard=STANDARD,
        title="Maximum DC resistance of class 2 conductors at 20 °C",
        unit="Ω/km",
        document=IEC_60228,
        locator="Table 2 (class 2 stranded conductors, plain copper and aluminium)",
        axes=(MATERIAL, SECTION),
    ),
)
