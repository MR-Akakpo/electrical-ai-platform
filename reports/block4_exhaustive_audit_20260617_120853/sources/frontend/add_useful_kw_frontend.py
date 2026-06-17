from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
backup = Path("components/engineering/cable-sizing/electrical-input-section.backup_before_useful_kw_frontend.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Ajouter option Puissance utile moteur dans le select input_mode
s = s.replace(
'''<option value="kw">Puissance active (kW)</option>''',
'''<option value="kw">Puissance active absorbée (kW)</option>
            <option value="useful_kw">Puissance utile moteur (kW)</option>'''
)

# Variante si le texte est différent
s = s.replace(
'''<option value="kw">Puissance active</option>''',
'''<option value="kw">Puissance active absorbée (kW)</option>
            <option value="useful_kw">Puissance utile moteur (kW)</option>'''
)

# 2) Remplacer label puissance kW selon mode
s = s.replace(
'''Puissance active''',
'''{formData.input_mode === "useful_kw" ? "Puissance utile moteur" : "Puissance active absorbée"}'''
)

# 3) Ajouter aide rendement si champ rendement existe
if "Rendement de la charge" not in s:
    s = s.replace(
'''<span>Rendement</span>''',
'''<span>Rendement</span>
              <p className="text-xs text-slate-500">
                Rendement de la charge. Utilisé uniquement en mode Puissance utile moteur.
              </p>'''
    )

# 4) Masquer rendement sauf useful_kw
s = re.sub(
r'(\s*<div className="space-y-2">\s*[\s\S]*?<span>Rendement</span>[\s\S]*?</div>)',
r'{formData.input_mode === "useful_kw" && (\1\n          )}',
s,
count=1
)

# 5) Message explicatif cosphi en mode kVA
if "Le cosφ sert uniquement" not in s:
    s = s.replace(
'''<span>Facteur de puissance</span>''',
'''<span>Facteur de puissance</span>
              {formData.input_mode === "kva" && (
                <p className="text-xs text-slate-500">
                  Le cosφ sert uniquement à estimer la puissance active P = S × cosφ. Il ne modifie pas Ib en mode kVA.
                </p>
              )}'''
    )

p.write_text(s, encoding="utf-8")
print("USEFUL_KW_FRONTEND_ADDED_OK")
print("Backup:", backup)
