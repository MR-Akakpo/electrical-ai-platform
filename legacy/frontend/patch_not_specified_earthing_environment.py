from pathlib import Path
import re

# 1) Defaults côté formulaire parent
p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = re.sub(r'earthing_system:\s*"[^"]*"', 'earthing_system: "not_specified"', s, count=1)
s = re.sub(r'environment:\s*"[^"]*"', 'environment: "not_specified"', s, count=1)

p.write_text(s, encoding="utf-8")

# 2) Options et textes côté bloc installation
p = Path("components/engineering/cable-sizing/installation-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# Ajouter option Non précisé dans régime de neutre
if 'value="not_specified"' not in s:
    s = s.replace(
        '<option value="TN-S">',
        '''<option value="not_specified">
              {language === "fr" ? "Non précisé" : "Not specified"}
            </option>

            <option value="TN-S">''',
        1
    )

# Ajouter option Non précisé dans environnement
# On cible le premier environnement courant s'il existe
if s.count('value="not_specified"') < 2:
    for marker in ['<option value="industrial">', '<option value="data_center">', '<option value="marine">']:
        if marker in s:
            s = s.replace(
                marker,
                '''<option value="not_specified">
              {language === "fr" ? "Non précisé" : "Not specified"}
            </option>

            ''' + marker,
                1
            )
            break

# Ajouter aides courtes si absentes
if "Optionnel – utilisé pour les recommandations" not in s:
    s = s.replace(
        '</select>',
        '''</select>
          <p className="text-xs text-slate-500">
            Optionnel – utilisé pour les recommandations et analyses avancées.
          </p>''',
        1
    )

if "Optionnel – utilisé pour les contraintes" not in s:
    # ajoute après le dernier select environnement, approximation sûre : deuxième occurrence après replacement
    parts = s.split('</select>')
    if len(parts) >= 3:
        s = '</select>'.join(parts[:-1]) + '''</select>
          <p className="text-xs text-slate-500">
            Optionnel – utilisé pour les contraintes d’exploitation et les recommandations.
          </p>''' + parts[-1]

p.write_text(s, encoding="utf-8")

print("EARTHING_ENVIRONMENT_NOT_SPECIFIED_DEFAULT_OK")
