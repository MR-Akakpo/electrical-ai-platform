import math
from .schneider_icc_tables import ICC_DATA

CU_RHO_MOHM_MM2_PER_M = 18.51
AL_RHO_MOHM_MM2_PER_M = 29.41
DEFAULT_UN_V = 400.0
DEFAULT_M_FACTOR = 1.05
DEFAULT_C_FACTOR = 1.05


def normalize(value):
    return str(value or "").strip().lower().replace(" ", "_").replace("-", "_")


def normalize_mat(material):
    m = normalize(material)
    if m in ["cuivre", "copper", "cu"]:
        return "cuivre"
    if m in ["alu", "aluminium", "aluminum", "al"]:
        return "alu"
    raise ValueError("material must be cuivre/copper or alu/aluminium")


def normalize_sec(section):
    if isinstance(section, str):
        s = section.lower().replace(" ", "")
        if "x" in s:
            return s
        return float(s.replace(",", "."))
    f = float(section)
    return int(f) if f.is_integer() else f


def _finite_float(value, field_name):
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{field_name} must be a finite numeric value"
        ) from exc
    if not math.isfinite(number):
        raise ValueError(
            f"{field_name} must be a finite numeric value"
        )
    return number


def _positive_float(value, field_name):
    number = _finite_float(value, field_name)
    if number <= 0:
        raise ValueError(f"{field_name} must be > 0")
    return number


def _non_negative_float(value, field_name):
    number = _finite_float(value, field_name)
    if number < 0:
        raise ValueError(f"{field_name} must be >= 0")
    return number


def _positive_integer(value, field_name):
    number = _finite_float(value, field_name)
    if not number.is_integer() or number < 1:
        raise ValueError(
            f"{field_name} must be a positive integer"
        )
    return int(number)


# =========================================================
# A48 - DETAILED RT/XT SHORT-CIRCUIT METHOD
# =========================================================

def upstream_network_impedance(skq_kva, un_v=400.0, m_factor=1.05):
    skq = _positive_float(skq_kva, "skq_kva")
    voltage = _positive_float(un_v, "un_v")
    factor = _positive_float(m_factor, "m_factor")
    zq = (factor * voltage) ** 2 / skq
    return {
        "component": "upstream_network",
        "R_mohm": round(0.1 * zq, 6),
        "X_mohm": round(0.995 * zq, 6),
        "Z_mohm": round(zq, 6),
        "source": "Schneider A48 / NF C 15-500",
    }


def transformer_impedance(s_kva, u_v=420.0, ucc_percent=4.0, pcu_w=7800.0):
    s = _positive_float(s_kva, "s_kva")
    u = _positive_float(u_v, "u_v")
    ucc = _positive_float(ucc_percent, "ucc_percent")
    pcu = _non_negative_float(pcu_w, "pcu_w")
    r = pcu * (u ** 2) * 1e-3 / (s ** 2)
    z = (ucc / 100.0) * (u ** 2) / s

    if r > z and not math.isclose(
        r,
        z,
        rel_tol=1e-9,
        abs_tol=1e-12,
    ):
        raise ValueError(
            "Transformer input data are physically inconsistent: "
            "the resistance derived from copper losses exceeds "
            "the short-circuit impedance (Rtr > Ztr)"
        )

    x_squared = z ** 2 - r ** 2
    x = math.sqrt(max(0.0, x_squared))
    return {
        "component": "transformer",
        "R_mohm": round(r, 6),
        "X_mohm": round(x, 6),
        "Z_mohm": round(z, 6),
        "source": "Schneider A48 / NF C 15-500",
    }


