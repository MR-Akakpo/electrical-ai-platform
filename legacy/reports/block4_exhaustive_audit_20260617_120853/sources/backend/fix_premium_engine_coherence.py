from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_coherence_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8")

# 1) Remplacer les doublons estimate_fault_clearing_time_s par une seule fonction propre
pattern = r"def estimate_fault_clearing_time_s\(protection_type, rated_current_a, fault_current_ka, default_duration_s\):.*?(?=\n\ndef short_circuit_withstand_ka)"
new_func = r'''def estimate_fault_clearing_time_s(protection_type, rated_current_a, fault_current_ka, default_duration_s):
    """
    Estimation de temps de coupure pour contrôle thermique câble.
    Important : approximation générique.
    Pour validation finale A51, utiliser les courbes constructeur I²t.
    """
    if rated_current_a is None:
        return default_duration_s

    ptype = str(protection_type or "").upper()
    ik = float(fault_current_ka or 0)
    rating = float(rated_current_a)

    if ptype == "MCB":
        if ik >= 10:
            return min(default_duration_s, 0.01)
        if ik >= 3:
            return min(default_duration_s, 0.02)
        return min(default_duration_s, 0.10)

    if ptype == "MCCB":
        if ik >= 10:
            return min(default_duration_s, 0.02)
        if rating <= 630:
            return min(default_duration_s, 0.05)
        return min(default_duration_s, 0.10)

    if ptype == "ACB":
        return min(default_duration_s, 0.50)

    return default_duration_s

'''

s = re.sub(pattern, new_func, s, count=1, flags=re.S)

# 2) Remplacer la sélection protection par une version cohérente
pattern2 = r"def select_protection_device\(required_current_a, corrected_ampacity_total_a, fault_current_ka, icu_margin=1\.10\):.*?(?=\n\n\ndef determine_dominant_constraint)"
new_select = r'''def select_protection_device(required_current_a, corrected_ampacity_total_a, fault_current_ka, icu_margin=1.10):
    selected_in = None

    for rating in STANDARD_BREAKER_RATINGS_A:
        if rating >= required_current_a and rating <= corrected_ampacity_total_a:
            selected_in = rating
            break

    required_icu = float(fault_current_ka or 0) * float(icu_margin or 1)

    selected_icu = None
    for icu in STANDARD_BREAKING_CAPACITIES_KA:
        if icu >= required_icu:
            selected_icu = icu
            break

    # Cohérence type appareil :
    # - MCB limité aux petits calibres et pouvoirs de coupure raisonnables.
    # - Si Icu élevé, basculer MCCB même pour petit courant.
    if selected_in is None:
        protection_type = None
    elif selected_in <= 125 and selected_icu is not None and selected_icu <= 25:
        protection_type = "MCB"
    elif selected_in <= 1600:
        protection_type = "MCCB"
    else:
        protection_type = "ACB"

    compliant = selected_in is not None and selected_icu is not None

    return {
        "protection_type": protection_type,
        "rated_current_a": selected_in,
        "breaking_capacity_ka": selected_icu,
        "required_breaking_capacity_ka": round(required_icu, 3),
        "rule": "Ib <= In <= Iz and Icu >= Icc at protection installation point",
        "ib_le_in": selected_in is not None and required_current_a <= selected_in,
        "in_le_iz": selected_in is not None and selected_in <= corrected_ampacity_total_a,
        "icu_ge_ik": selected_icu is not None and selected_icu >= required_icu,
        "compliant": compliant,
    }

'''

s = re.sub(pattern2, new_select, s, count=1, flags=re.S)

# 3) Rendre le DC honnête : pas de conformité AC automatique
s = s.replace(
'''            if normalize(current_type) == "dc":
                protection["protection_type"] = "DC_BREAKER_OR_FUSE"
                protection["rule"] = "DC protection device required: DC breaker or DC fuse to be selected from manufacturer data"
''',
'''            if normalize(current_type) == "dc":
                protection["protection_type"] = "DC_BREAKER_OR_FUSE"
                protection["breaking_capacity_ka"] = None
                protection["required_breaking_capacity_ka"] = fault_current_ka
                protection["rule"] = "DC protection requires manufacturer DC breaker/fuse data. AC Icu table is not applicable."
                protection["icu_ge_ik"] = None
                protection["compliant"] = False
'''
)

# 4) Alerte Icc aval << Icc amont : la transformer en info moins agressive
s = s.replace(
'''                    "Icc aval Schneider tres inferieur a Icc amont : verifier longueur, section, point de calcul et table Schneider A50 applicable."
''',
'''                    "Info : Icc aval Schneider inferieur a Icc amont, comportement normal apres impedance du cable. Verifier uniquement si le point de calcul est mal place."
'''
)

p.write_text(s, encoding="utf-8")
print("COHERENCE_FIX_OK")
print("Backup:", backup)
