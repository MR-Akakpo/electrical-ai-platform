"""Free sources used to cross-check derived tables, accessed on ``ACCESSED_ON``
unless a source says otherwise."""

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
    accessed_on: str = ACCESSED_ON

    def as_json(self) -> dict[str, str]:
        return {
            "id": self.id,
            "publisher": self.publisher,
            "title": self.title,
            "edition": self.edition,
            "locator": self.locator,
            "url": self.url,
            "accessed_on": self.accessed_on,
        }


_ALL: tuple[FreeSource, ...] = (
    FreeSource(
        "omnicable_nec_ampacity",
        "Omni Cable",
        "NEC Ampacity Data",
        "Table 310.15(B)(16) (formerly 310.16)",
        "https://omnicable.com/technical-resources/nec-ampacity-data",
    ),
    FreeSource(
        "elliott_nec_2020_ambient",
        "Elliott Electric Supply",
        "Ambient Temperature Correction Factors Based on 30°C (86°F)",
        "NEC 2020 Table 310.15(B)(1)",
        "https://www.elliottelectric.com/StaticPages/ElectricalReferences/ElectricalTables/"
        "ambient-temperature-correction-factors.aspx",
        edition="NEC 2020",
    ),
    FreeSource(
        "schneider_nec_correction_adjustment",
        "Schneider Electric",
        "Correction and Adjustment Factors, See NEC Tables 310.15(B)(2)(a) and 310.15(B)(3)(a)",
        "data bulletin, conductor ampacity tables",
        "https://productinfo.se.com/na-std-ref/viewer/5c0fee4b347bdf0001de4d55/"
        "5c0fee5b347bdf0001de4d6b/r/CorrectionAndAdjustmentFactors-F20BC8E5",
        edition="NEC 2017",
    ),
    FreeSource(
        "omnicable_nec_ampacity_pdf",
        "Omni Cable",
        "NEC Ampacity Data (PDF)",
        "Table 310.15(B)(3)(a), adjustment factors",
        "https://www.omnicable.com/docs/default-source/technical-resources/nec-ampacity-data.pdf",
    ),
    FreeSource(
        "open_exam_prep_ak_ambient",
        "Open Exam Prep",
        "Alaska electrician study guide, 4.2 Ambient Temperature Correction",
        "NEC 2020 Table 310.15(B)(1)",
        "https://open-exam-prep.com/study-guides/ak-electrician/ch04/ch04-sec02",
        edition="NEC 2020",
    ),
    FreeSource(
        "eaton_conductor_ampacities_2005",
        "Eaton (Bussmann)",
        "Conductor Ampacities (technical library)",
        "correction factors at the foot of Table 310.16",
        "https://www.eaton.com/content/dam/eaton/products/electrical-circuit-protection/fuses/"
        "solution-center/bus-ele-tech-lib-conductor-ampacities.pdf",
        edition="2005 (NEC 2005)",
    ),
    FreeSource(
        "mikeholt_nec_2026_310_16",
        "Mike Holt Enterprises",
        "Commentary on Table 310.16, 2026 National Electrical Code (1st printing)",
        "Table 310.16, 16 AWG to 500 kcmil",
        "https://www.mikeholt.com/instructor2/img/product/pdf/1769017155.pdf",
        edition="NEC 2026",
    ),
    FreeSource(
        "mdp_electrical_310_16",
        "MDP Electrical",
        "Table 310.16 Ampacities of Insulated Conductors",
        "Table 310.16, up to 750 kcmil",
        "https://s3.amazonaws.com/mdpelectrical.com/tables/table310-16.html",
    ),
    FreeSource(
        "inchcalculator_ampacity",
        "Inch Calculator",
        "Wire Ampacity Calculator (table from NEC Table 310.16)",
        "Table 310.16 reproduced under the calculator",
        "https://www.inchcalculator.com/wire-ampacity-calculator/",
    ),
    FreeSource(
        "siemens_simaris_burying",
        "Siemens",
        "Cable sizing with SIMARIS design for cable burying (technical paper 12)",
        "Tab. A.1 and A.2 (aluminium up to 16 mm², methods D1 and D2), A.5 (buried ducts) "
        "and A.6 (IEC 60364-5-52 Table B.52.18), rows 2 to 9, 12, 16, 20",
        "https://assets.new.siemens.com/siemens/assets/api/uuid:67a80dedb6ca9bf3a87bc00b8128cc9759955257/"
        "12-cable-sizing-with-simaris-design-for-cable-burying.pdf",
    ),
    FreeSource(
        "border_states_nec_1996",
        "Border States",
        "Allowable Ampacities of Insulated Conductors",
        "Table 310-16, reproduced from NEC 1996",
        "https://solutions.borderstates.com/resources/allowable-ampacities-insulated-conductors/",
        edition="NEC 1996",
    ),
    FreeSource(
        "schneider_nec_2017_ampacity",
        "Schneider Electric",
        "Conductor Ampacity Based on the 2017 National Electrical Code (data bulletin)",
        "NEC 2017 Table 310.15(B)(16)",
        "https://productinfo.se.com/na-std-ref/viewer/5c0fee4b347bdf0001de4d55/"
        "5c0fee5b347bdf0001de4d6b/r/ConductorAmpacityBasedOnThe2017Nati-F20AB318",
        edition="NEC 2017",
    ),
    FreeSource(
        "nexans_sections_calibres",
        "Nexans France",
        "Tableau section et calibres (NF C 15-100)",
        "single-page table of circuits, sections and maximum breaker ratings",
        "https://home.nexans.fr/app/uploads/2022/03/Tableau-section-et-calibres.pdf",
        edition="file dated 2022-03",
    ),
    FreeSource(
        "legrand_infographie_nfc15100",
        "Legrand France",
        "Infographie norme NF C 15-100 (grand public)",
        "room-by-room slides: circuits, sections, breakers, number of points",
        "https://assets.legrand.com/editorial/legrandfr/normes/"
        "infographie-norme-nfc15100-grand-public.pdf",
    ),
    FreeSource(
        "hager_guide_nfc15100_2024",
        "Hager France",
        "Installation électrique dans l'habitat, guide réglementaire et normatif",
        "p. 24 (sections and breakers), p. 20 (lighting points)",
        "https://assets.sc.hager.com/fr/-/media/project/hagerdeep/france/hager/b2b-france/"
        "documentation/docs-solutions/hager_guide-nf-c-15-100_qzd218.pdf",
        edition="NF C 15-100 2024 update",
        accessed_on="2026-12-22",
    ),
    FreeSource(
        "abb_france_guide_nfc15100_2025",
        "ABB France",
        "Guide normatif, norme NF C 15-100",
        "p. 13 (sections and breakers), p. 24 (lighting points)",
        "https://media.adeo.com/media/4846409/media.pdf",
        edition="January 2025",
        accessed_on="2026-12-22",
    ),
    FreeSource(
        "ffie_guide_t10_logement",
        "FFIE",
        "Guide pratique, nouvelles dispositions logement selon la NF C 15-100",
        "sheet 5 (lighting points), sheet 8 (sections and breakers)",
        "https://www.perrin-electric.fr/upload/kcfinder/files/"
        "Guide_T10_Nouvelles_dispositions_logement.pdf",
        accessed_on="2026-12-22",
    ),
    FreeSource(
        "schneider_eig_neutral_sizing",
        "Schneider Electric",
        "Electrical Installation Guide (wiki), Sizing the neutral conductor",
        "Figure G67 (citing IEC 60364-5-52 Table E.52.1)",
        "https://www.electrical-installation.org/enwiki/Sizing_the_neutral_conductor",
    ),
    FreeSource(
        "baggini_neutral_sizing",
        "Angelo Baggini, University of Bergamo (Leonardo Energy)",
        "Neutral sizing in harmonic rich installations",
        "slide on reduction factors for four-core and five-core cables (citing "
        "IEC 60364-5-52 Annex D, 2001 edition, same values)",
        "https://www.slideshare.net/slideshow/neutral-sizing-power-cable/150038938",
    ),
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

_ALL += (
    FreeSource(
        "ucable_xlpe_catalogue",
        "Universal Cable (M) Berhad",
        "XLPE Catalogue",
        "Single-core Cu/XLPE/PVC 0.6/1 kV: dimensions p. 15, Table 20, Table 7a",
        "https://www.ucable.com.my/images/products/UC%20XLPE%20Catalogue.pdf",
    ),
    FreeSource(
        "buyawg_thermal_resistivity",
        "buyawg.com",
        "Appendix: thermal resistivity of materials (IEC 60287 values)",
        "PVC up to 3 kV 5.0, XLPE 3.5 K·m/W",
        "https://www.buyawg.com/item/tegories-appendix-thermal-resistivity-of-materials/"
        "vity-of-materials-thermal-resistivity-of-materials/23650",
    ),
    FreeSource(
        "lindstrom_kth_2011",
        "KTH Royal Institute of Technology",
        "L. Lindström, Evaluating impact on ampacity according to IEC-60287 (master thesis)",
        "Eqs. 4.2-4.3, skin and proximity effect formulas",
        "https://www.diva-portal.org/smash/get/diva2:511556/fulltext01.pdf",
        edition="November 2011",
    ),
    FreeSource(
        "karlstrand_jicable_2023",
        "Jicable'23",
        "J. Karlstrand, M. Hatlo, M. Hovde, Evaluation of thermal resistances T3 and T4 "
        "for touching formations in IEC 60287-2-1, paper P3-5",
        "Eqs. 2 and 4 (trefoil T4 with δ = 0.630, T3 factor 1.6)",
        "https://usercontent.one/wp/www.cablegrid.com/wp-content/uploads/2024/10/2023-P3-5.pdf",
        edition="June 2023",
    ),
    FreeSource(
        "abb_electrical_devices_2004",
        "ABB SACE",
        "Electrical installation handbook, Volume 2, Electrical devices (1SDC010001D0202)",
        "Table 8, Current carrying capacity of cables with PVC or EPR/XLPE insulation "
        "(methods A-B-C-E), pp. 38 to 40 of the handbook",
        "https://library.e.abb.com/public/11db6655d251f310c1256e9000373092/1SDC010001D0202.pdf",
        edition="2nd edition, 2004",
    ),
    FreeSource(
        "bicc_power_cables_2025",
        "BICC (Egypt)",
        "Power Cables Catalogue 2025",
        "p. 67, Stranded Copper Single Core XLPE Insulated 0.6/1 kV; conditions p. 21 and p. 67",
        "https://bicccables.com/wp-content/uploads/2025/07/Power-Cable-EN-Catalogue_June25_digital.pdf",
        edition="June 2025",
    ),
    FreeSource(
        "alfanar_lv_power_cables",
        "alfanar",
        "Low Voltage Power and Control Cables Technical Catalogue",
        "p. 38 (Cu/XLPE/PVC single core) and p. 40 (Al/XLPE/PVC single core), "
        "with their laying conditions",
        "https://media.alfanar.com/catalogs/cables_wires/LV_power_cables.pdf",
    ),
    FreeSource(
        "prysmian_asean_lv_electrical",
        "Prysmian Group (ASEAN)",
        "Electrical Information for Low Voltage Cables",
        "Tables 2.5 to 2.7 (factors), 3.1 to 3.7 (methods A1 to D2, pp. 20-26) and 3.9 to 3.11 "
        "(methods E, F, G, pp. 28-33), non-armoured cables",
        "https://asean.prysmian.com/sites/asean.prysmian.com/files/media/documents/"
        "241218%20-%20Prysmian%20Electrical%20Information%20for%20Low%20Voltage%20Cables.pdf",
        edition="file dated 2024-12-18",
    ),
    FreeSource(
        "schneider_eig_voltage_drop",
        "Schneider Electric",
        "Electrical Installation Guide (wiki), Maximum voltage drop limit",
        "Figure G27 (citing IEC 60364-5-52 Table G.52.1)",
        "https://www.electrical-installation.org/enwiki/Maximum_voltage_drop_limit",
    ),
    FreeSource(
        "cabledatasheet_voltage_drop",
        "cabledatasheet.com",
        "Maximum value of voltage drop, IEC 60364-5-52",
        "Table G.52.1, notes and formula (ρ1 = 1.25 × ρ20)",
        "https://cabledatasheet.com/faq-about-cable/maximum-value-of-voltage-drop-iec-60364-5-52",
    ),
    FreeSource(
        "mycableengineering_iec60228",
        "myCableEngineering",
        "IEC 60228 DC resistance",
        "Table of maximum DC resistance at 20 °C, class 2 conductors (plain copper, aluminium)",
        "https://mycableengineering.com/knowledge-base/iec-60228-dc-resistance",
    ),
    FreeSource(
        "bayka_conductor_resistance",
        "Bayka (Bayerische Kabelwerke)",
        "Conductor resistance",
        "Table: conductor resistance at 20 °C to VDE 0295 / IEC 60228, classes 1 and 2",
        "https://www.bayka.de/en/service/technical-information/conductor-resistance",
    ),
)

SOURCES: dict[str, FreeSource] = {source.id: source for source in _ALL}