def cable_impedance(length_m, section_mm2, material="cuivre", parallel_per_phase=1, arrangement="unipolar_touching"):
    mat = normalize_mat(material)
    length = _non_negative_float(length_m, "length_m")
    section_value = _positive_float(section_mm2, "section_mm2")
    n = _positive_integer(
        parallel_per_phase,
        "parallel_per_phase",
    )
    rho = AL_RHO_MOHM_MM2_PER_M if mat == "alu" else CU_RHO_MOHM_MM2_PER_M
    arrangement_key = normalize(arrangement)
    x_linear = 0.13 if arrangement_key in ["unipolar_spaced", "spaced", "espace", "espacee", "espacé"] else 0.09
    r = rho * length / section_value / n
    x = x_linear * length / n
    return {
        "component": "cable",
        "R_mohm": round(r, 6),
        "X_mohm": round(x, 6),
        "rho": rho,
        "x_linear_mohm_per_m": x_linear,
        "parallel_per_phase": n,
        "source": "Schneider A48",
    }


def busbar_impedance(length_m, section_mm2, material="cuivre", parallel_per_phase=1):
    mat = normalize_mat(material)
    length = _non_negative_float(length_m, "length_m")
    section_value = _positive_float(section_mm2, "section_mm2")
    n = _positive_integer(
        parallel_per_phase,
        "parallel_per_phase",
    )
    rho = AL_RHO_MOHM_MM2_PER_M if mat == "alu" else CU_RHO_MOHM_MM2_PER_M
    return {
        "component": "busbar",
        "R_mohm": round(rho * length / section_value / n, 6),
        "X_mohm": round(0.15 * length / n, 6),
        "parallel_per_phase": n,
        "source": "Schneider A48",
    }


def breaker_impedance(kind="rapid"):
    return {"component": "breaker", "R_mohm": 0.0, "X_mohm": 0.0, "source": "Schneider A48: impedance negligible"}


def sum_impedances(components):
    if not isinstance(components, (list, tuple)) or not components:
        raise ValueError(
            "components must be a non-empty list or tuple"
        )

    resistances = []
    reactances = []
    for index, component in enumerate(components):
        if not isinstance(component, dict):
            raise ValueError(
                f"components[{index}] must be a mapping"
            )
        resistance = _non_negative_float(
            component.get("R_mohm", 0.0),
            f"components[{index}].R_mohm",
        )
        reactance = _non_negative_float(
            component.get("X_mohm", 0.0),
            f"components[{index}].X_mohm",
        )
        resistances.append(resistance)
        reactances.append(reactance)

    rt = sum(resistances)
    xt = sum(reactances)
    return {
        "Rt_mohm": round(rt, 6),
        "Xt_mohm": round(xt, 6),
        "Zt_mohm": round(math.sqrt(rt ** 2 + xt ** 2), 6),
        "components": components,
    }


def calculate_icc_max(rt_mohm, xt_mohm, un_v=400.0, m_factor=1.05, c_factor=1.05):
    resistance = _non_negative_float(rt_mohm, "rt_mohm")
    reactance = _non_negative_float(xt_mohm, "xt_mohm")
    voltage = _positive_float(un_v, "un_v")
    m = _positive_float(m_factor, "m_factor")
    c = _positive_float(c_factor, "c_factor")
    z = math.sqrt(resistance ** 2 + reactance ** 2)
    if z <= 0:
        raise ValueError("Total impedance must be > 0")
    icc_ka = (m * c * voltage) / (math.sqrt(3) * z)
    return {
        "icc_max_ka": round(icc_ka, 3),
        "Rt_mohm": round(resistance, 6),
        "Xt_mohm": round(reactance, 6),
        "Zt_mohm": round(z, 6),
        "un_v": voltage,
        "m_factor": m,
        "c_factor": c,
        "source": "Schneider A48 / NF C 15-500",
    }


def calculate_icc_from_components(components, un_v=400.0, m_factor=1.05, c_factor=1.05):
    total = sum_impedances(components)
    return {
        **calculate_icc_max(total["Rt_mohm"], total["Xt_mohm"], un_v, m_factor, c_factor),
        "components": components,
    }


