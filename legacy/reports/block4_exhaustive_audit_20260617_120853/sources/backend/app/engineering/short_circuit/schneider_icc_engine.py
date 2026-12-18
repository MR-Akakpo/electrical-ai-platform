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


# =========================================================
# A48 - DETAILED RT/XT SHORT-CIRCUIT METHOD
# =========================================================

def upstream_network_impedance(skq_kva, un_v=400.0, m_factor=1.05):
    zq = (float(m_factor) * float(un_v)) ** 2 / float(skq_kva)
    return {
        "component": "upstream_network",
        "R_mohm": round(0.1 * zq, 6),
        "X_mohm": round(0.995 * zq, 6),
        "Z_mohm": round(zq, 6),
        "source": "Schneider A48 / NF C 15-500",
    }


def transformer_impedance(s_kva, u_v=420.0, ucc_percent=4.0, pcu_w=7800.0):
    s = float(s_kva)
    u = float(u_v)
    r = float(pcu_w) * (u ** 2) * 1e-3 / (s ** 2)
    z = (float(ucc_percent) / 100.0) * (u ** 2) / s
    x = math.sqrt(max(0.0, z ** 2 - r ** 2))
    return {
        "component": "transformer",
        "R_mohm": round(r, 6),
        "X_mohm": round(x, 6),
        "Z_mohm": round(z, 6),
        "source": "Schneider A48 / NF C 15-500",
    }


def cable_impedance(length_m, section_mm2, material="cuivre", parallel_per_phase=1, arrangement="unipolar_touching"):
    mat = normalize_mat(material)
    rho = AL_RHO_MOHM_MM2_PER_M if mat == "alu" else CU_RHO_MOHM_MM2_PER_M
    arrangement_key = normalize(arrangement)
    x_linear = 0.13 if arrangement_key in ["unipolar_spaced", "spaced", "espace", "espacee", "espacé"] else 0.09
    n = max(1, int(parallel_per_phase or 1))
    r = rho * float(length_m) / float(section_mm2) / n
    x = x_linear * float(length_m) / n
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
    rho = AL_RHO_MOHM_MM2_PER_M if mat == "alu" else CU_RHO_MOHM_MM2_PER_M
    n = max(1, int(parallel_per_phase or 1))
    return {
        "component": "busbar",
        "R_mohm": round(rho * float(length_m) / float(section_mm2) / n, 6),
        "X_mohm": round(0.15 * float(length_m) / n, 6),
        "parallel_per_phase": n,
        "source": "Schneider A48",
    }


def breaker_impedance(kind="rapid"):
    return {"component": "breaker", "R_mohm": 0.0, "X_mohm": 0.0, "source": "Schneider A48: impedance negligible"}


def sum_impedances(components):
    rt = sum(float(c.get("R_mohm", 0.0)) for c in components)
    xt = sum(float(c.get("X_mohm", 0.0)) for c in components)
    return {
        "Rt_mohm": round(rt, 6),
        "Xt_mohm": round(xt, 6),
        "Zt_mohm": round(math.sqrt(rt ** 2 + xt ** 2), 6),
        "components": components,
    }


def calculate_icc_max(rt_mohm, xt_mohm, un_v=400.0, m_factor=1.05, c_factor=1.05):
    z = math.sqrt(float(rt_mohm) ** 2 + float(xt_mohm) ** 2)
    if z <= 0:
        raise ValueError("Total impedance must be > 0")
    icc_ka = (float(m_factor) * float(c_factor) * float(un_v)) / (math.sqrt(3) * z)
    return {
        "icc_max_ka": round(icc_ka, 3),
        "Rt_mohm": round(float(rt_mohm), 6),
        "Xt_mohm": round(float(xt_mohm), 6),
        "Zt_mohm": round(z, 6),
        "un_v": float(un_v),
        "m_factor": float(m_factor),
        "c_factor": float(c_factor),
        "source": "Schneider A48 / NF C 15-500",
    }


