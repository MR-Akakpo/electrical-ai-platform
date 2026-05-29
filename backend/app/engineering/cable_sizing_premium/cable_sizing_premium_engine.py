from app.engineering.short_circuit.schneider_icc_engine import (
    estimate_icc_aval_a50,
    validate_breaking_capacity,
)

import math

from app.services.calculations.cables.voltage_drop import calculate_voltage_drop
from app.engineering.iec_ampacity.iec_ampacity_tables import get_ampacity_table
from app.engineering.standards.schneider_nfc.cable_reference_tables import (
    schneider_non_buried_k_final,
    schneider_buried_k_final,
    schneider_ampacity_table,
)


STANDARD_SECTIONS_MM2 = [
    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120,
    150, 185, 240, 300, 400, 500, 630, 800, 1000
]


BASE_AMPACITY_COPPER_XLPE = {
    1.5: 19,
    2.5: 26,
    4: 35,
    6: 45,
    10: 63,
    16: 85,
    25: 112,
    35: 138,
    50: 168,
    70: 213,
    95: 258,
    120: 299,
    150: 344,
    185: 392,
    240: 461,
    300: 530,
    400: 634,
    500: 729,
    630: 843,
    800: 950,
    1000: 1080,
}


def normalize(value):
    return str(value or "").strip().lower()


def calculate_design_current(
    input_mode="kw",
    power_kw=None,
    power_kva=None,
    current_a=None,
    voltage_v=400,
    power_factor=None,
    system_type="three_phase",
    current_type="AC",
    efficiency=None,
):
    mode = normalize(input_mode)
    system = normalize(system_type)
    ctype = normalize(current_type)
    pf = power_factor or 1
    eff = efficiency or 1

    if mode == "current_a":
        return round(float(current_a or 0), 2)

    if mode == "kva":
        s_va = float(power_kva or 0) * 1000
        if ctype == "dc":
            return round(s_va / voltage_v, 2)
        if system == "three_phase":
            return round(s_va / (math.sqrt(3) * voltage_v), 2)
        return round(s_va / voltage_v, 2)

    p_w = float(power_kw or 0) * 1000

    if ctype == "dc":
        return round(p_w / (voltage_v * eff), 2)

    if system == "three_phase":
        return round(p_w / (math.sqrt(3) * voltage_v * pf * eff), 2)

    return round(p_w / (voltage_v * pf * eff), 2)


def calculate_apparent_power_kva(
    power_kw,
    power_factor,
    current_a,
    voltage_v,
    system_type,
    current_type,
):
    if power_kw is not None and power_factor:
        return round(power_kw / power_factor, 2)

    if normalize(current_type) == "dc":
        return round(voltage_v * current_a / 1000, 2)

    if normalize(system_type) == "three_phase":
        return round(math.sqrt(3) * voltage_v * current_a / 1000, 2)

    return round(voltage_v * current_a / 1000, 2)


def material_factor(material):
    return 1.0 if normalize(material) in ["copper", "cuivre", "cu"] else 0.78


def insulation_factor(insulation):
    insulation = normalize(insulation)
    if insulation in ["xlpe", "epr", "hepr"]:
        return 1.0
    if insulation in ["pvc", "lszh"]:
        return 0.82
    return 0.9


def temperature_factor(temp_c, insulation):
    insulation = normalize(insulation)

    if insulation in ["pvc", "lszh"]:
        if temp_c <= 30:
            return 1.00
        if temp_c <= 35:
            return 0.94
        if temp_c <= 40:
            return 0.87
        if temp_c <= 45:
            return 0.79
        if temp_c <= 50:
            return 0.71
        return 0.58

    if temp_c <= 30:
        return 1.00
    if temp_c <= 35:
        return 0.96
    if temp_c <= 40:
        return 0.91
    if temp_c <= 45:
        return 0.87
    if temp_c <= 50:
        return 0.82
    if temp_c <= 55:
        return 0.76
    return 0.71