def conductor_temperature_factor(material, conductor_temperature_c=70.0):
    mat = normalize_mat(material)
    temperature = _finite_float(
        conductor_temperature_c,
        "conductor_temperature_c",
    )
    if temperature < 20:
        raise ValueError(
            "conductor_temperature_c must be >= 20 for maximum-resistance short-circuit checks"
        )
    alpha = 0.00403 if mat == "alu" else 0.00393
    return {
        "material": mat,
        "temperature_c": temperature,
        "alpha_per_c": alpha,
        "factor": round(1.0 + alpha * (temperature - 20.0), 6),
        "reference_temperature_c": 20.0,
        "source": "IEC-style conductor resistance temperature correction for H1.7 Icc minimum",
    }


def temperature_corrected_cable_impedance(
    length_m,
    section_mm2,
    material="cuivre",
    parallel_per_phase=1,
    arrangement="unipolar_touching",
    conductor_temperature_c=70.0,
):
    base = cable_impedance(
        length_m=length_m,
        section_mm2=section_mm2,
        material=material,
        parallel_per_phase=parallel_per_phase,
        arrangement=arrangement,
    )
    correction = conductor_temperature_factor(
        material,
        conductor_temperature_c,
    )
    return {
        **base,
        "component": "cable_hot",
        "R_mohm": round(
            float(base["R_mohm"]) * correction["factor"],
            6,
        ),
        "X_mohm": base["X_mohm"],
        "temperature_c": correction["temperature_c"],
        "resistance_temperature_factor": correction["factor"],
        "source": "H1.7 minimum-Icc cable impedance: Schneider A48 R/X with temperature-corrected R",
    }


def calculate_icc_min(rt_mohm, xt_mohm, un_v=400.0, c_min_factor=0.95):
    resistance = _non_negative_float(rt_mohm, "rt_mohm")
    reactance = _non_negative_float(xt_mohm, "xt_mohm")
    voltage = _positive_float(un_v, "un_v")
    c_min = _positive_float(c_min_factor, "c_min_factor")
    if c_min > 1.0:
        raise ValueError("c_min_factor must be <= 1 for minimum short-circuit calculation")
    z = math.sqrt(resistance ** 2 + reactance ** 2)
    if z <= 0:
        raise ValueError("Total impedance must be > 0")
    icc_ka = (c_min * voltage) / (math.sqrt(3) * z)
    return {
        "icc_min_ka": round(icc_ka, 3),
        "Rt_mohm": round(resistance, 6),
        "Xt_mohm": round(reactance, 6),
        "Zt_mohm": round(z, 6),
        "un_v": voltage,
        "c_min_factor": c_min,
        "source": "H1.7 minimum short-circuit formula: Icc_min = c_min * U / (sqrt(3) * Zmax)",
    }


def calculate_icc_min_from_components(components, un_v=400.0, c_min_factor=0.95):
    total = sum_impedances(components)
    return {
        **calculate_icc_min(
            total["Rt_mohm"],
            total["Xt_mohm"],
            un_v,
            c_min_factor,
        ),
        "components": components,
    }



def schneider_a48_example():
    m1_components = [
        upstream_network_impedance(500000, 400, 1.05),
        transformer_impedance(630, 420, 4, 7800),
        cable_impedance(5, 150, "cuivre", 3, "unipolar_touching"),
    ]
    m1 = calculate_icc_from_components(m1_components, 400)

    m2_components = m1_components + [
        breaker_impedance(),
        busbar_impedance(2, 400, "cuivre"),
    ]
    m2 = calculate_icc_from_components(m2_components, 400)

    m3_components = m2_components + [
        breaker_impedance(),
        cable_impedance(70, 185, "cuivre", 1, "unipolar_spaced"),
    ]
    m3 = calculate_icc_from_components(m3_components, 400)

    return {"M1": m1, "M2": m2, "M3": m3, "source": "Schneider A48 worked example"}


