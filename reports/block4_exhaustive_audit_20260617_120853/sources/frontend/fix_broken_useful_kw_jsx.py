from pathlib import Path
import shutil
import re

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
backup = Path("components/engineering/cable-sizing/electrical-input-section.backup_before_fix_broken_jsx_useful_kw.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

# Répare le select du mode d'entrée complètement
s = re.sub(
r'<option value="kw">[\s\S]*?</option>',
'''<option value="kw">
              {language === "fr" ? "Puissance active absorbée (kW)" : "Absorbed Active Power (kW)"}
            </option>
            <option value="useful_kw">
              {language === "fr" ? "Puissance utile moteur (kW)" : "Motor Useful Power (kW)"}
            </option>''',
s,
count=1
)

# Répare toute chaîne JSX injectée par erreur
s = s.replace(
'''? "{formData.input_mode === "useful_kw" ? "Puissance utile moteur" : "Puissance active absorbée"}"''',
'''? "Puissance active absorbée"'''
)

p.write_text(s, encoding="utf-8")
print("BROKEN_USEFUL_KW_JSX_FIXED_OK")
print("Backup:", backup)
