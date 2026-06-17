from pathlib import Path
import shutil

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")

backup = Path(
    "components/engineering/cable-sizing/load-equipment-section.backup_before_bloc3_relayout.tsx"
)

shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# ==========================================================
# AJOUT DES TITRES DE SOUS-SECTIONS
# ==========================================================

markers = [
    ("Type d'équipement", "ÉQUIPEMENT"),
    ("Nature de charge", "CARACTÉRISTIQUES DE CHARGE"),
    ("Criticité", "EXPLOITATION & ARCHITECTURE"),
]

for field, title in markers:

    target = f'>{field}<'

    replacement = f'''
<div className="col-span-full mt-8 mb-2">
  <div className="text-xs font-bold uppercase tracking-[0.20em] text-violet-600">
    {title}
  </div>
  <div className="mt-2 h-px bg-slate-200"></div>
</div>

>{field}<'''

    if target in s:
        s = s.replace(target, replacement, 1)

# ==========================================================
# SUPPRESSION ANCIEN TEXTE DE THDI
# ==========================================================

old_texts = [
    "seule la nature harmonique / THDi agit directement sur le déclassement Schneider.",
    "THDi agit directement",
]

for txt in old_texts:
    s = s.replace(txt, "")

# ==========================================================
# REMPLACEMENT PAR TEXTE MÉTIER
# ==========================================================

old_intro = (
    "Caractéristiques métier des charges électriques et équipements alimentés."
)

new_intro = (
    "Caractéristiques métier des charges électriques et équipements alimentés."
    "\\nCes informations servent aux recommandations, protections, exploitation et documentation du projet."
)

s = s.replace(old_intro, new_intro)

p.write_text(s, encoding="utf-8")

print("BLOC3_LAYOUT_REORGANIZED_OK")
print("Backup:", backup)