# =========================================================
# A50 - QUICK DOWNSTREAM ICC TABLE LOOKUP
# =========================================================


A50_MATRIX_VISIBLE_OFFSET = 7
A50_VISIBLE_COLUMN_COUNT = 22
A50_VISIBLE_COLUMN_START = {
    "cuivre": {
        1.5: 13,
        2.5: 11,
        4: 11,
        6: 10,
        10: 9,
        16: 7,
        25: 5,
        35: 5,
        50: 4,
        70: 4,
        95: 3,
        120: 1,
        150: 0,
        185: 0,
        240: 0,
        300: 0,
        "2x120": 0,
        "2x150": 0,
        "2x185": 0,
    },
    "alu": {
        10: 10,
        16: 9,
        25: 7,
        35: 6,
        50: 5,
        70: 5,
        95: 4,
        120: 4,
        150: 4,
        185: 3,
        240: 1,
        300: 0,
        "2x120": 0,
        "2x150": 0,
        "2x185": 0,
        "2x240": 1,
    },
}


def _select_icc_amont_row(icc_amont_ka):
    requested = float(icc_amont_ka)
    if not math.isfinite(requested) or requested <= 0:
        raise ValueError("A50 upstream Icc must be a finite value > 0 kA")

    rows = [
        float(value)
        for value in ICC_DATA["icc_amont_aval_lookup"][
            "icc_amont_values"
        ]
    ]
    maximum = max(rows)

    if requested > maximum:
        raise ValueError(
            "A50 upstream Icc is outside the Schneider table domain: "
            f"{requested:g} kA > {maximum:g} kA. "
            "Use the detailed A48 method."
        )

    selected = min(value for value in rows if value >= requested)
    mode = (
        "EXACT"
        if math.isclose(selected, requested, abs_tol=1e-12)
        else "UPSTREAM_ROUNDED_UP_BY_EXCESS"
    )
    return selected, mode


def _select_length_column(
    material,
    section,
    length_m,
    network_type="three_phase_400v",
):
    mat = normalize_mat(material)
    sec = normalize_sec(section)
    mapping = ICC_DATA[mat]["mapping"]

    if sec not in mapping:
        raise ValueError(
            "A50 section is not tabulated by Schneider: "
            f"material={mat}; section={section!r}. "
            "Use an exact A50 section or the detailed A48 method."
        )

    requested_length = float(length_m)
    if not math.isfinite(requested_length) or requested_length <= 0:
        raise ValueError("A50 cable length must be a finite value > 0 m")

    effective_length = requested_length
    network_key = normalize(network_type)
    if network_key in {
        "three_phase_230v",
        "triphasé_230v",
        "triphase_230v",
        "230v",
    }:
        effective_length *= math.sqrt(3)

    lengths = sorted(float(value) for value in mapping[sec].keys())
    candidates = [
        value
        for value in lengths
        if value <= effective_length + 1e-12
    ]

    if not candidates:
        raise ValueError(
            "A50 requested length is below the first Schneider value "
            "available by default for this section: "
            f"requested={requested_length:g} m; "
            f"effective={effective_length:g} m; "
            f"minimum_table_length={min(lengths):g} m. "
            "Use the detailed A48 method."
        )

    selected_length = max(candidates)
    if math.isclose(
        selected_length,
        effective_length,
        abs_tol=1e-12,
    ):
        length_selection_mode = "EXACT"
    elif effective_length > max(lengths):
        length_selection_mode = (
            "MAX_TABLE_LENGTH_BY_DEFAULT_CONSERVATIVE_BOUND"
        )
    else:
        length_selection_mode = (
            "LOWER_LENGTH_BY_DEFAULT_CONSERVATIVE"
        )

    sequence_position = lengths.index(selected_length)
    visible_column_index = (
        A50_VISIBLE_COLUMN_START[mat][sec]
        + sequence_position
    )

    if not 0 <= visible_column_index < A50_VISIBLE_COLUMN_COUNT:
        raise ValueError(
            "A50 internal Schneider column alignment is invalid: "
            f"material={mat}; section={sec!r}; "
            f"visible_column_index={visible_column_index}"
        )

    matrix_column_index = (
        A50_MATRIX_VISIBLE_OFFSET
        + visible_column_index
    )

    return {
        "material": mat,
        "section": sec,
        "requested_length_m": requested_length,
        "effective_length_m": effective_length,
        "selected_length_m": selected_length,
        "length_selection_mode": length_selection_mode,
        "sequence_position": sequence_position,
        "visible_column_index": visible_column_index,
        "matrix_column_index": matrix_column_index,
    }


