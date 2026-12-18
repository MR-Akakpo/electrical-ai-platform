from pathlib import Path

p = Path("components/engineering/forms/premium-cable-sizing-form.tsx")
s = p.read_text(encoding="utf-8", errors="ignore")

# Ajouter un petit composant d'affichage K si absent
if "function KFactorPreview" not in s:
    insert = r'''

function KFactorPreview({ results }: { results: any }) {
  const f = results?.correction_factors || {}
  const kFinal = f.K_final ?? results?.global_correction_factor

  if (!results) {
    return (
      <div className="rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
        Les facteurs K seront calculés automatiquement par le backend après lancement du calcul.
      </div>
    )
  }

  return (
    <div className="rounded-3xl border border-blue-200 bg-blue-50 p-5">
      <h3 className="text-sm font-black text-blue-950">Facteurs de correction K calculés</h3>

      <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div><b>Lettre :</b> {f.selection_letter ?? "-"}</div>
        <div><b>K final :</b> {kFinal ?? "-"}</div>
        <div><b>K1 pose :</b> {f.K1 ?? "-"}</div>
        <div><b>K2 groupement :</b> {f.K2 ?? "-"}</div>
        <div><b>K3 température air :</b> {f.K3 ?? "-"}</div>
        <div><b>K4 enterré :</b> {f.K4 ?? "-"}</div>
        <div><b>K5 groupement enterré :</b> {f.K5 ?? "-"}</div>
        <div><b>K6 sol :</b> {f.K6 ?? "-"}</div>
        <div><b>K7 température sol :</b> {f.K7 ?? "-"}</div>
        <div><b>Kn harmoniques :</b> {f.Kn ?? "-"}</div>
        <div><b>Ks parallèles :</b> {f.Ks ?? "-"}</div>
        <div className="col-span-2"><b>Formule :</b> {f.formula ?? "-"}</div>
      </div>
    </div>
  )
}
'''
    s = s.replace("export function PremiumCableSizingForm", insert + "\n\nexport function PremiumCableSizingForm", 1)

# Injecter l'affichage avant les hypothèses si absent
if "<KFactorPreview results={results}" not in s:
    s = s.replace(
        '<div className="grid gap-4 md:grid-cols-3">',
        '<KFactorPreview results={results} />\n\n        <div className="grid gap-4 md:grid-cols-3">',
        1
    )

p.write_text(s, encoding="utf-8")
print("K_FACTOR_PREVIEW_ADDED_TO_FORM_OK")