def grouping_factor(circuits):
    c = int(circuits or 1)
    if c <= 1:
        return 1.00
    if c == 2:
        return 0.80
    if c == 3:
        return 0.70
    if c == 4:
        return 0.65
    if c == 5:
        return 0.60
    if c == 6:
        return 0.57
    if c <= 9:
        return 0.52
    return 0.50


def installation_factor(method):
    method = normalize(method)

    return {
        "free_air": 1.00,
        "perforated_tray": 1.00,
        "ladder": 1.00,
        "cable_tray": 0.95,
        "conduit": 0.85,
        "trunking": 0.85,
        "buried": 0.90,
        "underground": 0.90,
        "direct_buried": 0.90,
        "a": 0.89,
        "b": 0.94,
        "c": 1.00,
        "d": 0.90,
    }.get(method, 0.90)


def harmonic_factor(thdi_percent):
    thdi = float(thdi_percent or 0)

    if thdi >= 40:
        return 0.75
    if thdi >= 25:
        return 0.85
    if thdi >= 15:
        return 0.92
    return 1.00


def k_factor(material, insulation):
    material = normalize(material)
    insulation = normalize(insulation)

    if material in ["aluminum", "aluminium", "al"]:
        return 94 if insulation in ["xlpe", "epr", "hepr"] else 76

    return 143 if insulation in ["xlpe", "epr", "hepr"] else 115


def short_circuit_withstand_ka(section_mm2, parallel_count, material, insulation, fault_duration_s):
    k = k_factor(material, insulation)
    total_section = section_mm2 * parallel_count
    current_a = k * total_section / math.sqrt(fault_duration_s)
    return round(current_a / 1000, 3)



# =========================================================
# ENGINEERING OPTIMIZER V1
# =========================================================



STANDARD_BREAKER_RATINGS_A = [
    6, 10, 16, 20, 25, 32, 40, 50, 63, 80, 100,
    125, 160, 200, 250, 320, 400, 500, 630,
    800, 1000, 1250, 1600, 2000, 2500, 3200
]

STANDARD_BREAKING_CAPACITIES_KA = [
    6, 10, 16, 25, 36, 50, 65, 70, 85, 100, 150
]


def select_protection_device(required_current_a, corrected_ampacity_total_a, fault_current_ka):
    selected_in = None

    for rating in STANDARD_BREAKER_RATINGS_A:
        if rating >= required_current_a and rating <= corrected_ampacity_total_a:
            selected_in = rating
            break

    selected_icu = None

    for icu in STANDARD_BREAKING_CAPACITIES_KA:
        if icu >= fault_current_ka:
            selected_icu = icu
            break

    compliant = selected_in is not None and selected_icu is not None

    return {
        "protection_type": (
            "MCB" if selected_in and selected_in <= 125
            else "MCCB" if selected_in and selected_in <= 1600
            else "ACB" if selected_in
            else None
        ),
        "rated_current_a": selected_in,
        "breaking_capacity_ka": selected_icu,
        "rule": "IB_design <= In <= Iz and Icu >= Ik",
        "ib_le_in": selected_in is not None and required_current_a <= selected_in,
        "in_le_iz": selected_in is not None and selected_in <= corrected_ampacity_total_a,
        "icu_ge_ik": selected_icu is not None and selected_icu >= fault_current_ka,
        "compliant": compliant,
    }



def engineering_score(
    parallel_count,
    section_mm2,
    total_copper_mm2,
):
    score = total_copper_mm2

    # Penalize too many parallels
    if parallel_count == 2:
        score *= 1.05

    elif parallel_count == 3:
        score *= 1.20

    elif parallel_count >= 4:
        score *= 1.45

    # Penalize very small sections in power feeders
    if section_mm2 < 95:
        score *= 1.25

    elif section_mm2 < 150:
        score *= 1.10

    # Favor industrial standard sections
    if section_mm2 in [185, 240, 300]:
        score *= 0.92

    return round(score, 2)






