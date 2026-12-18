from pathlib import Path
import shutil

engine = Path("app/engineering/short_circuit/schneider_icc_engine.py")
backup = Path("app/engineering/short_circuit/schneider_icc_engine.backup_before_manus.py")

if not engine.exists():
    raise SystemExit("ERREUR: schneider_icc_engine.py introuvable")

shutil.copyfile(engine, backup)


adapter = r'''
import math

class IccCalculator:
    ICC_AMONT_REF = [50, 40, 35, 30, 25, 20, 15, 10, 7, 5, 4, 3, 2, 1]

    ICC_AVAL_DATA = [
        [47.7,47.7,46.8,45.6,43.9,41.8,39.2,36.0,32.2,28.1,23.8,19.5,15.6,12.1,9.2,6.9,5.1,3.7,2.7,1.9,1.4,1.0],
        [38.5,38.5,37.9,37.1,36.0,34.6,32.8,30.5,27.7,24.6,21.2,17.8,14.5,11.4,8.8,6.7,5.0,3.6,2.6,1.9,1.4,1.0],
        [33.8,33.8,33.4,32.8,31.9,30.8,29.3,27.5,25.2,22.6,19.7,16.7,13.7,11.0,8.5,6.5,4.9,3.6,2.6,1.9,1.4,1.0],
        [29.1,29.1,28.8,28.3,27.7,26.9,25.7,24.3,22.5,20.4,18.0,15.5,12.9,10.4,8.2,6.3,4.8,3.5,2.6,1.9,1.4,1.0],
        [24.4,24.4,24.2,23.8,23.4,22.8,22.0,20.9,19.6,18.0,16.1,14.0,11.9,9.8,7.8,6.1,4.6,3.4,2.5,1.9,1.3,1.0],
        [19.6,19.6,19.5,19.2,19.0,18.6,18.0,17.3,16.4,15.2,13.9,12.3,10.6,8.9,7.2,5.7,4.4,3.3,2.5,1.8,1.3,1.0],
        [14.8,14.8,14.7,14.6,14.4,14.2,13.9,13.4,12.9,12.2,11.3,10.2,9.0,7.7,6.4,5.2,4.1,3.2,2.4,1.8,1.3,0.9],
        [9.9,9.9,9.9,9.8,9.7,9.6,9.5,9.3,9.0,8.6,8.2,7.6,6.9,6.2,5.3,4.4,3.6,2.9,2.2,1.7,1.2,0.9],
        [7.0,7.0,6.9,6.9,6.9,6.8,6.7,6.6,6.5,6.3,6.1,5.7,5.3,4.9,4.3,3.7,3.1,2.5,2.0,1.6,1.2,0.9],
        [5.0,5.0,5.0,5.0,4.9,4.9,4.9,4.8,4.7,4.6,4.5,4.3,4.1,3.8,3.5,3.1,2.7,2.2,1.8,1.4,1.1,0.8],
        [4.0,4.0,4.0,4.0,4.0,3.9,3.9,3.9,3.8,3.8,3.7,3.6,3.4,3.2,3.0,2.7,2.3,2.0,1.7,1.3,1.0,0.8],
        [3.0,3.0,3.0,3.0,3.0,3.0,3.0,2.9,2.9,2.9,2.8,2.7,2.6,2.5,2.4,2.2,2.0,1.7,1.5,1.2,1.0,0.8],
        [2.0,2.0,2.0,2.0,2.0,2.0,2.0,2.0,2.0,1.9,1.9,1.9,1.8,1.8,1.7,1.6,1.5,1.3,1.2,1.0,0.8,0.7],
        [1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,1.0,0.9,0.9,0.9,0.8,0.8,0.7,0.7,0.6,0.5],
    ]

    CU_SECTIONS = {
        1.5:[None]*13+[1.3,1.8,2.6,3.6,5.1,7.3,10.3,15,21],
        2.5:[None]*11+[1.1,1.5,2.1,3.0,4.3,6.1,8.6,12,17,24,34],
        4:[None]*10+[1.7,1.9,2.6,3.7,5.3,7.4,10.5,15,21,30,42,None],
        6:[None]*8+[1.4,2.0,2.8,4.0,5.6,7.9,11.2,16,22,32,45,63,None,None],
        10:[None]*6+[2.1,3.0,4.3,6.1,8.6,12.1,17,24,34,48,68,97,137,None,None,None],
        16:[None]*4+[1.7,2.4,3.4,4.8,6.8,9.7,14,19,27,39,55,77,110,155,219,None,None,None],
        25:[None]*2+[1.3,1.9,2.7,3.8,5.4,7.6,10.7,15,21,30,43,61,86,121,171,242,342,None,None,None],
        35:[1.9,2.6,3.7,5.3,7.5,10.6,15,21,30,42,60,85,120,170,240,339,479,None,None,None,None,None],
        50:[1.8,2.5,3.6,5.1,7.2,10.2,14,20,29,41,58,81,115,163,230,325,460,None,None,None,None,None],
        70:[2.6,3.7,5.3,7.5,10.6,15,21,30,42,60,85,120,170,240,339,None,None,None,None,None,None,None],
        95:[2.5,3.6,5.1,7.2,10.2,14,20,29,41,58,81,115,163,230,325,460,None,None,None,None,None,None],
        120:[1.6,2.3,3.2,4.5,6.4,9.1,13,18,26,36,51,73,103,145,205,291,311,None,None,None,None,None],
        150:[1.2,1.7,2.5,3.5,4.9,7.0,9.9,14,20,28,39,56,79,112,158,223,316,447,None,None,None,None],
        185:[1.5,2.1,2.9,4.1,5.8,8.2,11.7,16,23,33,47,66,93,132,187,264,373,528,None,None,None,None],
        240:[1.8,2.6,3.6,5.1,7.3,10.3,15,21,29,41,58,82,116,164,232,329,465,658,None,None,None,None],
        300:[2.2,3.1,4.4,6.2,8.7,12.3,17,25,35,49,70,99,140,198,279,395,559,None,None,None,None,None],
    }

    ALU_SECTIONS = {
        10:[None]*10+[1.5,2.1,2.9,4.1,5.8,8.2,11.6,16,23,33,47,66],
        16:[None]*9+[2.2,3.0,4.3,6.1,8.6,12,17,24,34,49,69,98,138],
        25:[None]*7+[1.7,2.4,3.4,4.8,6.7,9.5,13,19,27,38,54,76,108,152,216],
        35:[None]*6+[1.7,2.4,3.3,4.7,6.7,9.4,13,19,27,38,53,75,107,151,213,302],
        50:[None]*5+[1.6,2.3,3.2,4.5,6.4,9.0,13,18,26,36,51,72,102,145,205,290,410],
        70:[None]*4+[2.4,3.3,4.7,6.7,9.4,13,19,27,38,53,75,107,151,213,302,427],
        95:[None]*3+[2.3,3.2,4.5,6.4,9.0,13,18,26,36,51,72,102,145,205,290,410],
        120:[None]*2+[2.9,4.0,5.7,8.1,11.4,16,23,32,46,65,91,129,183,259,366,None],
        150:[None]+[3.1,4.4,6.2,8.8,12,18,25,35,50,70,99,141,199,281,398,None],
        185:[2.6,3.7,5.2,7.3,10.4,15,21,29,42,59,83,117,166,235,332,470],
        240:[1.6,2.3,3.2,4.6,6.5,9.1,13,18,26,37,52,73,103,146,207,293,414],
        300:[1.4,1.9,2.7,3.9,5.5,7.8,11,16,22,31,44,62,88,124,176,249,352,497,None,None,None,None],
    }

    @staticmethod
    def _superior(value, values):
        nums = sorted(v for v in values if isinstance(v, (int, float)))
        for v in nums:
            if v >= float(value):
                return v
        return nums[-1]

    def calculate_icc_aval(self, metal, section, icc_amont, longueur):
        is_cu = str(metal).lower() in ["cu", "cuivre", "copper"]
        data_map = self.CU_SECTIONS if is_cu else self.ALU_SECTIONS
        section_ref = self._superior(section, data_map.keys())
        lengths = data_map[section_ref]
        icc_ref = self._superior(icc_amont, self.ICC_AMONT_REF)
        row_idx = self.ICC_AMONT_REF.index(icc_ref)

        valid_indices = [i for i, v in enumerate(lengths) if v is not None]
        col_idx = valid_indices[-1]
        for i in valid_indices:
            if lengths[i] >= float(longueur):
                col_idx = i
                break

        icc_aval = self.ICC_AVAL_DATA[row_idx][col_idx]
        return {
            "method": "SCHNEIDER_A50_TABLE_DIRECT",
            "icc_aval_ka": float(icc_aval),
            "icc_amont_requested_ka": float(icc_amont),
            "icc_amont_selected_ka": float(icc_ref),
            "material": "cuivre" if is_cu else "alu",
            "section_requested": section,
            "section_selected": section_ref,
            "length_requested_m": float(longueur),
            "effective_lookup_length_m": float(longueur),
            "length_selected_m": lengths[col_idx],
            "raw_column_index": col_idx,
            "column_index": col_idx,
            "network_type": "three_phase_400v",
            "source": "Schneider Guide BT/HTA 2009 A50",
        }

def normalize(v):
    return str(v or "").strip().lower()

def normalize_mat(material):
    m = normalize(material)
    if m in ["cuivre", "copper", "cu"]:
        return "cuivre"
    if m in ["alu", "aluminium", "aluminum", "al"]:
        return "alu"
    raise ValueError("material must be copper/cuivre or aluminum/alu")

def estimate_icc_aval_a50(icc_amont_ka, material, section, length_m, network_type="three_phase_400v"):
    if normalize(network_type) in ["three_phase_230v", "triphase_230v", "230v"]:
        length_m = float(length_m) * math.sqrt(3)
    return IccCalculator().calculate_icc_aval(material, section, icc_amont_ka, length_m)

def validate_breaking_capacity(icc_ka, breaking_capacity_ka):
    compliant = float(breaking_capacity_ka) >= float(icc_ka)
    return {
        "icc_ka": round(float(icc_ka), 3),
        "breaking_capacity_ka": round(float(breaking_capacity_ka), 3),
        "margin_ka": round(float(breaking_capacity_ka) - float(icc_ka), 3),
        "status": "COMPLIANT" if compliant else "NON_COMPLIANT",
        "compliant": compliant,
        "source": "Schneider A51: breaking capacity >= prospective short-circuit current",
    }

# Fonctions A48 conservées pour compatibilité
CU_RHO_MOHM_MM2_PER_M = 18.51
AL_RHO_MOHM_MM2_PER_M = 29.41

def cable_impedance(length_m, section_mm2, material="cuivre", parallel_per_phase=1, arrangement="unipolar_touching"):
    mat = normalize_mat(material)
    rho = AL_RHO_MOHM_MM2_PER_M if mat == "alu" else CU_RHO_MOHM_MM2_PER_M
    x_linear = 0.13 if normalize(arrangement) in ["unipolar_spaced", "spaced"] else 0.09
    n = max(1, int(parallel_per_phase or 1))
    return {
        "component": "cable",
        "R_mohm": round(rho * float(length_m) / float(section_mm2) / n, 6),
        "X_mohm": round(x_linear * float(length_m) / n, 6),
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

def calculate_icc_max(rt_mohm, xt_mohm, un_v=400.0, m_factor=1.05, c_factor=1.05):
    z = math.sqrt(float(rt_mohm) ** 2 + float(xt_mohm) ** 2)
    icc_ka = (float(m_factor) * float(c_factor) * float(un_v)) / (math.sqrt(3) * z)
    return {
        "icc_max_ka": round(icc_ka, 3),
        "Rt_mohm": round(float(rt_mohm), 6),
        "Xt_mohm": round(float(xt_mohm), 6),
        "source": "Schneider A48 / NF C 15-500",
    }

def calculate_icc_from_components(components, un_v=400.0, m_factor=1.05, c_factor=1.05):
    rt = sum(float(c.get("R_mohm", 0)) for c in components)
    xt = sum(float(c.get("X_mohm", 0)) for c in components)
    return calculate_icc_max(rt, xt, un_v, m_factor, c_factor)

def schneider_a48_example():
    return {"status": "available", "source": "Schneider A48 compatibility placeholder"}
'''

engine.write_text(adapter, encoding="utf-8")
print("SCHNEIDER_ICC_ENGINE_REPLACED_OK")
print("Backup:", backup)


