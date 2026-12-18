from pathlib import Path
import shutil
import re

# =========================================================
# 1) PATCH FORMULAIRE PRINCIPAL : ajout thdi_mode + payload
# =========================================================
form = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
backup_form = Path("components/engineering/forms/premium-cable-sizing-form.backup_before_thdi_mode.tsx")
shutil.copyfile(form, backup_form)

s = form.read_text(encoding="utf-8", errors="ignore")

helper = '''
function estimateEngineeringThdi(equipmentType?: string, loadBehavior?: string): number {
  const eq = String(equipmentType || "").toLowerCase()
  const lb = String(loadBehavior || "").toLowerCase()

  if (lb.includes("linear")) return 5
  if (lb.includes("harmonic")) return 35
  if (lb.includes("non_linear")) return 25

  if (eq.includes("variable_speed_drive") || eq.includes("vfd")) return 40
  if (eq.includes("ups") || eq.includes("rectifier") || eq.includes("charger")) return 30
  if (eq.includes("it") || eq.includes("server")) return 35
  if (eq.includes("led") || eq.includes("lighting")) return 20
  if (eq.includes("motor") || eq.includes("pump") || eq.includes("fan") || eq.includes("compressor")) return 5

  return 5
}

'''

if "function estimateEngineeringThdi" not in s:
    s = helper + s

if "thdi_mode:" not in s:
    s = s.replace('thdi_percent: 5,', 'thdi_mode: "auto",\n    thdi_percent: 5,', 1)

s = s.replace(
    'thdi_percent: formData.thdi_percent,',
    'thdi_percent: formData.thdi_mode === "auto" ? estimateEngineeringThdi(formData.equipment_type, formData.load_behavior) : formData.thdi_percent,'
)

form.write_text(s, encoding="utf-8")


# =========================================================
# 2) PATCH BLOC 3 : mode THDi + estimation automatique
# =========================================================
p = Path("components/engineering/cable-sizing/load-equipment-section.tsx")
backup = Path("components/engineering/cable-sizing/load-equipment-section.backup_before_thdi_mode.tsx")
shutil.copyfile(p, backup)

s = p.read_text(encoding="utf-8", errors="ignore")

if "function estimateEngineeringThdi" not in s:
    s = helper + s

if "const estimatedThdi" not in s:
    s = s.replace(
        "return (",
        '''const estimatedThdi = estimateEngineeringThdi(formData.equipment_type, formData.load_behavior)

  return (''',
        1
    )

# Si équipement change et mode auto actif, recalculer THDi
s = s.replace(
    '''equipment_type: e.target.value,''',
    '''equipment_type: e.target.value,
                  thdi_percent: formData.thdi_mode === "auto" ? estimateEngineeringThdi(e.target.value, formData.load_behavior) : formData.thdi_percent,''',
    1
)

# Si nature change et mode auto actif, recalculer THDi
s = s.replace(
    '''load_behavior: e.target.value,''',
    '''load_behavior: e.target.value,
                  thdi_percent: formData.thdi_mode === "auto" ? estimateEngineeringThdi(formData.equipment_type, e.target.value) : formData.thdi_percent,''',
    1
)

# Ajout du sélecteur Mode THDi juste avant l'entrée THDi
if "Mode THDi" not in s:
    thdi_input_pattern = r'(<ValidatedNumberInput label="THDi" unit="%" value=\{)(formData\.thdi_percent)(\} min=\{0\} max=\{100\} step=\{0\.1\} field="thdi_percent" formData=\{formData\} setFormData=\{setFormData\} language=\{language\} />)'

    replacement = r'''<div className="mb-2">
              <label className="text-xs font-bold text-slate-600">
                {language === "fr" ? "Mode THDi" : "THDi mode"}
              </label>
              <select
                value={formData.thdi_mode || "auto"}
                onChange={(e) =>
                  setFormData({
                    ...formData,
                    thdi_mode: e.target.value,
                    thdi_percent: e.target.value === "auto" ? estimatedThdi : formData.thdi_percent,
                  })
                }
                className="mt-1 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 outline-none focus:border-blue-500"
              >
                <option value="auto">{language === "fr" ? "Auto-estimé" : "Auto-estimated"}</option>
                <option value="measured">{language === "fr" ? "Mesuré sur site" : "Measured on site"}</option>
                <option value="manual">{language === "fr" ? "Manuel expert" : "Expert manual"}</option>
              </select>
            </div>
            \1formData.thdi_mode === "auto" ? estimatedThdi : formData.thdi_percent\3'''

    s2 = re.sub(thdi_input_pattern, replacement, s, count=1)
    if s2 == s:
        raise SystemExit("THDI_INPUT_PATTERN_NOT_FOUND")
    s = s2

p.write_text(s, encoding="utf-8")

print("THDI_MODE_AUTO_MEASURED_MANUAL_INSTALLED_OK")
print("Backups:", backup_form, backup)