def estimate_icc_aval_a50(
    icc_amont_ka,
    material,
    section,
    length_m,
    network_type="three_phase_400v",
):
    selection = _select_length_column(
        material=material,
        section=section,
        length_m=length_m,
        network_type=network_type,
    )
    icc_row, icc_selection_mode = _select_icc_amont_row(
        icc_amont_ka
    )

    rows = [
        float(value)
        for value in ICC_DATA["icc_amont_aval_lookup"][
            "icc_amont_values"
        ]
    ]
    row_index = rows.index(float(icc_row))
    matrix = ICC_DATA["icc_amont_aval_lookup"][
        "icc_aval_values"
    ]
    column_index = selection["matrix_column_index"]

    if column_index >= len(matrix[row_index]):
        raise ValueError(
            "A50 column index outside the Icc aval matrix: "
            f"{column_index}"
        )

    value = float(matrix[row_index][column_index])
    rounded = (
        icc_selection_mode != "EXACT"
        or selection["length_selection_mode"] != "EXACT"
    )
    conservative_bound = (
        selection["length_selection_mode"]
        == "MAX_TABLE_LENGTH_BY_DEFAULT_CONSERVATIVE_BOUND"
    )

    return {
        "method": "SCHNEIDER_A50_TABLE",
        "status": (
            "CONSERVATIVE_BOUND"
            if conservative_bound
            else (
                "TABLE_ROUNDED_CONSERVATIVE"
                if rounded
                else "CALCULATED"
            )
        ),
        "icc_aval_ka": value,
        "icc_amont_requested_ka": float(icc_amont_ka),
        "icc_amont_selected_ka": float(icc_row),
        "icc_amont_selection_mode": icc_selection_mode,
        "material": selection["material"],
        "section_requested": section,
        "section_selected": selection["section"],
        "section_selection_mode": "EXACT_TABLE_SECTION",
        "length_requested_m": selection["requested_length_m"],
        "effective_lookup_length_m": round(
            selection["effective_length_m"],
            3,
        ),
        "length_selected_m": selection["selected_length_m"],
        "length_selection_mode": selection[
            "length_selection_mode"
        ],
        "sequence_position": selection["sequence_position"],
        "visible_column_index": selection[
            "visible_column_index"
        ],
        "column_index": column_index,
        "network_type": normalize(network_type)
        or "three_phase_400v",
        "conservative_for_breaking_capacity": True,
        "is_minimum_fault_current": False,
        "source": (
            "Schneider Electric — Guide de la distribution "
            "électrique basse tension et HTA, 2009, A49-A50"
        ),
    }


def validate_breaking_capacity(icc_ka, breaking_capacity_ka):
    prospective = _positive_float(icc_ka, "icc_ka")
    capacity = _positive_float(
        breaking_capacity_ka,
        "breaking_capacity_ka",
    )
    compliant = capacity >= prospective
    return {
        "icc_ka": round(prospective, 3),
        "breaking_capacity_ka": round(capacity, 3),
        "margin_ka": round(capacity - prospective, 3),
        "status": "COMPLIANT" if compliant else "NON_COMPLIANT",
        "source": "A51 protection rule: breaker breaking capacity >= prospective short-circuit current",
    }

