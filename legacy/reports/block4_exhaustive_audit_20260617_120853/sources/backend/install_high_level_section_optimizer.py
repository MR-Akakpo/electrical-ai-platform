from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_high_level_section_optimizer.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# ============================================================
# 1) Remplacer engineering_score par un score multi-critères
# ============================================================

pattern_score = re.compile(
r'def engineering_score\([\s\S]*?\n\n(?=def |# =========================================================)',
re.S
)

new_score = r'''def engineering_score(
    parallel_count,
    section_mm2,
    total_copper_mm2,
    required_current_a=None,
    corrected_ampacity_total_a=None,
    voltage_drop_percent=None,
    max_voltage_drop_percent=5,
):
    """
    Optimiseur générique high-level.

    Objectif :
    - conformité d'abord ;
    - constructibilité terrain ;
    - éviter les très grosses sections seules ;
    - éviter trop de câbles en parallèle ;
    - viser une marge thermique raisonnable ;
    - éviter le surdimensionnement inutile ;
    - coût cuivre en dernier.
    """

    pc = max(1, int(parallel_count or 1))
    sec = float(section_mm2 or 0)
    copper = float(total_copper_mm2 or sec * pc)

    ib = float(required_current_a or 0)
    iz = float(corrected_ampacity_total_a or 0)
    du = float(voltage_drop_percent or 0)
    du_limit = float(max_voltage_drop_percent or 5)

    score = 0.0

    # 1) Constructibilité : nombre de câbles en parallèle
    if pc == 1:
        score += 0
    elif pc == 2:
        score += 12
    elif pc == 3:
        score += 32
    else:
        score += 60 + (pc - 4) * 15

    # 2) Pénalité très grosses sections unitaires
    if sec <= 240:
        score += 0
    elif sec <= 300:
        score += 8
    elif sec <= 400:
        score += 22
    elif sec <= 500:
        score += 42
    elif sec <= 630:
        score += 65
    else:
        score += 95

    # 3) Pénalité petites sections en parallèle
    if pc > 1 and sec < 70:
        score += 80
    elif pc > 1 and sec < 95:
        score += 35

    # 4) Marge thermique cible : idéal entre 15 % et 35 %
    if ib > 0 and iz > 0:
        margin = (iz - ib) / ib

        if margin < 0:
            score += 10000
        elif margin < 0.10:
            score += 45
        elif margin <= 0.35:
            score += 0
        elif margin <= 0.70:
            score += 15
        elif margin <= 1.20:
            score += 35
        else:
            score += 70
    else:
        margin = None

    # 5) Chute de tension : éviter trop proche limite et éviter surdimensionnement absurde
    if du_limit > 0:
        du_ratio = du / du_limit

        if du_ratio > 1:
            score += 10000
        elif du_ratio > 0.85:
            score += 30
        elif 0.30 <= du_ratio <= 0.75:
            score += 0
        elif du_ratio < 0.10:
            score += 20
        else:
            score += 8

    # 6) Cuivre : coût matière en dernier
    score += copper * 0.10

    return round(score, 3)


'''

if not pattern_score.search(s):
    raise SystemExit("ENGINEERING_SCORE_BLOCK_NOT_FOUND")

s = pattern_score.sub(new_score, s, count=1)

# ============================================================
# 2) Remplacer l'appel engineering_score pour passer les données
# ============================================================

old_call = '''"optimization_score": engineering_score(

                    parallel_count=parallel_count,
                    section_mm2=section,
                    total_copper_mm2=section * parallel_count,
                ),'''

new_call = '''"optimization_score": engineering_score(
                    parallel_count=parallel_count,
                    section_mm2=section,
                    total_copper_mm2=section * parallel_count,
                    required_current_a=required_current,
                    corrected_ampacity_total_a=corrected_total,
                    voltage_drop_percent=vd["voltage_drop_percent"],
                    max_voltage_drop_percent=max_voltage_drop_percent,
                ),'''

if old_call not in s:
    raise SystemExit("ENGINEERING_SCORE_CALL_NOT_FOUND")

s = s.replace(old_call, new_call, 1)

# ============================================================
# 3) Tri intelligent des options conformes
# ============================================================

pattern_sort = re.compile(
r'compliant_options = sorted\(\s*compliant_options,\s*key=lambda item:\s*\([\s\S]*?\)\s*\)',
re.S
)

new_sort = '''compliant_options = sorted(
        compliant_options,
        key=lambda item: (
            item.get("optimization_score", 999999),
            item.get("parallel_count", 99),
            item.get("equivalent_section_mm2", 999999),
            item.get("section_mm2", 999999),
        )
    )'''

if not pattern_sort.search(s):
    raise SystemExit("COMPLIANT_OPTIONS_SORT_NOT_FOUND")

s = pattern_sort.sub(new_sort, s, count=1)

# ============================================================
# 4) Retourner les alternatives terrain
# ============================================================

if '"field_ranked_alternatives"' not in s:
    s = s.replace(
        '"compliant_options": compliant_options[:20],',
        '''"compliant_options": compliant_options[:20],
        "field_ranked_alternatives": compliant_options[:10],'''
    )

p.write_text(s, encoding="utf-8")

print("HIGH_LEVEL_SECTION_OPTIMIZER_INSTALLED_OK")
print("Backup:", backup)