def determine_dominant_constraint(option):
    margins = {}

    try:
        margins["ampacity"] = (
            option["corrected_ampacity_total_a"]
            - option["required_current_a"]
        ) / option["required_current_a"]

        vd_limit = float(option.get("max_voltage_drop_percent", 5.0) or 5.0)

        margins["voltage_drop"] = (
            vd_limit - option["voltage_drop_percent"]
        ) / vd_limit

        margins["short_circuit"] = (
            option["short_circuit_withstand_ka"]
            - option["fault_current_ka"]
        ) / option["fault_current_ka"]

        dominant = min(
            margins,
            key=margins.get
        )

        mapping = {
            "ampacity": "THERMAL_AMPACITY_LIMIT",
            "voltage_drop": "VOLTAGE_DROP_LIMIT",
            "short_circuit": "SHORT_CIRCUIT_LIMIT",
        }

        return {
            "dominant_constraint": mapping[dominant],
            "constraint_margins": {
                k: round(v, 3)
                for k, v in margins.items()
            }
        }

    except Exception:
        return {
            "dominant_constraint": "UNDETERMINED",
            "constraint_margins": {}
        }





def determine_functional_sizing_driver(option):
    reasons = []

    if option["voltage_drop_percent"] >= 0.80 * 5.0:
        reasons.append("VOLTAGE_DROP_SIGNIFICANT")

    if option["corrected_ampacity_total_a"] <= 1.25 * option["required_current_a"]:
        reasons.append("AMPACITY_SIGNIFICANT")

    if option["short_circuit_withstand_ka"] <= 1.25 * option["fault_current_ka"]:
        reasons.append("SHORT_CIRCUIT_SIGNIFICANT")

    if not reasons:
        reasons.append("BALANCED_ENGINEERING_MARGIN")

    return reasons



def build_comparative_analysis(compliant_options):
    if not compliant_options:
        return {
            "status": "NO_COMPLIANT_OPTION",
            "message": "Aucune option conforme disponible pour comparaison.",
            "top_options": [],
        }

    top = compliant_options[:8]

    analysis = []
    for option in top:
        iz_margin_percent = (
            (option["corrected_ampacity_total_a"] - option["required_current_a"])
            / option["required_current_a"]
            * 100
        )

        vd_margin_percent = (
            option["voltage_drop_percent"]
        )

        analysis.append({
            "solution": option["solution_label"],
            "parallel_count": option["parallel_count"],
            "section_mm2": option["section_mm2"],
            "equivalent_section_mm2": option["equivalent_section_mm2"],
            "iz_total_a": option["corrected_ampacity_total_a"],
            "required_current_a": option["required_current_a"],
            "iz_margin_percent": round(iz_margin_percent, 2),
            "voltage_drop_percent": vd_margin_percent,
            "short_circuit_withstand_ka": option["short_circuit_withstand_ka"],
            "engineering_score": option["optimization_score"],
            "interpretation": (
                "Option optimisée recommandée"
                if option == top[0]
                else "Option conforme alternative"
            ),
        })

    return {
        "status": "COMPARISON_AVAILABLE",
        "recommended_solution": analysis[0],
        "top_options": analysis,
        "engineering_note": (
            "La solution retenue est choisie par compromis entre conformité, "
            "nombre de cables parallèles, section industrielle et réalisme de pose."
        ),
    }


def build_recommendations(selected, global_factor):
    recommendations = []

    if selected:
        recommendations.append(
            "Solution cable conforme trouvée avec validation ampacité, chute de tension et tenue thermique court-circuit."
        )

        if selected["parallel_count"] > 1:
            recommendations.append(
                "Câbles en parallèle : verifier même section, même longueur, même parcours, même mode de pose et raccordement équilibré."
            )
    else:
        recommendations.append(
            "Aucune solution conforme dans les limites testées. Étudier busbar, section superieure constructeur, réduction groupement, ventilation ou modification du mode de pose."
        )

    if global_factor < 0.75:
        recommendations.append(
            "Déclassement global severe : verifier temperature, groupement, ventilation et méthode de pose réelle."
        )

    recommendations.append(
        "Validation finale à confirmer avec tables IEC/NF applicables, fiches constructeur et contraintes réelles du chantier."
    )

    return recommendations


