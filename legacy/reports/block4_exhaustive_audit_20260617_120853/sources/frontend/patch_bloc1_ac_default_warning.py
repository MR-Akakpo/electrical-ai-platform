from pathlib import Path
import re

# 1) Corriger valeur par défaut dans le formulaire parent
p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

s = re.sub(
    r'system_type:\s*"[^"]+"',
    'system_type: "three_phase"',
    s,
    count=1
)

p.write_text(s, encoding="utf-8")

# 2) Renforcer logique AC/DC + alerte monophasé dans le bloc électrique
p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# Quand on sélectionne AC, forcer triphasé si système actuel = dc
s = s.replace(
'''system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" ? "three_phase" : formData.system_type),''',
'''system_type: nextCurrentType === "DC" ? "dc" : (formData.system_type === "dc" || !formData.system_type ? "three_phase" : formData.system_type),'''
)

# Alerte monophasé plus robuste : kW, useful_kw, kVA
s = re.sub(
r'const activePowerKw =[\s\S]*?activePowerKw >= 20',
r'''const activePowerKw =
    formData.input_mode === "kva"
      ? Number(formData.power_kva || 0) * Number(formData.power_factor || 1)
      : Number(formData.power_kw || 0)

  const singlePhasePowerWarning =
    formData.current_type === "AC" &&
    formData.system_type === "single_phase" &&
    activePowerKw >= 20''',
s,
count=1
)

# Si l'alerte n'est pas rendue, l'insérer avant POWER FACTOR
if "puissance élevée pour une alimentation monophasée" not in s:
    s = s.replace(
'''        {/* POWER FACTOR */}''',
'''        {singlePhasePowerWarning && (
          <div className="md:col-span-2 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            <b>Attention :</b> puissance élevée pour une alimentation monophasée.
            Le triphasé est généralement recommandé au-delà de 20 kW et fortement recommandé au-delà de 30 kW selon le contexte.
          </div>
        )}

        {/* POWER FACTOR */}'''
    )

p.write_text(s, encoding="utf-8")

print("BLOC1_AC_DEFAULT_AND_SINGLE_PHASE_WARNING_OK")
