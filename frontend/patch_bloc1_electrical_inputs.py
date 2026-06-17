from pathlib import Path
import re

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Triphasé par défaut si une valeur bizarre est restée
s = s.replace('system_type: "TriphasÃƒÂ©"', 'system_type: "three_phase"')
s = s.replace('system_type: "Monophasé"', 'system_type: "three_phase"')
s = s.replace('system_type: "single_phase"', 'system_type: "three_phase"')

# 2) Ajout alerte monophasé forte puissance si absente
if "singlePhasePowerWarning" not in s:
    marker = "const isDC ="
    insert = r'''
  const activePowerKw =
    formData.input_mode === "kva"
      ? Number(formData.power_kva || 0) * Number(formData.power_factor || 1)
      : Number(formData.power_kw || 0)

  const singlePhasePowerWarning =
    formData.current_type === "AC" &&
    formData.system_type === "single_phase" &&
    activePowerKw >= 20

'''
    s = s.replace(marker, insert + "  " + marker, 1)

    # Insérer l'affichage de l'alerte avant POWER FACTOR
    s = s.replace(
        "        {/* POWER FACTOR */}",
        r'''        {singlePhasePowerWarning && (
          <div className="md:col-span-2 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
            <b>Attention :</b> puissance élevée pour une alimentation monophasée.
            Une architecture triphasée est généralement recommandée au-delà de 20 kW,
            et fortement recommandée au-delà de 30 kW selon le contexte d'installation.
          </div>
        )}

        {/* POWER FACTOR */}'''
    )

# 3) Note cosphi en mode kVA
if "Il ne modifie pas le courant Ib en mode kVA" not in s:
    s = s.replace(
        '<span>Facteur de puissance</span>',
        r'''<span>Facteur de puissance</span>
              {formData.input_mode === "kva" && (
                <p className="text-xs text-slate-500">
                  En mode kVA, le cosφ sert à estimer P = S × cosφ. Il ne modifie pas le courant Ib en mode kVA.
                </p>
              )}'''
    )

# 4) Note rendement
if "Utilisé pour convertir la puissance utile" not in s:
    s = s.replace(
        '<span>Rendement</span>',
        r'''<span>Rendement</span>
              <p className="text-xs text-slate-500">
                Utilisé pour convertir la puissance utile moteur en puissance active absorbée : Pabs = Pu / η.
              </p>'''
    )

# 5) Masquer rendement sauf useful_kw
# Si le bloc rendement n'est pas déjà conditionné
if 'formData.input_mode === "useful_kw" &&' not in s:
    s = re.sub(
        r'(\s*<div className="space-y-2">\s*<label[^>]*>\s*<span>Rendement</span>[\s\S]*?</div>)',
        r'\n        {formData.input_mode === "useful_kw" && (\1\n        )}',
        s,
        count=1
    )

p.write_text(s, encoding="utf-8")
print("BLOC1_ELECTRICAL_INPUT_CORRECTIONS_OK")
