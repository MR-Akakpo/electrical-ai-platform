from pathlib import Path
import shutil

p = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.py")
backup = Path("app/engineering/cable_sizing_premium/cable_sizing_premium_engine.backup_before_parallel_policy_fix.py")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

old = "max_parallel = max(int(parallel_cables or 1), 4)"
new = """# Le nombre de câbles en parallèle est une contrainte technicien.
    # Le moteur ne doit pas inventer 3 ou 4 câbles si l'utilisateur a limité à 1 ou 2.
    max_parallel = max(1, int(parallel_cables or 1))"""

if old not in s:
    raise SystemExit("BLOC max_parallel NON TROUVE")

s = s.replace(old, new, 1)

p.write_text(s, encoding="utf-8")
print("PARALLEL_POLICY_FIX_OK")
print("Backup:", backup)
