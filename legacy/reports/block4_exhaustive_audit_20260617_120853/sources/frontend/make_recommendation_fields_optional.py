from pathlib import Path

p = Path("components/engineering/cable-sizing/installation-conditions-section.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# Insertion du bloc d'information avant régime de neutre
if "Informations complémentaires" not in s:

    marker = "/* EARTHING SYSTEM */"

    info = '''
        <div className="md:col-span-2 mt-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <h4 className="font-semibold text-slate-800">
              Informations complémentaires
            </h4>

            <p className="mt-2 text-xs text-slate-600">
              Ces paramètres sont optionnels.
              Ils sont utilisés pour les recommandations techniques,
              les audits et les rapports d’ingénierie.
            </p>

            <p className="mt-1 text-xs text-slate-500">
              Ils n’influencent pas actuellement le calcul
              de section, Iz ou les coefficients K.
            </p>
          </div>
        </div>

        {/* EARTHING SYSTEM */}
'''

    s = s.replace("/* EARTHING SYSTEM */", info)

# Retirer required si présent
s = s.replace("required={true}", "")
s = s.replace("required", "")

p.write_text(s, encoding="utf-8")

print("OPTIONAL_RECOMMENDATION_FIELDS_OK")
