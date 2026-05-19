import math


STANDARD_SECTIONS_MM2 = [
    1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120,
    150, 185, 240, 300, 400, 500, 630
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
}


def calculate_design_current(
    input_mode: str,
    voltage_v: float,
    system_type: str,
    current_type: str,
    power_kw: float | None = None,
    power_kva: float | None = None,
    current_a: float | None = None,
    power_factor: float | None = None,
    efficiency: float | None = None,
) -> float:
    input_mode = (input_mode or "kw").lower()
    system_type = (system_type or "three_phase").lower()
    current_type = (current_type or "AC").upper()
    power_factor = power_factor or 1.0
    efficiency = efficiency or 1.0

    if input_mode == "current_a":
        return round(float(current_a or 0), 2)

    if input_mode == "kva":
        s_va = float(power_kva or 0) * 1000
        if current_type == "DC":
            return round(s_va / voltage_v, 2)
        if system_type == "three_phase":
            return round(s_va / (math.sqrt(3) * voltage_v), 2)
        return round(s_va / voltage_v, 2)

    p_w = float(power_kw or 0) * 1000

    if current_type == "DC":
        return round(p_w / (voltage_v * efficiency), 2)

    if system_type == "three_phase":
        return round(p_w / (math.sqrt(3) * voltage_v * power_factor * efficiency), 2)

    return round(p_w / (voltage_v * power_factor * efficiency), 2)


def calculate_apparent_power_kva(
    power_kw: float | None,
    power_factor: float | None,
    current_a: float,
    voltage_v: float,
    system_type: str,
    current_type: str,
) -> float:
    if power_kw is not None and power_factor:
        return round(power_kw / power_factor, 2)

    if current_type.upper() == "DC":
        return round((voltage_v * current_a) / 1000, 2)

    if system_type == "three_phase":
        return round((math.sqrt(3) * voltage_v * current_a) / 1000, 2)

    return round((voltage_v * current_a) / 1000, 2)


def material_factor(material: str) -> float:
    return 1.0 if (material or "").lower() == "copper" else 0.78


def insulation_factor(insulation: str) -> float:
    insulation = (insulation or "xlpe").lower()

    factors = {
        "xlpe": 1.00,
        "epr": 0.98,
        "hepr": 0.98,
        "pvc": 0.82,
        "lszh": 0.82,
        "pe": 0.90,
        "rubber": 0.88,
        "mineral": 1.05,
        "silicone": 0.95,
    }

    return factors.get(insulation, 0.90)


def ambient_temperature_factor(temperature_c: float, insulation: str) -> float:
    insulation = (insulation or "xlpe").lower()
    high_temp = insulation in ["xlpe", "epr", "hepr", "silicone", "mineral"]

    if high_temp:
        if temperature_c <= 30:
            return 1.00
        if temperature_c <= 40:
            return 0.91
        if temperature_c <= 50:
            return 0.82
        if temperature_c <= 60:
            return 0.71
        return 0.58

    if temperature_c <= 30:
        return 1.00
    if temperature_c <= 40:
        return 0.87
    if temperature_c <= 50:
        return 0.71
    return 0.50


def grouping_factor(grouped_circuits: int) -> float:
    if grouped_circuits <= 1:
        return 1.00
    if grouped_circuits == 2:
        return 0.80
    if grouped_circuits == 3:
        return 0.70
    if grouped_circuits <= 6:
        return 0.57
    if grouped_circuits <= 9:
        return 0.52
    return 0.50


def installation_factor(method: str) -> float:
    method = (method or "perforated_tray").lower()

    factors = {
        "free_air": 1.00,
        "perforated_tray": 1.00,
        "ladder": 1.00,
        "cleats": 1.00,
        "cable_tray": 0.95,
        "solid_tray": 0.85,
        "conduit": 0.85,
        "trunking": 0.85,
        "duct": 0.82,
        "embedded": 0.85,
        "buried": 0.90,
        "underground": 0.90,
        "direct_buried": 0.90,
        "thermal_insulation": 0.65,
        "A": 0.89,
        "B": 0.94,
        "C": 1.00,
        "D": 1.12,
        "a": 0.89,
        "b": 0.94,
        "c": 1.00,
        "d": 1.12,
    }

    return factors.get(method, 0.85)


