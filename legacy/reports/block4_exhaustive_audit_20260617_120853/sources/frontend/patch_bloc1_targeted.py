from pathlib import Path
import re

p = Path("components/engineering/cable-sizing/electrical-input-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# 1) Ajouter note cosphi juste après le label Facteur de puissance
if "Il ne modifie pas le courant Ib en mode kVA" not in s:
    s = s.replace(
'''          </label>

            <Input
              type="number"
              step="0.01"''',
'''          </label>

          {formData.input_mode === "kva" && (
            <p className="text-xs text-slate-500">
              En mode kVA, le cosφ sert à estimer P = S × cosφ. Il ne modifie pas le courant Ib en mode kVA.
            </p>
          )}

            <Input
              type="number"
              step="0.01"''',
1
    )

# 2) Conditionner le bloc rendement à useful_kw
if '{formData.input_mode === "useful_kw" && (' not in s:
    s = s.replace(
'''        {/* EFFICIENCY */}

        <div className="space-y-2">''',
'''        {/* EFFICIENCY */}

        {formData.input_mode === "useful_kw" && (
        <div className="space-y-2">''',
1
    )

    s = s.replace(
'''          />

        </div>''',
'''          />

          <p className="text-xs text-slate-500">
            Utilisé pour convertir la puissance utile moteur en puissance active absorbée : Pabs = Pu / η.
          </p>

        </div>
        )}''',
1
    )

p.write_text(s, encoding="utf-8")
print("BLOC1_TARGETED_NOTES_AND_EFFICIENCY_OK")
