from pathlib import Path
import shutil
import re

# 1) Corriger mapping load_type
form = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
shutil.copyfile(form, form.with_suffix(".backup_bloc3_mapping_and_notes.tsx"))
s = form.read_text(encoding="utf-8", errors="ignore")
s = s.replace(
    'load_type: formData.equipment_type || "standard",',
    'load_type: formData.load_behavior || "standard",'
)
form.write_text(s, encoding="utf-8")

# 2) Ajouter descriptions Bloc 3
p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
shutil.copyfile(p, p.with_suffix(".backup_bloc3_descriptions.tsx"))
s = p.read_text(encoding="utf-8", errors="ignore")

def add_after_select(field, text_fr, text_en):
    global s
    if text_fr in s:
        return
    pattern = rf'(<select[\s\S]*?value={{formData\.{field}}}[\s\S]*?</select>)'
    repl = rf'''\1
            <p className="text-xs text-slate-500">
              {{language === "fr"
                ? "{text_fr}"
                : "{text_en}"}}
            </p>'''
    s = re.sub(pattern, repl, s, count=1)

def add_after_input(field, text_fr, text_en):
    global s
    if text_fr in s:
        return
    pattern = rf'(<ValidatedNumberInput[\s\S]*?field="{field}"[\s\S]*?/>)'
    repl = rf'''\1
            <p className="text-xs text-slate-500">
              {{language === "fr"
                ? "{text_fr}"
                : "{text_en}"}}
            </p>'''
    s = re.sub(pattern, repl, s, count=1)

add_after_select(
    "equipment_type",
    "Facultatif : utilisé pour recommandations, rapports et choix métier. N’impacte pas directement la section.",
    "Optional: used for recommendations, reports and engineering context. Does not directly affect cable size."
)

add_after_select(
    "load_behavior",
    "Nature électrique transmise au backend comme type de charge. Le déclassement harmonique dépend surtout du THDi.",
    "Electrical load behavior sent to backend as load type. Harmonic derating mainly depends on THDi."
)

add_after_select(
    "criticality",
    "Facultatif : utile pour rapports, priorisation et recommandations d’architecture.",
    "Optional: useful for reports, prioritization and architecture recommendations."
)

add_after_select(
    "duty_mode",
    "Facultatif : décrit le régime d’exploitation. Pas encore utilisé pour modifier la section.",
    "Optional: describes operating duty. Not yet used to modify cable size."
)

add_after_input(
    "inrush_current_multiplier",
    "Facultatif : utile pour démarrage et protection. Ne dimensionne pas directement Iz.",
    "Optional: useful for starting and protection. Does not directly size Iz."
)

add_after_input(
    "thdi_percent",
    "Calcul direct : utilisé pour Kn Schneider, neutre chargé et déclassement harmonique.",
    "Direct calculation: used for Schneider Kn, loaded neutral and harmonic derating."
)

add_after_select(
    "redundancy",
    "Facultatif : donnée d’architecture N/N+1/2N. N’impacte pas directement la section du câble.",
    "Optional: N/N+1/2N architecture data. Does not directly affect cable size."
)

p.write_text(s, encoding="utf-8")

print("BLOC3_DESCRIPTIONS_AND_MAPPING_OK")