def harmonic_factor(thdi_percent: float) -> float:
    if thdi_percent >= 40:
        return 0.75
    if thdi_percent >= 25:
        return 0.85
    if thdi_percent >= 15:
        return 0.92
    return 1.00


def voltage_drop_percent(
    current_a: float,
    length_m: float,
    voltage_v: float,
    section_mm2: float,
    material: str,
    power_factor: float,
    system_type: str,
    current_type: str,
) -> float:
    rho = 0.0225 if (material or "").lower() == "copper" else 0.036
    resistance_ohm = rho * length_m / section_mm2
    pf = power_factor or 1.0

    if current_type.upper() == "DC":
        drop_v = 2 * current_a * resistance_ohm
    elif system_type == "three_phase":
        drop_v = math.sqrt(3) * current_a * resistance_ohm * pf
    else:
        drop_v = 2 * current_a * resistance_ohm * pf

    return round((drop_v / voltage_v) * 100, 3)


def short_circuit_withstand_a(
    section_mm2: float,
    material: str,
    insulation: str,
    fault_duration_s: float,
) -> float:
    material = (material or "copper").lower()
    insulation = (insulation or "xlpe").lower()

    if material == "copper" and insulation in ["xlpe", "epr", "hepr"]:
        k = 143
    elif material == "copper":
        k = 115
    elif insulation in ["xlpe", "epr", "hepr"]:
        k = 94
    else:
        k = 76

    return round((k * section_mm2) / math.sqrt(fault_duration_s), 2)


def build_recommendations(
    selected: dict | None,
    thdi_percent: float,
    earthing_system: str,
    installation_method: str,
    global_correction_factor: float,
) -> list[str]:
    recommendations = []

    if selected:
        recommendations.append(
            "La section sélectionnée satisfait les critères principaux : intensité admissible corrigée, chute de tension et tenue thermique au court-circuit."
        )
    else:
        recommendations.append(
            "Aucune section normalisée ne satisfait toutes les contraintes. Étudier câbles en parallèle, réduction de longueur, changement de mode de pose ou canalisation préfabriquée."
        )

    if global_correction_factor < 0.75:
        recommendations.append(
            "Le facteur global de déclassement est sévère. Vérifier température, groupement, mode de pose et ventilation."
        )

    if thdi_percent >= 15:
        recommendations.append(
            "Taux harmonique significatif. Vérifier échauffement supplémentaire, conducteur neutre et déclassement harmonique."
        )

    if earthing_system.upper() == "TN-C":
        recommendations.append(
            "Régime TN-C détecté. Vérifier strictement la continuité et la section du conducteur PEN."
        )

    if installation_method in ["buried", "underground", "direct_buried"]:
        recommendations.append(
            "Pose enterrée détectée. Vérifier résistivité thermique du sol, profondeur, espacement et conditions réelles de pose."
        )

    recommendations.append(
        "Validation finale à confirmer avec les tables normatives applicables, les données constructeur et les règles locales du projet."
    )

    return recommendations


