from pathlib import Path
import shutil
import re

files = [
    Path("components/engineering/forms/premium-cable-sizing-form.tsx"),
    Path("components/engineering/cable-sizing/load-equipment-section.tsx"),
    Path("components/engineering/cable-sizing/harmonic-section.tsx"),
]

for p in files:
    shutil.copyfile(p, p.with_suffix(".backup_before_move_thdi_to_power_quality.tsx"))

# =========================================================
# 1) FORM PRINCIPAL : supprimer thdi_mode décoratif
# =========================================================
p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = re.sub(
    r'\n?function estimateEngineeringThdi\([\s\S]*?\n\}\n',
    "\n",
    s,
    count=1
)

s = s.replace('    thdi_mode: "auto",\n', '')
s = s.replace(
    'thdi_percent: formData.thdi_mode === "auto" ? estimateEngineeringThdi(formData.equipment_type, formData.load_behavior) : formData.thdi_percent,',
    'thdi_percent: formData.thdi_percent,'
)

p.write_text(s, encoding="utf-8")

# =========================================================
# 2) BLOC 3 : retirer THDi et mode THDi
# =========================================================
p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = re.sub(
    r'\n?function estimateEngineeringThdi\([\s\S]*?\n\}\n',
    "\n",
    s,
    count=1
)

s = re.sub(
    r'\s*const estimatedThdi = estimateEngineeringThdi\(formData\.equipment_type, formData\.load_behavior\)\n',
    "\n",
    s,
    count=1
)

s = re.sub(
    r',\s*thdi_percent:\s*formData\.thdi_mode === "auto"\s*\?\s*estimateEngineeringThdi\([^\n]*\)\s*:\s*formData\.thdi_percent',
    '',
    s
)

# Supprimer bloc Mode THDi + input THDi jusqu'à la note associée
s = re.sub(
    r'\s*<div className="mb-2">[\s\S]*?Mode THDi[\s\S]*?</div>\s*<ValidatedNumberInput[\s\S]*?field="thdi_percent"[\s\S]*?/>\s*(<p className="text-xs text-slate-500">[\s\S]*?</p>)?',
    '',
    s,
    count=1
)

# Supprimer éventuel input THDi restant dans Bloc 3
s = re.sub(
    r'\s*<ValidatedNumberInput[\s\S]*?field="thdi_percent"[\s\S]*?/>\s*(<p className="text-xs text-slate-500">[\s\S]*?</p>)?',
    '',
    s,
    count=1
)

p.write_text(s, encoding="utf-8")

# =========================================================
# 3) POWER QUALITY / HARMONIC SECTION : améliorer libellé
# =========================================================
p = Path("components/engineering/cable-sizing/harmonic-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = s.replace(
    '<label className="text-sm font-bold text-slate-700">THDi (%)</label>',
    '<label className="text-sm font-bold text-slate-700">THDi / ih3 (%)</label>'
)

if "Utilisé directement pour Kn Schneider" not in s:
    s = s.replace(
        'field="thdi_percent" formData={formData} setFormData={setFormData} language={language} />',
        '''field="thdi_percent" formData={formData} setFormData={setFormData} language={language} />
            <p className="text-xs text-slate-500">
              {language === "fr"
                ? "Utilisé directement pour Kn Schneider, neutre chargé et déclassement harmonique."
                : "Directly used for Schneider Kn, loaded neutral and harmonic derating."}
            </p>''',
        1
    )

p.write_text(s, encoding="utf-8")

print("THDI_MOVED_TO_POWER_QUALITY_OK")
