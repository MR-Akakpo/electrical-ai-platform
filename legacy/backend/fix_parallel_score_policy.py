from pathlib import Path
import shutil
import re

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_parallel_score_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = re.compile(
r'''def engineering_score\(
    parallel_count,
    section_mm2,
    total_copper_mm2,
\):
    score = total_copper_mm2

    # Penalize too many parallels
    if parallel_count == 2:
        score \*= 1\.05

    elif parallel_count == 3:
        score \*= 1\.20

    elif parallel_count >= 4:
        score \*= 1\.45

    # Penalize very small sections in power feeders
    if section_mm2 < 95:
        score \*= 1\.25

    elif section_mm2 < 150:
        score \*= 1\.[0-9]+

    return round\(score, 3\)''',
re.S
)

new = '''def engineering_score(
    parallel_count,
    section_mm2,
    total_copper_mm2,
):
    """
    Score chantier / data center :
    1) éviter les parallèles inutiles ;
    2) préférer 1 ou 2 câbles par phase ;
    3) pénaliser fortement 3 et 4 parallèles ;
    4) seulement ensuite optimiser la quantité de cuivre.
    """
    score = float(total_copper_mm2)

    if parallel_count == 1:
        score *= 1.00
    elif parallel_count == 2:
        score *= 1.08
    elif parallel_count == 3:
        score *= 1.80
    elif parallel_count >= 4:
        score *= 2.80

    # Petites sections en parallèle peu propres en distribution de puissance
    if parallel_count > 1 and section_mm2 < 95:
        score *= 1.50

    # Très grosses sections seules : acceptable, mais pas toujours pratique
    if parallel_count == 1 and section_mm2 >= 300:
        score *= 1.15

    return round(score, 3)'''

if not old.search(s):
    raise SystemExit("ENGINEERING_SCORE_BLOCK_NOT_FOUND")

s = old.sub(new, s, count=1)
p.write_text(s, encoding="utf-8")

print("PARALLEL_SCORE_POLICY_FIXED")
print("Backup:", backup)