def run_premium_cable_sizing(
    input_mode: str = "kw",
    power_kw: float | None = None,
    power_kva: float | None = None,
    current_a: float | None = None,
    voltage_v: float = 400,
    power_factor: float | None = None,
    system_type: str = "three_phase",
    current_type: str = "AC",
    conductor_material: str = "copper",
    insulation_type: str = "xlpe",
    installation_method: str = "perforated_tray",
    ambient_temperature_c: float = 30,
    grouped_circuits: int = 1,
    cable_length_m: float = 10,
    max_voltage_drop_percent: float = 5,
    fault_current_ka: float = 10,
    fault_duration_s: float = 1,
    earthing_system: str = "TN-S",
    load_type: str = "standard",
    environment: str = "industrial",
    thdi_percent: float = 0,
    future_margin_percent: float = 20,
    efficiency: float | None = None,
    parallel_cables: int = 1,
):
    design_current = calculate_design_current(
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
        current_a=design_current,
        voltage_v=voltage_v,
        system_type=system_type,
        current_type=current_type,
    )

    required_current = design_current * (1 + future_margin_percent / 100)

    factors = {
        "material_factor": material_factor(conductor_material),
        "insulation_factor": insulation_factor(insulation_type),
        "temperature_factor": ambient_temperature_factor(ambient_temperature_c, insulation_type),
        "grouping_factor": grouping_factor(grouped_circuits),
        "installation_factor": installation_factor(installation_method),
        "harmonic_factor": harmonic_factor(thdi_percent),
        "parallel_cables_factor": parallel_cables,
    }

    global_correction_factor = 1.0
    for value in factors.values():
        global_correction_factor *= value

    evaluated_options = []
    selected = None

    for section in STANDARD_SECTIONS_MM2:
        base_ampacity = BASE_AMPACITY_COPPER_XLPE[section]
        corrected_ampacity = base_ampacity * global_correction_factor

        vd = voltage_drop_percent(
            current_a=design_current,
            length_m=cable_length_m,
            voltage_v=voltage_v,
            section_mm2=section,
            material=conductor_material,
            power_factor=power_factor or 1,
            system_type=system_type,
            current_type=current_type,
        )

        withstand_a = short_circuit_withstand_a(
            section_mm2=section,
            material=conductor_material,
            insulation=insulation_type,
            fault_duration_s=fault_duration_s,
        )

        option = {
            "section_mm2": section,
            "base_ampacity_a": base_ampacity,
            "corrected_ampacity_a": round(corrected_ampacity, 2),
            "voltage_drop_percent": vd,
            "short_circuit_withstand_a": withstand_a,
            "short_circuit_withstand_ka": round(withstand_a / 1000, 2),
            "required_current_a": round(required_current, 2),
            "fault_current_ka": fault_current_ka,
            "ampacity_ok": corrected_ampacity >= required_current,
            "voltage_drop_ok": vd <= max_voltage_drop_percent,
            "short_circuit_ok": withstand_a >= fault_current_ka * 1000,
        }

        option["compliant"] = (
            option["ampacity_ok"]
            and option["voltage_drop_ok"]
            and option["short_circuit_ok"]
        )

        evaluated_options.append(option)

        if option["compliant"] and selected is None:
            selected = option

    recommendations = build_recommendations(
        selected=selected,
        thdi_percent=thdi_percent,
        earthing_system=earthing_system,
        installation_method=installation_method,
        global_correction_factor=global_correction_factor,
    )

    references = [
        {
            "type": "NORMATIVE_REFERENCE",
            "code": "IEC 60364-5-52",
            "scope": "Selection and erection of wiring systems, installation methods, correction factors and voltage drop.",
        },
        {
            "type": "NORMATIVE_REFERENCE",
            "code": "IEC 60364-5-54",
            "scope": "Protective conductors, PE/PEN and earthing arrangements.",
        },
        {
            "type": "NORMATIVE_REFERENCE",
            "code": "IEC 60949",
            "scope": "Thermally permissible short-circuit currents of cables.",
        },
        {
            "type": "LOCAL_REFERENCE",
            "code": "NF C 15-100",
            "scope": "Low-voltage electrical installations and protection requirements.",
        },
    ]

    return {
        "status": "COMPLIANT" if selected else "NON_COMPLIANT",
        "current": design_current,
        "design_current_a": design_current,
        "apparent_power_kva": apparent_power_kva,
        "required_current_with_margin_a": round(required_current, 2),
        "global_correction_factor": round(global_correction_factor, 3),
        "correction_factors": factors,
        "selected_cable": selected,
        "optimized_cable": {
            "compliant": selected is not None,
            "selected": selected,
            "message": (
                "Compliant cable selected."
                if selected
                else "No compliant cable found for the provided engineering assumptions."
            ),
            "evaluated_options_count": len(evaluated_options),
        },
        "evaluated_options_count": len(evaluated_options),
        "evaluated_options": evaluated_options,
        "recommendations": recommendations,
        "references": references,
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
            "parallel_cables": parallel_cables,
        },
    }
