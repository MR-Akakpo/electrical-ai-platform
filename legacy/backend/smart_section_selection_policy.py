from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_smart_section_policy.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Remplace engineering_score par une logique chantier plus fiable
s = re.sub(
r'def engineering_score\([\s\S]*?\n\n(?=def |# =========================================================)',
r'''def engineering_score(
    parallel_count,
    section_mm2,
    total_copper_mm2,
):
    """
    Score intelligent de sélection câble.

    Priorité métier :
    - éviter les parallèles inutiles ;
    - éviter 3 ou 4 câbles sauf forte puissance ;
    - éviter les petites sections en parallèle ;
    - garder une marge thermique raisonnable ;
    - optimiser le cuivre en dernier.
    """
    score = float(total_copper_mm2)

    if parallel_count == 1:
        score *= 1.00
    elif parallel_count == 2:
        score *= 1.12
    elif parallel_count == 3:
        score *= 2.20
    else:
        score *= 3.80

    if parallel_count > 1 and section_mm2 < 95:
        score *= 2.50

    if parallel_count == 1 and section_mm2 >= 400:
        score *= 1.35

    return round(score, 3)


''',
s,
count=1
)

# 2) Remplace le tri final par un tri technique plus stable
old = '''compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["optimization_score"],
            item["parallel_count"],
            item["section_mm2"],
        )
    )'''

new = '''compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item["parallel_count"],
            item["optimization_score"],
            item["section_mm2"],
        )
    )'''

if old not in s:
    raise SystemExit("TRI_COMPLIANT_OPTIONS_NON_TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("SMART_SECTION_SELECTION_POLICY_OK")
print("Backup:", backup)
