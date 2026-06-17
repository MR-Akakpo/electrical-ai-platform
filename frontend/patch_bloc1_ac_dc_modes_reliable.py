from pathlib import Path
import re

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Options du mode d'entrée : AC complet, DC limité
s = re.sub(
r'''<option value="kw">[\s\S]*?</option>\s*
            <option value="useful_kw">[\s\S]*?</option>\s*
            <option value="kva">[\s\S]*?</option>\s*
            <option value="current_a">[\s\S]*?</option>''',
r'''<option value="kw">
              {isDC
                ? (language === "fr" ? "Puissance DC (kW)" : "DC Power (kW)")
                : (language === "fr" ? "Puissance active absorbée (kW)" : "Absorbed Active Power (kW)")}
            </option>

            {!isDC && (
              <option value="useful_kw">
                {language === "fr" ? "Puissance utile moteur (kW)" : "Motor Useful Power (kW)"}
              </option>
            )}

            {!isDC && (
              <option value="kva">
                {language === "fr" ? "Puissance apparente (kVA)" : "Apparent Power (kVA)"}
              </option>
            )}

            <option value="current_a">
              {language === "fr" ? "Courant connu (A)" : "Known Current (A)"}
            </option>''',
s,
count=1
)

# 2) Quand on passe en DC, forcer input_mode compatible
s = s.replace(
'''current_type: nextCurrentType,
                system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" || !formData.system_type ? "three_phase" : formData.system_type),''',
'''current_type: nextCurrentType,
                system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" || !formData.system_type ? "three_phase" : formData.system_type),
                input_mode: nextCurrentType === "DC" && ["kva", "useful_kw"].includes(formData.input_mode) ? "kw" : formData.input_mode,''',
1
)

# 3) Label kW selon AC/DC/useful_kw
s = re.sub(
r'''label=\{language === "fr" \? \(formData\.input_mode === "useful_kw" \? "Puissance utile moteur" : "Puissance active absorbée"\) : "Active power"\}''',
r'''label={
              isDC
                ? (language === "fr" ? "Puissance DC" : "DC Power")
                : language === "fr"
                  ? (formData.input_mode === "useful_kw" ? "Puissance utile moteur" : "Puissance active absorbée")
                  : (formData.input_mode === "useful_kw" ? "Motor Useful Power" : "Absorbed Active Power")
            }''',
s,
count=1
)

# 4) Masquer cosphi en DC
s = s.replace(
'''{!isDC && (''',
'''{!isDC && (''',
1
)

# 5) Texte court kVA
s = re.sub(
r'''En mode kVA, le cosφ sert à estimer P = S × cosφ\. Il ne modifie pas le courant Ib en mode kVA\.''',
'''P = S × cosφ.''',
s
)

# 6) Texte court rendement
s = re.sub(
r'''Utilisé pour convertir la puissance utile moteur en puissance active absorbée : Pabs = Pu / η\.''',
'''Pabs = Pu / η.''',
s
)

p.write_text(s, encoding="utf-8")
print("BLOC1_AC_DC_INPUT_MODES_RELIABLE_OK")
