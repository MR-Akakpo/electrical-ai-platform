from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_fix_broken_bloc3_jsx.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Remplace le bloc cassé par une chaîne simple
s = re.sub(
r'\{language === "fr"\s*\?\s*"Caractéristiques métier des charges électriques et équipements alimentés\.[\s\S]*?:\s*"Business and engineering characteristics of electrical loads and powered equipment\."\}',
'''{language === "fr"
            ? "Caractéristiques métier des charges électriques et équipements alimentés."
            : "Business and engineering characteristics of electrical loads and powered equipment."}''',
s,
count=1
)

# Ajoute une vraie note JSX après le paragraphe, sans casser la chaîne
if "seule la nature harmonique / THDi agit directement" not in s:
    s = s.replace(
'''Business and engineering characteristics of electrical loads and powered equipment."}''',
'''Business and engineering characteristics of electrical loads and powered equipment."}

          <span className="block mt-2 text-sm text-slate-500">
            {language === "fr"
              ? "Bloc d’analyse métier : seule la nature harmonique / THDi agit directement sur le déclassement Schneider. Les autres champs sont facultatifs et servent aux recommandations, protections et rapports."
              : "Business analysis block: only harmonic behavior / THDi directly affects Schneider derating. Other fields are optional and used for recommendations, protection and reports."}
          </span>''',
1
)

p.write_text(s, encoding="utf-8")

print("BLOC3_BROKEN_JSX_FIXED_OK")
print("Backup:", backup)