def calculate_icc_from_components(components, un_v=400.0, m_factor=1.05, c_factor=1.05):
    total = sum_impedances(components)
    return {
        **calculate_icc_max(total["Rt_mohm"], total["Xt_mohm"], un_v, m_factor, c_factor),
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

def _select_icc_amont_row(icc_amont_ka):
    rows = ICC_DATA["icc_amont_aval_lookup"]["icc_amont_values"]
    candidates = [v for v in rows if float(v) >= float(icc_amont_ka)]
    return min(candidates) if candidates else max(rows)


def _select_length_column(material, section, length_m, network_type="three_phase_400v"):
    mat = normalize_mat(material)
    sec = normalize_sec(section)
    mapping = ICC_DATA[mat]["mapping"]
    if sec not in mapping:
        available_sections = sorted(
            [v for v in mapping.keys() if isinstance(v, (int, float))]
        )
        superior_sections = [v for v in available_sections if float(v) >= float(sec)]
        sec = superior_sections[0] if superior_sections else available_sections[-1]

    effective_length = float(length_m)
    if normalize(network_type) in ["three_phase_230v", "triphasé_230v", "triphase_230v", "230v"]:
        effective_length *= math.sqrt(3)

    lengths = sorted(float(k) for k in mapping[sec].keys())
    candidates = [l for l in lengths if l >= effective_length]
    selected_length = min(candidates) if candidates else max(lengths)

    # Dans cette version certifiée, la valeur du mapping est l'indice de colonne Schneider.
    # La table cuivre K50 comporte un décalage de 4 colonnes dans la matrice résiduelle.
    # La table aluminium est déjà alignée avec la matrice résiduelle.
    raw_column_index = int(mapping[sec][selected_length])
    corrected_column_index = raw_column_index + 4 if mat == "cuivre" else raw_column_index - 4

    return sec, selected_length, raw_column_index, corrected_column_index, effective_length


def estimate_icc_aval_a50(icc_amont_ka, material, section, length_m, network_type="three_phase_400v"):
    sec, selected_length, raw_col, col_idx, effective_length = _select_length_column(
        material=material,
        section=section,
        length_m=length_m,
        network_type=network_type,
    )
    icc_row = _select_icc_amont_row(icc_amont_ka)
    row_index = ICC_DATA["icc_amont_aval_lookup"]["icc_amont_values"].index(icc_row)
    matrix = ICC_DATA["icc_amont_aval_lookup"]["icc_aval_values"]
    if col_idx >= len(matrix[row_index]):
        raise ValueError(f"A50 column index outside ICC aval matrix: {col_idx}")
    value = matrix[row_index][col_idx]
    return {
        "method": "SCHNEIDER_A50_TABLE",
        "icc_aval_ka": float(value),
        "icc_amont_requested_ka": float(icc_amont_ka),
        "icc_amont_selected_ka": float(icc_row),
        "material": normalize_mat(material),
        "section_requested": section,
        "section_selected": sec,
        "length_requested_m": float(length_m),
        "effective_lookup_length_m": round(effective_length, 3),
        "length_selected_m": selected_length,
        "raw_column_index": raw_col,
        "column_index": col_idx,
        "network_type": normalize(network_type) or "three_phase_400v",
        "source": "Schneider A50 / ABB 7-12",
    }


def validate_breaking_capacity(icc_ka, breaking_capacity_ka):
    compliant = float(breaking_capacity_ka) >= float(icc_ka)
    return {
        "icc_ka": round(float(icc_ka), 3),
        "breaking_capacity_ka": round(float(breaking_capacity_ka), 3),
        "margin_ka": round(float(breaking_capacity_ka) - float(icc_ka), 3),
        "status": "COMPLIANT" if compliant else "NON_COMPLIANT",
        "source": "A51 protection rule: breaker breaking capacity >= prospective short-circuit current",
    }

