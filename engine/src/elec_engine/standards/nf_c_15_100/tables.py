"""Tables the NF C 15-100 module needs (dwellings, part 7-771).

Values are cross-checked from free publications that reproduce the standard
(derivations/crosschecks), never transcribed from it.
"""

from elec_engine.data.spec import AxisSpec, TableSpec

STANDARD = "nf_c_15_100"
NF_C_15_100 = "NF C 15-100"
CIRCUIT = AxisSpec("circuit_type", "", "Dwelling circuit, as named by the sources")
LOCATOR = "Part 7-771, table of conductor sections and protective devices (dwellings)"

TABLES: tuple[TableSpec, ...] = (
    TableSpec(
        table_id="nf_c_15_100.dwelling_min_section",
        standard=STANDARD,
        title="Dwellings: minimum copper conductor cross-section per circuit",
        unit="mm²",
        document=NF_C_15_100,
        locator=LOCATOR,
        axes=(CIRCUIT,),
    ),
    TableSpec(
        table_id="nf_c_15_100.dwelling_max_breaker",
        standard=STANDARD,
        title="Dwellings: maximum circuit-breaker rating per circuit",
        unit="A",
        document=NF_C_15_100,
        locator=LOCATOR,
        axes=(CIRCUIT,),
    ),
    TableSpec(
        table_id="nf_c_15_100.dwelling_max_points",
        standard=STANDARD,
        title="Dwellings: maximum number of points or sockets per circuit",
        unit="1",
        document=NF_C_15_100,
        locator=LOCATOR,
        axes=(CIRCUIT,),
    ),
)
