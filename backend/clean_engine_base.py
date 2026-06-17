from pathlib import Path
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
s = p.read_text(encoding="utf-8")

# 1) Nettoyer doublons effective_fault_duration_s
s = re.sub(
    r'\n\s*"effective_fault_duration_s": locals\(\)\.get\("effective_fault_duration_s",\s*fault_duration_s\),',
    '',
    s
)

# 2) Une seule insertion propre dans option
s = s.replace(
    '"short_circuit_withstand_ka": sc_ka,\n                "fault_current_ka": fault_current_ka,',
    '"short_circuit_withstand_ka": sc_ka,\n                "effective_fault_duration_s": effective_fault_duration_s,\n                "fault_current_ka": fault_current_ka,'
)

# 3) Remplacer libellés cassés
s = s.replace("Chute de tension superieure Ã  la limite", "Chute de tension superieure a la limite")
s = s.replace("IZ corrige total insuffisant", "Iz corrige total insuffisant")
s = s.replace("dediepour", "dedie pour")

# 4) Ajouter note de méthode dans le return si absent
if '"calculation_method_notes":' not in s:
    s = s.replace(
        '"references": [',
        '"calculation_method_notes": {\n'
        '            "current_calculation": "Ib calcule selon le mode: kW, kVA, courant direct, AC mono, AC tri ou DC.",\n'
        '            "ampacity": "Iz corrige selon facteurs Schneider/NF C et table ampacite.",\n'
        '            "voltage_drop": "Chute de tension calculee selon longueur, section, materiau, cosphi et type de reseau.",\n'
        '            "short_circuit": "Tenue thermique calculee avec S >= Ik*sqrt(t)/k. Le temps t est estime selon protection tant que les courbes constructeur ne sont pas integrees.",\n'
        '            "protection": "Protection selectionnee avec Ib <= In <= Iz et Icu >= Ik x marge.",\n'
        '        },\n'
        '        "references": ['
    )

p.write_text(s, encoding="utf-8")
print("ENGINE_BASE_CLEAN_OK")
