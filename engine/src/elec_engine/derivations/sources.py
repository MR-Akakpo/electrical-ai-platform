"""Free sources used to cross-check derived tables. Accessed on 2026-12-18."""

from __future__ import annotations

from dataclasses import dataclass

ACCESSED_ON = "2026-12-18"


@dataclass(frozen=True, slots=True)
class FreeSource:
    id: str
    publisher: str
    title: str
    locator: str
    url: str
    edition: str = "online, undated"

    def as_json(self) -> dict[str, str]:
        return {
            "id": self.id,
            "publisher": self.publisher,
            "title": self.title,
            "edition": self.edition,
            "locator": self.locator,
            "url": self.url,
            "accessed_on": ACCESSED_ON,
        }


_ALL = (
    FreeSource(
        "schneider_eig_cable_sizing",
        "Schneider Electric",
        "Electrical Installation Guide (wiki), General method for cable sizing",
        "Figures G12 and G13 (citing IEC 60364-5-52 Tables B.52.14 and B.52.15)",
        "https://www.electrical-installation.org/enwiki/General_method_for_cable_sizing",
    ),
    FreeSource(
        "schneider_eig_sc_withstand",
        "Schneider Electric",
        "Electrical Installation Guide (wiki), Verification of the withstand "
        "capabilities of cables under short-circuit conditions",
        "Figure G52 (citing IEC 60364-4-43 Table 43A)",
        "https://www.electrical-installation.org/enwiki/"
        "Verification_of_the_withstand_capabilities_of_cables_under_short-circuit_conditions",
    ),
    FreeSource(
        "eupen_lv_2022",
        "Eupen Cable",
        "Technical Data for Low Voltage Power and Control cable 0,6/1 kV",
        "Correction factors and short-circuit data (cites IEC 60502-1, IEC 60364-5-52)",
        "https://www.eupen.com/cable/wp-content/uploads/sites/2/"
        "EUPEN_Technical_Data_for_Low_Voltage_Power_and_Control_cable_06-1kV_Ed_05_2022.pdf",
        edition="Ed. 05/2022",
    ),
    FreeSource(
        "nexans_be_correction",
        "Nexans Benelux",
        "Correctiefactoren / Facteurs de correction",
        "Ambient and ground temperature tables (no standard cited)",
        "https://nexans.be/fr/dam/jcr:d4e8c0c5-33b5-43b8-be24-2b2b4d7e8880/"
        "Correctiefactoren%20-%20Facteurs%20de%20correction_web.pdf",
    ),
    FreeSource(
        "myelectrical_fault_ratings",
        "myElectrical",
        "Calculating Cable Fault Ratings",
        "Formula, material constants and table of k (citing BS 7671, IEC 60364-5-54)",
        "https://myelectrical.com/notes/entryid/242/calculating-cable-fault-ratings",
    ),
    FreeSource(
        "mycableengineering_k",
        "myCableEngineering",
        "Calculation of k Factor",
        "Material constants (citing IEC 60364-5-54)",
        "https://mycableengineering.com/knowledge-base/calculation-of-k-factor",
    ),
    FreeSource(
        "wikipedia_neher_mcgrath",
        "Wikipedia",
        "Neher-McGrath (ampacity equation)",
        "Equation and reference to Neher & McGrath, AIEE Trans. 76 (1957) 752-772",
        "https://en.wikipedia.org/wiki/Neher%E2%80%93McGrath",
    ),
    FreeSource(
        "phasetophase_vision_iec60909",
        "Phase to Phase",
        "Vision 9.7 help, IEC 60909 general",
        "Voltage factor c table (current IEC 60909, compared with IEC 909:1988)",
        "https://www.phasetophase.nl/help/vision/9.7.0/nl/iec_60909__algemeen.htm",
        edition="Vision 9.7",
    ),
    FreeSource(
        "filipinoengineer_sc",
        "Filipino Engineer",
        "Calculation of Maximum and Minimum Short-circuit Currents",
        "Table 1, voltage factor c",
        "https://filipinoengineer.com/blog/2022/05/"
        "calculation-of-maximum-and-minimum-short-circuit-currents.html",
        edition="May 2022",
    ),
    FreeSource(
        "industrialmonitordirect_c",
        "Industrial Monitor Direct",
        "IEC 60909 c-factor Short Circuit Calculation Requirements",
        "Voltage factor table (cites IEC 60909-0:2016)",
        "https://industrialmonitordirect.com/blogs/knowledgebase/"
        "iec-60909-c-factor-short-circuit-calculation-requirements",
    ),
    FreeSource(
        "schneider_ct158",
        "Schneider Electric",
        "Cahier Technique no. 158, Calculation of short-circuit currents",
        "Figure 25 (values of IEC 909:1988)",
        "https://sti.eduscol.education.fr/sites/eduscol.education.fr.sti/files/"
        "ressources/techniques/3357/3357-ect158.pdf",
        edition="June 2000",
    ),
    FreeSource(
        "bis_is_13234_1992",
        "Bureau of Indian Standards (via Public.Resource.Org)",
        "IS 13234:1992, identical with IEC 909 (1988)",
        "Table I, voltage factor c",
        "https://law.resource.org/pub/in/bis/S05/is.13234.1992.pdf",
        edition="1992",
    ),
)

SOURCES: dict[str, FreeSource] = {source.id: source for source in _ALL}