def run_premium_cable_sizing(
    input_mode="kw",
    power_kw=None,
    power_kva=None,
    current_a=None,
    voltage_v=400,
    power_factor=None,
    system_type="three_phase",
    current_type="AC",
    conductor_material="copper",
    insulation_type="xlpe",
    installation_method="perforated_tray",
    ambient_temperature_c=30,
    grouped_circuits=1,
    cable_length_m=10,
    max_voltage_drop_percent=5,
    fault_current_ka=10,
    fault_duration_s=1,
    earthing_system="TN-S",
    load_type="standard",
    environment="industrial",
    thdi_percent=0,
    future_margin_percent=20,
    efficiency=None,
    parallel_cables=1,
):
    ib = calculate_design_current(
        input_mode=input_mode,
        power_kw=power_kw,
        power_kva=power_kva,
        current_a=current_a,
        voltage_v=voltage_v,
        power_factor=power_factor,
        system_type=system_type,
        current_type=current_type,
        efficiency=efficiency,
    )

    apparent_power_kva = calculate_apparent_power_kva(
        power_kw=power_kw,
        power_factor=power_factor,
        current_a=ib,
        voltage_v=voltage_v,
        system_type=system_type,
        current_type=current_type,
    )

    required_current = ib * (1 + future_margin_percent / 100)
    buried_methods = {
        "buried",
        "underground",
        "direct_buried",
        "buried_conduit",
        "underground_conduit",
        "duct_bank",
        "conduit_buried",
        "fourreau",
    }

    installation_method_key = str(installation_method or "").strip().lower()
    is_buried_installation = installation_method_key in buried_methods

    if is_buried_installation:

        schneider_k = schneider_buried_k_final(
            installation_method=installation_method,
            buried_spacing=locals().get("buried_spacing", "touching"),
            buried_circuits=grouped_circuits,
            buried_layers=locals().get("layers", 1),
            soil_nature=locals().get("soil_nature", "normal"),
            soil_temperature_c=locals().get("soil_temperature_c", 20),
            insulation_type=insulation_type,
            third_harmonic_percent=thdi_percent,
            cables_per_phase=parallel_cables,
            symmetry_respected=True,
        )

    else:

        schneider_k = schneider_non_buried_k_final(
            installation_method=installation_method,
            grouped_circuits=grouped_circuits,
            layers=locals().get("layers", 1),
            ambient_temperature_c=ambient_temperature_c,
            insulation_type=insulation_type,
            third_harmonic_percent=thdi_percent,
            cables_per_phase=parallel_cables,
            symmetry_respected=True,
        )

    global_factor = schneider_k["K_final"]
    loaded_conductors = int(locals().get("loaded_conductors", 3) or 3)

    base_ampacity_table = schneider_ampacity_table(
        is_buried=is_buried_installation,
        selection_letter=schneider_k.get("selection_letter"),
        conductor_material=conductor_material,
        insulation_type=insulation_type,
        loaded_conductors=loaded_conductors,
    )

    factors = {
        "selection_letter": schneider_k.get("selection_letter"),
        "K1": schneider_k.get("K1"),
        "K2": schneider_k.get("K2"),
        "K3": schneider_k.get("K3"),
        "K4": schneider_k.get("K4"),
        "K5": schneider_k.get("K5"),
        "K6": schneider_k.get("K6"),
        "K7": schneider_k.get("K7"),
        "Kn": schneider_k.get("Kn"),
        "Ks": schneider_k.get("Ks"),
        "formula": schneider_k.get("formula"),
        "status": schneider_k.get("status"),
    }


    evaluated_options = []
    compliant_options = []

    max_parallel = max(int(parallel_cables or 1), 4)

    for parallel_count in range(1, max_parallel + 1):
        for section in STANDARD_SECTIONS_MM2:
            base_ampacity = base_ampacity_table.get(section, 0)
            corrected_one = base_ampacity * global_factor
            corrected_total = corrected_one * parallel_count

            vd = calculate_voltage_drop(
                current=required_current,
                voltage=voltage_v,
                length_m=cable_length_m,
                section_mm2=section,
                material=conductor_material,
                power_factor=power_factor or 1,
                phase="three" if system_type == "three_phase" else "single",
                cable_type="multicore",
                insulation=insulation_type,
                current_type=current_type,
                parallel_cables=parallel_count,
            )

            sc_ka = short_circuit_withstand_ka(
                section_mm2=section,
                parallel_count=parallel_count,
                material=conductor_material,
                insulation=insulation_type,
                fault_duration_s=fault_duration_s,
            )

            protection = select_protection_device(
                required_current_a=required_current,
                corrected_ampacity_total_a=corrected_total,
                fault_current_ka=fault_current_ka,
            )

            checks = {
                "ampacity_ok": corrected_total >= required_current,
                "voltage_drop_ok": vd["voltage_drop_percent"] <= max_voltage_drop_percent,
                "short_circuit_ok": sc_ka >= fault_current_ka,
                "protection_ok": protection["compliant"],
            }

            rejection_reasons = []

            # Engineering constructability rules:
            # - Do not use parallel small conductors for ordinary feeders.
            # - Parallel conductors are reserved for high-current / large-section applications.
            if parallel_count > 1 and section < 50:
                rejection_reasons.append(
                    "Parallel small-section conductors rejected by constructability rule"
                )

            if required_current <= 125 and parallel_count > 1:
                rejection_reasons.append(
                    "Parallel conductors rejected for small feeder <= 125 A"
                )
            if not checks["ampacity_ok"]:
                rejection_reasons.append("IZ corrige total insuffisant")
            if not checks["voltage_drop_ok"]:
                rejection_reasons.append("Chute de tension superieure à la limite")
            if not checks["short_circuit_ok"]:
                rejection_reasons.append("Tenue thermique court-circuit insuffisante")
            if not checks["protection_ok"]:
                rejection_reasons.append("Protection non compatible avec IB, Iz ou Ik")

            dominant_constraint_data = determine_dominant_constraint({
                "corrected_ampacity_total_a": corrected_total,
                "required_current_a": required_current,
                "voltage_drop_percent": vd["voltage_drop_percent"],
                "short_circuit_withstand_ka": sc_ka,
                "fault_current_ka": fault_current_ka,
            })

            option = {
                "parallel_count": parallel_count,
                "section_mm2": section,
                "solution_label": f"{parallel_count} x {section} mm2",
                "equivalent_section_mm2": section * parallel_count,
                "base_ampacity_a": round(base_ampacity, 2),
                "corrected_ampacity_one_cable_a": round(corrected_one, 2),
                "corrected_ampacity_total_a": round(corrected_total, 2),
                "required_current_a": round(required_current, 2),
                "current_per_cable_a": round(required_current / parallel_count, 2),
                "voltage_drop_percent": vd["voltage_drop_percent"],
                "voltage_drop_details": vd,
                "short_circuit_withstand_ka": sc_ka,
                "fault_current_ka": fault_current_ka,
                "protection": protection,
                "checks": checks,
                "rejection_reasons": rejection_reasons,
                "compliant": all(checks.values()) and len(rejection_reasons) == 0,
                
"dominant_constraint": dominant_constraint_data["dominant_constraint"],
                "functional_sizing_drivers": determine_functional_sizing_driver({
                    "corrected_ampacity_total_a": corrected_total,
                    "required_current_a": required_current,
                    "voltage_drop_percent": vd["voltage_drop_percent"],
                    "short_circuit_withstand_ka": sc_ka,
                    "fault_current_ka": fault_current_ka,
                }),
                "constraint_margins": dominant_constraint_data["constraint_margins"],

                "optimization_score": engineering_score(

                    parallel_count=parallel_count,
                    section_mm2=section,
                    total_copper_mm2=section * parallel_count,
                ),
            }

            evaluated_options.append(option)

            if option["compliant"]:
                compliant_options.append(option)

    compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["optimization_score"],
            item["parallel_count"],
            item["section_mm2"],
        )
    )

    selected = compliant_options[0] if compliant_options else None

    schneider_icc = None
    schneider_breaking_capacity_check = None

    if selected:
        try:
            schneider_icc = estimate_icc_aval_a50(
                icc_amont_ka=fault_current_ka,
                material=conductor_material,
                section=selected["section_mm2"],
                length_m=cable_length_m,
                network_type="three_phase_400v",
            )

            selected_breaking_capacity = (
                selected.get("protection", {}).get("breaking_capacity_ka")
                or selected.get("breaking_capacity_ka")
                or selected.get("breaker_breaking_capacity_ka")
            )

            if selected_breaking_capacity is not None:
                schneider_breaking_capacity_check = validate_breaking_capacity(
                    icc_ka=schneider_icc["icc_aval_ka"],
                    breaking_capacity_ka=selected_breaking_capacity,
                )

        except Exception as exc:
            schneider_icc = {
                "method": "SCHNEIDER_A50_TABLE",
                "status": "ERROR",
                "error": str(exc),
            }


    return {
        "status": "COMPLIANT" if selected else "NON_COMPLIANT",
        "current": ib,
        "design_current_a": ib,
        "apparent_power_kva": apparent_power_kva,
        "required_current_with_margin_a": round(required_current, 2),
        "global_correction_factor": round(global_factor, 3),
        "correction_factors": factors,
        "selected_cable": selected,
        "short_circuit_schneider_a50": schneider_icc,
        "breaking_capacity_schneider_check": schneider_breaking_capacity_check,

        "optimized_cable": {
            "compliant": selected is not None,
            "selected": selected,
            "message": (
                "Compliant optimized cable solution selected."
                if selected
                else "No compliant cable solution found."
            ),
            "evaluated_options_count": len(evaluated_options),
            "compliant_options_count": len(compliant_options),
        },
        "evaluated_options_count": len(evaluated_options),
        "evaluated_options": evaluated_options,
        "compliant_options": compliant_options[:20],
        "comparative_analysis": build_comparative_analysis(compliant_options),
        "recommendations": build_recommendations(selected, global_factor),
        "references": [
            "IEC 60364-5-52",
            "IEC 60364-5-54",
            "IEC 60949",
            "IEC 60947-2",
            "NF C 15-100",
        ],
        "input_summary": {
            "input_mode": input_mode,
            "power_kw": power_kw,
            "power_kva": power_kva,
            "current_a": current_a,
            "voltage_v": voltage_v,
            "system_type": system_type,
            "current_type": current_type,
            "power_factor": power_factor,
            "efficiency": efficiency,
            "conductor_material": conductor_material,
            "insulation_type": insulation_type,
            "installation_method": installation_method,
            "ambient_temperature_c": ambient_temperature_c,
            "grouped_circuits": grouped_circuits,
            "cable_length_m": cable_length_m,
            "max_voltage_drop_percent": max_voltage_drop_percent,
            "fault_current_ka": fault_current_ka,
            "fault_duration_s": fault_duration_s,
            "earthing_system": earthing_system,
            "load_type": load_type,
            "environment": environment,
            "thdi_percent": thdi_percent,
            "future_margin_percent": future_margin_percent,
            "max_parallel_tested": max_parallel,
        },
    }





