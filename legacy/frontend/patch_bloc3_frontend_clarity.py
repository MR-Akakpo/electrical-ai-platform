from pathlib import Path
import shutil

p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_bloc3_engineering_clarity.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Ajouter note explicative si absente
if "Bloc d’analyse métier" not in s:
    marker = "Caractéristiques métier des charges électriques et équipements alimentés."
    note = '''Caractéristiques métier des charges électriques et équipements alimentés.

            <span className="block mt-2 text-sm text-slate-500">
              Bloc d’analyse métier : seule la nature harmonique / THDi agit directement sur le déclassement Schneider.
              Les autres champs sont facultatifs et servent aux recommandations, protections et rapports.
            </span>'''
    s = s.replace(marker, note, 1)

# 2) Renommer THDi pour clarifier son rôle
s = s.replace(
    '<label className="text-sm font-bold text-slate-700">THDi</label>',
    '<label className="text-sm font-bold text-slate-700">THDi harmonique</label>'
)

# 3) Ajouter aide sous THDi
if "Utilisé directement pour Kn Schneider" not in s:
    s = s.replace(
        'field="thdi_percent" formData={formData} setFormData={setFormData} language={language} />',
        '''field="thdi_percent" formData={formData} setFormData={setFormData} language={language} />
            <p className="text-xs text-slate-500">
              Utilisé directement pour Kn Schneider / surcharge du neutre.
            </p>''',
        1
    )

# 4) Ajouter aides sous courant d'appel
if "Facultatif – utile pour choix protection" not in s:
    s = s.replace(
        'field="inrush_current_multiplier" formData={formData} setFormData={setFormData} language={language} />',
        '''field="inrush_current_multiplier" formData={formData} setFormData={setFormData} language={language} />
            <p className="text-xs text-slate-500">
              Facultatif – utile pour choix protection, démarrage moteur et recommandations.
            </p>''',
        1
    )

# 5) Ajouter indication optionnelle aux champs métier
s = s.replace("Criticité", "Criticité optionnelle")
s = s.replace("Mode de fonctionnement", "Mode de fonctionnement optionnel")
s = s.replace("Redondance", "Redondance optionnelle")

p.write_text(s, encoding="utf-8")

print("BLOC3_FRONTEND_ENGINEERING_CLARITY_OK")
print("Backup:", backup)
