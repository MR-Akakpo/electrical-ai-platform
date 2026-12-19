import math

RESISTIVITY_20_OHM_MM2_PER_M = {
    "copper": 0.017241,
    "cuivre": 0.017241,
    "cu": 0.017241,
    "aluminum": 0.028264,
    "aluminium": 0.028264,
    "al": 0.028264,
}

TEMPERATURE_COEFFICIENT_PER_C = {
    "copper": 0.00393,
    "cuivre": 0.00393,
    "cu": 0.00393,
    "aluminum": 0.00403,
    "aluminium": 0.00403,
    "al": 0.00403,
}

DEFAULT_OPERATING_TEMPERATURE_C = {
    "pvc": 70,
    "lszh": 70,
    "xlpe": 90,
    "epr": 90,
    "hepr": 90,
}

DEFAULT_REACTANCE_OHM_PER_KM = {
    "multicore": 0.08,
    "single_core": 0.10,
    "single_core_trefoil": 0.08,
    "single_core_spaced": 0.12,
}


def normalize(value):
    return str(value or "").strip().lower()


def get_operating_temperature_c(insulation, operating_temperature_c=None):
    if operating_temperature_c is not None:
        return float(operating_temperature_c)

    return DEFAULT_OPERATING_TEMPERATURE_C.get(
        normalize(insulation),
        90
    )


def calculate_resistance_ohm(
    material,
    length_m,
    section_mm2,
    insulation="xlpe",
    operating_temperature_c=None,
    parallel_cables=1,
):
    mat = normalize(material)
    rho_20 = RESISTIVITY_20_OHM_MM2_PER_M.get(
        mat,
        RESISTIVITY_20_OHM_MM2_PER_M["copper"]
    )
    alpha = TEMPERATURE_COEFFICIENT_PER_C.get(
        mat,
        TEMPERATURE_COEFFICIENT_PER_C["copper"]
    )

    theta = get_operating_temperature_c(
        insulation,
        operating_temperature_c
    )

    rho_theta = rho_20 * (1 + alpha * (theta - 20))

    return rho_theta * length_m / (
        section_mm2 * max(int(parallel_cables or 1), 1)
    )


def calculate_reactance_ohm(
    cable_type,
    length_m,
    parallel_cables=1,
):
    x_km = DEFAULT_REACTANCE_OHM_PER_KM.get(
        normalize(cable_type),
        DEFAULT_REACTANCE_OHM_PER_KM["multicore"]
    )

    return x_km * length_m / 1000 / max(int(parallel_cables or 1), 1)


def calculate_voltage_drop(
    current,
    voltage,
    length_m,
    section_mm2,
    material,
    power_factor,
    phase,
    cable_type="multicore",
    insulation="xlpe",
    current_type="AC",
    operating_temperature_c=None,
    parallel_cables=1,
):
    pf = min(max(float(power_factor or 1), 0), 1)
    sin_phi = math.sqrt(max(0, 1 - pf**2))

    resistance = calculate_resistance_ohm(
        material=material,
        length_m=length_m,
        section_mm2=section_mm2,
        insulation=insulation,
        operating_temperature_c=operating_temperature_c,
        parallel_cables=parallel_cables,
    )

    reactance = calculate_reactance_ohm(
        cable_type=cable_type,
        length_m=length_m,
        parallel_cables=parallel_cables,
    )

    phase_norm = normalize(phase)
    current_type_norm = normalize(current_type)

    if current_type_norm == "dc":
        voltage_drop_v = 2 * current * resistance
        formula = "DC: dU = 2 * I * R"

    elif phase_norm in ["three", "three_phase", "3ph", "tri"]:
        voltage_drop_v = math.sqrt(3) * current * (
            resistance * pf + reactance * sin_phi
        )
        formula = "Three-phase AC: dU = sqrt(3) * I * (R cosphi + X sinphi)"

    else:
        voltage_drop_v = 2 * current * (
            resistance * pf + reactance * sin_phi
        )
        formula = "Single-phase AC: dU = 2 * I * (R cosphi + X sinphi)"

    voltage_drop_percent = voltage_drop_v / voltage * 100

    return {
        "voltage_drop_v": round(voltage_drop_v, 3),
        "voltage_drop_percent": round(voltage_drop_percent, 3),
        "resistance_ohm": round(resistance, 6),
        "reactance_ohm": round(reactance, 6),
        "formula": formula,
        "technical_status": {
            "formula": "VERIFIED_ENGINEERING_FORMULA",
            "resistivity": "ENGINEERING_DEFAULT_TO_BE_CONFIRMED_BY_TABLE",
            "reactance": "ENGINEERING_DEFAULT_TO_BE_CONFIRMED_BY_MANUFACTURER",
            "temperature": "BASED_ON_INSULATION_DEFAULT_OPERATING_TEMPERATURE",
        },
        "assumptions": {
            "current_a": current,
            "voltage_v": voltage,
            "length_m": length_m,
            "section_mm2": section_mm2,
            "material": material,
            "power_factor": pf,
            "phase": phase,
            "current_type": current_type,
            "cable_type": cable_type,
            "insulation": insulation,
            "parallel_cables": parallel_cables,
            "operating_temperature_c": get_operating_temperature_c(
                insulation,
                operating_temperature_c
            ),
        },
    }
